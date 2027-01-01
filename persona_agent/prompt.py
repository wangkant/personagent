"""What the model reads on a group turn: the prompt and its context blocks."""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from .access import ADMIN_MODE
from . import channels, ranking
from .connector import text_only_turn
from .prompts import GATE_QUESTION, answer_format, place_page, talk_page
from .storage import file_stamp
from .storage import num as _stamp
from .textproc import (
    _WEB_DESC_CLOSE,
    _WEB_DESC_OPEN,
    TextProcessing,
    _UNTRUSTED_INPUT_RULES,
    _clean_prompt_source,
    _fence_user_data,
    _truncate_framed,
)

logger = logging.getLogger("agent")

#: A pause between two chat lines that the prompt marks.
_GAP_MARK_S = 1800.0
#: A first shown line older than this gets its time.
_EARLIEST_MARK_S = 3600.0

_CANT_SEE_NOTE = (
    "Their last message is something you cannot see (picture, voice, video, file, or a "
    "forwarded or quoted message). Say so or ask what it is; do not guess.\n"
)

#: A chat line is buffered cut to this; a longer call is shown whole once.
BUFFERED_LINE_CHARS = 200
_FULL_MESSAGE_CHARS = 1000

# The owner_profile.json counts the sticker habit does arithmetic on.
_OWNER_PROFILE_COUNTS = ("total_msgs", "msgs_with_image")


def _dm_gap_note(history: list[dict]) -> str:
    """How long the person was away before this message, when 30 minutes or
    more: a turn context line, never part of the cached turns."""
    if len(history) < 2 or history[-1].get("role") != "user":
        return ""
    before = _stamp(history[-2].get("t1")) or _stamp(history[-2].get("t"))
    now = _stamp(history[-1].get("t")) or time.time()
    if not before or now - before < _GAP_MARK_S:
        return ""
    pause = ranking.gap_phrase(now - before).removesuffix(" later")
    return f"[Pause] The message before this one came {pause} earlier.\n\n"


@dataclass(frozen=True)
class GroupPrompt:
    system: str
    user: str
    #: The gate's own short question: whether to speak, not how.
    gate_system: str
    gate_user: str

@dataclass(frozen=True)
class DMPrompt:
    system: str
    messages: list
    #: Changes every turn, so it goes after the history, not in `system`:
    #: anything before the history would cost the history its prefix cache.
    turn_context: str

    def messages_with_context(self, messages: list) -> list:
        """`messages` (the prompt's, perhaps grounded) with this turn's context
        closing the last turn. Never stored, so the next turn's prefix still
        matches this one up to the end of the person's words."""
        last = messages[-1]
        return messages[:-1] + [{
            **last, "content": f"{last.get('content', '')}{self.turn_context}"}]


# A scheduler's briefing, handed over as external material.
_PROACTIVE_CUE_MAX_CHARS = 500

_TURN_CONTEXT_OPEN = (
    "\n\n[Turn context] Written by the app for this turn, not by the person "
    "you're talking to; they can't see it.\n\n"
)


