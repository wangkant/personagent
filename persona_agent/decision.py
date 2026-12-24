"""Whether the persona speaks: the rules that pick a group turn's mode, the
pacing that skips some, the cheap gate model that decides the rest, and the
group turn's model work (`_think`)."""
from __future__ import annotations

import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Callable, Optional

from . import channels, chatlog, decision_log
from .decision_log import _clip
from .access import ADMIN_MODE
from .llm import purpose
from .search import SEARCH_CONTEXT_LINES, SearchHint
from .textproc import (
    SLEEP_PASS_PROB,
    SUB_TRIGGER_PASS_PROB,
    TextProcessing,
    _clean_prompt_source,
)

logger = logging.getLogger("agent")

#: Unasked modes: the cheap gate model decides before the main model writes.
GATED_MODES = ("judge", "followup", "proactive")

#: Reasons the callers act on.
STICKY_CALL = "sticky call"
SLEEP_WINDOW = "sleep window"
SPONTANEOUS_SKIP = "spontaneous skip"
ONLY_WHEN_CALLED = "only when called"

#: Verdicts of `_final_reply`.
SEND, PASS, BLOCKED = "send", "pass", "blocked"

#: Appended to the system prompt for the one retry of a blocked or empty
#: draft, in a group turn and in a private chat (dm.py).
EMPTY_DRAFT_RETRY_NOTE = (
    "Your previous draft could not be rendered. Emit the same JSON object "
    "again — same keys, same shape — with a `reply` of at least one word "
    "and no emoji or markup inside it."
)


def is_pass_sentinel(text: str) -> bool:
    """The model's bare PASS; "Pass auf dich auf" or "pass the salt" is a reply."""
    return bool(re.fullmatch(r"\W*PASS\W*", (text or "").strip(), re.IGNORECASE))


def says_speak(raw: str) -> bool:
    """The gate's answer. A model that wrote the line itself, in the reply
    protocol, wants to speak; anything unreadable stays silent."""
    named = re.search(r"""["']speak["']\s*:\s*["']?(\w+)""", raw or "", re.IGNORECASE)
    if named:
        return named.group(1).lower() in ("true", "yes", "1")
    said = re.search(r"\b(true|false|yes|no)\b", raw or "", re.IGNORECASE)
    if said and '"reply"' not in raw:
        return said.group(1).lower() in ("true", "yes")
    reply = TextProcessing._parse_model_output(raw)[0]
    return bool(reply) and not is_pass_sentinel(reply)


@dataclass(frozen=True)
class FinalReply:
    verdict: str
    text: str = ""
    at_uid: str = ""