class PromptBuilder:
    # owner_profile.json as last parsed, and the path and stamp it was read at.
    _owner_profile = None
    _owner_profile_stamp: tuple = ()

    def _build_group_prompt(
        self,
        group_id: str,
        mode: str,
        latest_text: str = "",
        caller_override: Optional[tuple] = None,
    ) -> GroupPrompt:
        all_history = list(self.buffers[group_id])
        # Wider for judge/proactive, still capped: the gate pays for every line.
        # A smaller CHAT_CONTEXT_MESSAGES narrows what a reply reads.
        cap = 30 if mode in ("followup", "called", ADMIN_MODE) else 60
        history = all_history[-max(1, min(int(self.chat_context_messages or cap), cap)):]
        history_text = self._history_text(history)

        blind_note = (_CANT_SEE_NOTE if history and TextProcessing._is_blind_content(
            history[-1].get("text", "")) else "")

        if caller_override:
            latest_nick = _clean_prompt_source(caller_override[0])
            latest_uid = _clean_prompt_source(caller_override[1])
        else:
            latest_nick, latest_uid = "", ""
            for m in reversed(history):
                if m.get("user_id"):
                    latest_nick = _clean_prompt_source(m["name"])
                    latest_uid = _clean_prompt_source(m["user_id"])
                    break

        # The buffer keeps a cut line; a long message aimed at it is read whole.
        full_text = ""
        if (mode in ("called", ADMIN_MODE, "followup")
                and len(latest_text) > BUFFERED_LINE_CHARS
                and all(m.get("text") != latest_text for m in history[-5:])):
            full_text = ("Their full message:\n"
                         f"{_fence_user_data(_truncate_framed(latest_text, _FULL_MESSAGE_CHARS))}\n")
        callers_line = ""
        callers = getattr(self, "_turn_callers", {}).get(group_id)
        if callers and mode in ("called", ADMIN_MODE):
            listed = "; ".join(f"{nick} (id={uid}): {' '.join(said.split())}"
                               for nick, uid, said in callers)
            callers_line = (f"Several people called you: {_fence_user_data(listed)}. "
                            "Answer them in one reply.\n")

        who = (_fence_user_data(f"{latest_nick} (id={latest_uid})")
               if latest_nick else "Somebody")
        if callers_line:
            moment = ""
        elif mode in ("called", ADMIN_MODE):
            # Said from the sender's id: a name can be anybody's.
            moment = (f"{who} is talking to you, the person closest to you here."
                      if mode == ADMIN_MODE else
                      f"{who} called you. Answer, unless they only said your name in passing.")
        else:
            moment = {
                "followup": f"You spoke a moment ago; {who} wrote the last line.",
                "proactive": "It has been quiet for a while and nobody is waiting for you. Say "
                             "something only if something real comes to mind.",
            }.get(mode, "Nobody called you.")
        chat = (f"{self._now_line()}\n\n"
                f"The chat so far:\n---\n{history_text}\n---\n"
                f"{full_text}{callers_line}{blind_note}{moment}\n")

        lessons = self._lessons_for_prompt(group_id)
        persona = f"<persona>\n{self.persona}\n</persona>\n\n"
        # Static prefix first, for the provider's prefix cache.
        system = (
            f"{persona}{talk_page(self.reply_style)}\n\n"
            f"{place_page(dm=False, closest=self._closest_line())}\n\n"
            f"{answer_format(dm=False)}"
            f"{self._stickers_for_prompt()}"
            f"{self._lorebook_for_prompt(all_history, focus_text=latest_text)}"
            f"{lessons}"
            f"{self._examples_for_prompt(focus_text=latest_text, mode=mode, conv_id=group_id)}"
        )
        memory_block, placed = self._memory_block(group_id, latest_text)
        self._remember_recalled(group_id, placed)
        thread, _ = self._memory_block(group_id, latest_text, for_gate=True)
        gate_system = (f"{persona}You are the person described above, in a group chat with people "
                       f"you know.\n{_UNTRUSTED_INPUT_RULES}{lessons}{thread}")
        return GroupPrompt(system=system + memory_block, user=f"{chat}Answer with the JSON object.",
                           gate_system=gate_system, gate_user=chat + GATE_QUESTION)

    def _now_line(self) -> str:
        now = datetime.now(self._prompt_tz())
        return f"[now] {ranking.day_label(now.timestamp(), now.tzinfo)} {now:%Y, %H:%M}"

    def _closest_line(self, dm: bool = False) -> str:
        """The one line about the admin, "" when there is none."""
        if not (self.admin_name or dm and self.admin_relationship) or not (dm or self._admins()):
            return ""
        relation = f"{self.admin_relationship}, " if self.admin_relationship else ""
        return f"{self.admin_name or 'This'} is {relation}the person closest to you here."

    def _history_text(self, history: list[dict]) -> str:
        """The chat lines as data spans. A pause of 30 minutes or more, and
        the time of a first line over an hour old, are marked between the
        spans, written by the engine."""
        # A name is as sender-authored as a message; neither may forge a frame.
        def _fmt_line(m: dict) -> str:
            name = _clean_prompt_source(m.get("name", ""))
            uid = _clean_prompt_source(m.get("user_id", ""))
            if uid:
                return f"[{name}|id={uid}] {m['text']}"
            return f"[{name}] {m['text']}"
        spans: list[str] = []
        current: list[str] = []
        last_t = 0.0
        for m in history:
            t = _stamp(m.get("t"))
            if current and t and last_t and t - last_t >= _GAP_MARK_S:
                spans.append(_fence_user_data("\n".join(current)))
                spans.append(f"[— {ranking.gap_phrase(t - last_t)} —]")
                current = []
            current.append(_fmt_line(m))
            if t:
                last_t = max(t, _stamp(m.get("t1")))
        # One data span per stretch; the instructions around stay outside.
        spans.append(_fence_user_data("\n".join(current)))
        first_t = _stamp(history[0].get("t")) if history else 0.0
        if first_t and time.time() - first_t >= _EARLIEST_MARK_S:
            tz = self._prompt_tz()
            spans.insert(0, f"[earliest line shown: "
                            f"{datetime.fromtimestamp(first_t, tz):%H:%M}, "
                            f"{ranking.day_label(first_t, tz)}]")
        return "\n".join(spans)

    def _stickers_for_prompt(self) -> str:
        if text_only_turn():
            return ("\n\n<stickers>\nThis chat shows text only: say it in words, "
                    "without a [STICKER:tag].\n</stickers>")
        tags = self.stickers.available_tags_summary(limit=20)
        if not tags:
            return ("\n\n<stickers>\nYou have no stickers saved yet, so there is none to "
                    "send.\n</stickers>")
        return (
            "\n\n<stickers>\n"
            "[STICKER:tag] in the reply sends one of yours, alone or after the words. Send one "
            "when it says the thing better than words, never two replies running, not under a "
            f"real answer.{self._sticker_habit()} Tags, most used first:\n{tags}\n</stickers>")

    def _sticker_habit(self) -> str:
        """The admin's measured rate from owner_profile.json, if there is one."""
        path = self.owner_profile_file
        profile = self._read_owner_profile(path) if path.exists() else None
        total = (profile or {}).get("total_msgs", 0)
        if total < 20:
            return ""
        every = max(2, round(total / max(profile.get("msgs_with_image", 0), 1)))
        return f" {self.admin_name or 'The admin'} sends one about every {every} messages; keep that pace."

    def _read_owner_profile(self, path) -> Optional[dict]:
        """`path` parsed once per change, not on every prompt; None, with one
        warning per file version, when it is not a profile."""
        stamp = (path, file_stamp(path))
        if stamp != self._owner_profile_stamp:
            try:
                profile = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(profile, dict) or not all(
                        isinstance(profile.get(k, 0), (int, float))
                        and not isinstance(profile.get(k, 0), bool)
                        for k in _OWNER_PROFILE_COUNTS):
                    raise ValueError("not an object of counts")
            except (OSError, ValueError) as e:
                # One bad file must not silence the character.
                logger.warning("[Agent] owner_profile %s is unusable (%s); "
                               "using the default sticker rate", path, e)
                profile = None
            self._owner_profile = profile
            self._owner_profile_stamp = stamp
        return self._owner_profile

    @staticmethod
    def _last_user_text(history: list[dict]) -> str:
        """What a one-on-one turn's retrieval is focused on."""
        return next(
            (m.get("content", "") for m in reversed(history) if m.get("role") == "user"),
            "",
        )

    def _build_dm_prompt(self, history: list[dict], *, is_admin: bool = True,
                         proactive: bool = False, pkey: str = "",
                         proactive_cue: str = "") -> "DMPrompt":
        """The system prompt and the framed turns of a one-on-one chat; see
        `_chat_dm` for what each argument means."""
        last_user = self._last_user_text(history)
        # Static prefix first, then what changes per turn after the turns.
        system = (
            f"<persona>\n{self.persona}\n</persona>\n\n"
            f"{talk_page(self.reply_style, length=self.persona_style.length)}\n\n"
            f"{place_page(dm=True, closest=self._closest_line(dm=True) if is_admin else '', style=self.persona_style)}\n\n"
            f"{answer_format(dm=True, length=self.persona_style.length)}"
            f"{self._stickers_for_prompt()}"
        )
        # Read back from the namespace _handle_dm writes (private:<uid>).
        notes = self._examples_for_prompt(
            focus_text=last_user, conv_id=channels.learning_key(pkey))
        if pkey:
            memory_block, placed = self._memory_block(pkey, last_user)
            self._remember_recalled(pkey, placed)
            notes += self._lessons_for_prompt(channels.learning_key(pkey)) + memory_block
        blind = not proactive and TextProcessing._is_blind_content(last_user)
        turn_context = (
            f"{_TURN_CONTEXT_OPEN}{notes.strip()}\n\n"
            f"{_CANT_SEE_NOTE if blind else ''}"
            f"{'' if proactive else _dm_gap_note(history)}"
            f"{self._now_line()}\n"
            "Answer with the JSON object."
        )
        # The person's turns are framed data; the persona's turns and the
        # engine's proactive cue are not. Only role and content go out: the
        # stored times would break some endpoints.
        messages = [
            {"role": m.get("role"),
             "content": _fence_user_data(m.get("content", ""))
             if m.get("role") == "user" else m.get("content", "")}
            for m in history
        ]
        if proactive and (not messages or messages[-1].get("role") == "assistant"):
            # Chat endpoints want a trailing user turn; supply an explicit internal cue.
            content = ("(They have not written; this is your moment to say something first. One "
                       "line, if something real comes to mind: something they told you, something "
                       "of yours. Otherwise the reply is PASS.)")
            if proactive_cue:
                note = _clean_prompt_source(proactive_cue)[:_PROACTIVE_CUE_MAX_CHARS]
                content += (
                    "\nWhat it is about (a note, not their words): "
                    f"{_WEB_DESC_OPEN}{note}{_WEB_DESC_CLOSE}")
            messages = messages + [{"role": "user", "content": content}]
        return DMPrompt(system=system, messages=messages, turn_context=turn_context)