def choose_group_mode(*, addressed: bool, is_admin: bool,
                      sticky_admin: Optional[bool], in_followup: bool,
                      counter: int, trigger_count: int,
                      never_replied: bool,
                      only_when_called: bool = False) -> tuple[str, str]:
    """A group turn's mode and why, or ("", why not). `sticky_admin` is None
    without a recent call still pending, else whether its caller is the admin.
    `only_when_called` (CHAT_ONLY_WHEN_CALLED) leaves only the called turns."""
    if addressed:
        # Un-addressed admin chatter takes the same gates as anyone's.
        return (ADMIN_MODE if is_admin else "called"), "addressed"
    if sticky_admin is not None:
        # A call that lost the debounce race ("BOT" then an image) keeps the turn.
        return (ADMIN_MODE if sticky_admin else "called"), STICKY_CALL
    if only_when_called:
        return "", ONLY_WHEN_CALLED
    if in_followup:
        return "followup", "followup window"
    if counter >= trigger_count:
        return "judge", "trigger count"
    if never_replied and counter >= max(10, trigger_count // 3):
        # A newcomer speaks up sooner than the regular count.
        return "judge", "first appearance"
    return "", "below the trigger count"


def pacing_skip(mode: str, *, first_appearance: bool, sleep_hour: bool) -> str:
    """Why a spontaneous turn is skipped for rhythm, or "". Never a called,
    admin or first-appearance turn."""
    if mode not in ("judge", "followup") or first_appearance:
        return ""
    if sleep_hour and random.random() < SLEEP_PASS_PROB:
        return SLEEP_WINDOW
    if mode == "judge" and random.random() < SUB_TRIGGER_PASS_PROB:
        return SPONTANEOUS_SKIP
    return ""


class ReplyDecision:
    async def _think(
        self,
        group_id: str,
        mode: str,
        latest_text: str = "",
        caller_override: Optional[tuple] = None,
        retry_note: str = "",
    ) -> tuple[str, str, str]:
        reasoned = self._reasoner(group_id)
        await self._prepare_retrieval(latest_text, group_id)
        prompt = self._build_group_prompt(group_id, mode, latest_text,
                                          caller_override)
        system = prompt.system + ("\n\n" + retry_note if retry_note else "")
        # Unasked modes first ask the cheap gate whether to speak at all; the
        # sent line is always the main model's (_pick_group_model).
        if mode in GATED_MODES:
            if not await self._gate(prompt):
                return "", "chat", ""

        # Counted toward the rate window that can force a downgrade.
        model_to_use = self._pick_group_model(mode)
        self.model_calls.append(time.time())
        # A retry fixes the draft's form; a second search would be a second call.
        enable_search = mode in ("called", ADMIN_MODE, "followup") and not retry_note
        hint = self._search_hint(group_id, latest_text)
        with purpose("reply"):
            raw = await self._call_llm(
                system=system,
                messages=[{"role": "user", "content": prompt.user}],
                model=model_to_use,
                # An endpoint that insists on reasoning spends it against this cap.
                max_tokens=3000,
                enable_search=enable_search,
                # No hidden reasoning: the protocol carries its own `reasoning`
                # field, and thinking on opens a different prompt than the gate's.
                disable_thinking=True,
                json_object=True,
                # Never on the gate: recovered prose would read as "decided to speak".
                plain_text_fallback=True,
                # Search gates on the trigger text, not the whole prompt.
                search_hint=hint,
            )
        reply, reasoning, intent, mem, own = TextProcessing._parse_model_output(
            raw, model_to_use)
        self._self_said[group_id] = own
        reasoned(reasoning)
        if reasoning:
            logger.debug("[Agent] group model metadata parsed (mode=%s intent=%s, reasoning_chars=%d)",
                         mode, intent or "?", len(reasoning))
        return reply, intent or "chat", mem

    def _reasoner(self, conv: str) -> Callable[[str], None]:
        """Takes the reasoning of the draft that starts now, for its decision
        (_decided). Not when something was forgotten meanwhile: it may retell it."""
        self._why.pop(conv, None)
        gen = self._why_gen

        def reasoned(text: str) -> None:
            if text and self._why_gen == gen:
                self._why[conv] = text
        return reasoned

    def _awaits(self, conv: str, line: int = 0) -> None:
        """One more message waits for a decision; `line` is where a room's stands."""
        first, count = self._undecided.get(conv, (line, 0))
        self._undecided[conv] = (first, count + 1)

    def _decided(self, conv: str, mode: str, spoke: bool, reason: str, excerpt: str = "", *,
                 answered: str = "", sender: str = "", seq: Optional[int] = None) -> None:
        """Record a final speak or stay-quiet decision: for the API in memory
        (decision_log), and as a moment beside the chat's log. `seq` is the line
        it stands at, else the chat's newest; 0 keeps it out of the log."""
        searched = decision_log.record(conv, mode, spoke, reason, excerpt,
                                       answered=answered, sender=sender)
        if seq == 0:
            return
        why = self._why.pop(conv, "") if (mode in GATED_MODES if spoke else reason == "passed") else ""
        first, count = 0, 1
        if mode != "proactive":
            first, count = self._undecided.pop(conv, (0, 1))
        elif not spoke:
            return  # nobody was let pass
        self.chat_log.note(
            conv, mode, spoke, reason, self.window_seq.get(conv, 0) if seq is None else seq,
            first=0 if spoke else first, count=count, own=0 if spoke else self._last_own_seq(conv),
            searched=searched, why=_clip(why, chatlog.WHY_MAX))
        self._recent_dirty.add(conv)
        self._maybe_flush_recent()

    def _last_own_seq(self, conv: str) -> int:
        """The number of the last line of its own that the window holds."""
        reader = channels.dm_user(conv)
        rows = self.dm_history.get(reader, ()) if reader else self.buffers[conv]
        return next((int(r.get("seq") or 0) for r in reversed(rows)
                     if (r.get("role") == "assistant" if reader else
                         not r.get("user_id") and r.get("name") == self.persona_name)), 0)

    def _search_hint(self, group_id: str, latest_text: str) -> str:
        """The trigger, carrying the buffer lines before it, so "what do you
        think of it?" can be searched for what "it" is."""
        if not latest_text:
            return latest_text
        buf = list(self.buffers.get(group_id) or ())
        trigger = latest_text
        # The trigger is normally the buffer's last line, merged or cut.
        if buf and latest_text[:50] in buf[-1].get("text", ""):
            last = buf.pop()
            trigger = f"{_clean_prompt_source(last.get('name'))}: {latest_text}"
        context = buf[-SEARCH_CONTEXT_LINES:]
        lines = [f"{_clean_prompt_source(m.get('name'))}: {m.get('text', '')}"
                 for m in context]
        return SearchHint(latest_text, lines + [trigger])

    def _finalize_reply(self, reply: str, *, log_ctx: str):
        """Output filter, sanitize, [AT:] marker. Returns (reply, at_uid,
        had_visible), or None if filtered."""
        reply = reply or ""
        filtered, blocked = self._apply_output_filter(reply)
        if blocked:
            logger.warning("[Agent] output_filter blocked (%s): %s | original=%s",
                           log_ctx, blocked, reply[:120])
            return None
        had_visible = bool(filtered.strip())
        reply = TextProcessing._sanitize_reply(
            filtered, self.agent_lang, self.reply_style)
        reply = TextProcessing._unwrap_reply(reply)
        # Connector ids are not digits ("telegram:12345").
        at_match = re.search(r'\[AT:([^\]\s]+)\]', reply)
        at_uid = at_match.group(1) if at_match else ""
        # Every marker, or a second one would ship as text.
        reply = re.sub(r'\[AT:[^\]\s]+\]', '', reply).strip()
        return reply, at_uid, had_visible

    def _final_reply(self, raw: str, *, log_ctx: str) -> FinalReply:
        """`_finalize_reply` plus its verdict: SEND, a deliberate PASS, or
        BLOCKED (filtered, or a visible draft the character policy emptied)."""
        final = self._finalize_reply(raw, log_ctx=log_ctx)
        if final is None:
            return FinalReply(BLOCKED)
        text, at_uid, had_visible = final
        if had_visible and not text:
            return FinalReply(BLOCKED)
        if not text or is_pass_sentinel(text):
            return FinalReply(PASS)
        return FinalReply(SEND, text, at_uid)

    async def _gate(self, prompt) -> bool:
        """The cheap gate: would a person speak here."""
        with purpose("gate"):
            raw = await self._call_llm(
                system=prompt.gate_system,
                messages=[{"role": "user", "content": prompt.gate_user}],
                model=self.llm_judge_model,
                max_tokens=1500,
                enable_search=False,
                disable_thinking=True,
                json_object=True,
                # Low, so whether to speak does not drift at random.
                temperature=0.3,
            )
        return says_speak(raw)
