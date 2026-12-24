"""What past material a turn sees: examples, memories and lorebook entries."""
from __future__ import annotations

import asyncio
import functools
import heapq
import json
import logging
import re
import time
from datetime import date, datetime, timedelta, timezone
from itertools import chain

from .storage import num as _num
from . import access, bonds, channels, embeddings, people, ranking, timewords
from .endpoints import embedding_endpoint
from .views import LORE_USED_FILE, lore_used
from .textproc import (
    _clean_prompt_source,
    _example_field,
    _fence_user_data,
    _focus_tokens,
)

logger = logging.getLogger("agent")

#: MEMORY_PROMPT_CHARS when an agent carries no settings record.
_MEMORY_PROMPT_CHARS = 2400
#: Below this budget the running summary may take only half of it.
_THREAD_FULL_BUDGET = 800
#: How far back a speaker still counts as present: the lines a reply reads.
_PRESENCE_LINES = 60
_SHOWN_LINES = 30
_GROUP_FACTS_MAX, _PERSON_FACTS_MAX, _PERSONS_MAX = 8, 5, 6
_EVENTS_MAX = 4
_SELF_MAX = 8
#: The log is looked up when fewer remembered items than this bear on the
#: message, for at most this many lines, each cut to this length.
_LOG_WHEN_FEWER = 3
_LOG_LINES = 3
_LOG_LINE_CHARS = 200
# A message asking what someone said.
_ASKS_SAID = re.compile(
    r"\b(?:said|say|says|told|tell|mention(?:ed)?|talk(?:ed)? about)\b"
    r"|\u8bf4\u8fc7|\u8bf4\u4e86|\u8bf4\u7684|\u63d0\u5230|\u63d0\u8fc7|"
    r"\u8bb2\u8fc7|\u8bb2\u7684|\u804a\u8fc7|\u804a\u4e86",
    re.IGNORECASE)
_MEMORY_INTRO = (
    "What you know about them and what happened here, with dates; plans may be over by "
    "now. Let it shape what you say, bring up at most one thing, and do not mention that "
    "you remembered unless they ask. What is not here you do not remember.")
#: A reply must share this many focus tokens with an item to count as using it.
_USE_OVERLAP = 2
_USE_FLUSH_S = 60.0


def _moment(t: float, tz) -> str:
    """"Mon 10 Nov 19:05"."""
    return f"{ranking.day_label(t, tz)} {datetime.fromtimestamp(t, tz):%H:%M}"


def _days_ago(t: float, now: float, tz) -> str:
    """Calendar days in `tz`, so last night's event is "yesterday" this morning."""
    days = (datetime.fromtimestamp(now, tz).date()
            - datetime.fromtimestamp(t, tz).date()).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 60:
        return f"{days} days ago"
    return f"{days // 30} months ago"


def _overlaps(ep: dict, span: tuple[float, float]) -> bool:
    t0 = _num(ep.get("t0"))
    t1 = _num(ep.get("t1")) or t0
    t0 = t0 or t1
    return bool(t0) and t0 < span[1] and t1 >= span[0]


def _plan_words(days: int) -> str:
    return "for " + {-1: "yesterday", 0: "today", 1: "tomorrow"}.get(
        days, f"{-days} days ago" if days < 0 else f"in {days} days")


def _person_header(person: str, namesake: bool = False, known: str = "") -> str:
    other = " (a different member with the same name)" if namesake else ""
    known = f" ({known})" if known else ""
    return f"About {_fence_user_data(_clean_prompt_source(person))}{other}{known}:"


class Retrieval:
    def _stored_vector(self, key: str):
        if not self.embedding_model:
            return None
        return self.embedding_cache.get(self.embedding_model, key)

    def _query_vector(self, focus_text: str):
        if not (self.embedding_model and focus_text.strip()):
            return None
        return self._stored_vector(embeddings.text_key(focus_text))

    async def _embed(self, texts: list[str], timeout_s: float) -> list:
        url, key = embedding_endpoint(
            base_url=self.base_url, api_key=self.api_key,
            embedding_base_url=self.embedding_base_url,
            embedding_api_key=self.embedding_api_key)
        async with self._model_http(url, timeout=embeddings.BATCH_TIMEOUT_S) as client:
            return await asyncio.wait_for(
                embeddings.fetch(client, url, key, self.embedding_model, texts),
                timeout_s)

    def _embedding_failed(self, exc: BaseException) -> None:
        self._embedding_retry_at = time.monotonic() + embeddings.RETRY_AFTER_S
        if not self._embedding_warned:
            self._embedding_warned = True
            logger.warning(
                "[Agent] embedding endpoint failed (model=%s, %s: %s); retrieval "
                "ranks without embeddings, next try in %ds",
                self.embedding_model, type(exc).__name__, exc,
                embeddings.RETRY_AFTER_S)

    def _embedding_answered(self) -> None:
        if self._embedding_warned:
            self._embedding_warned = False
            logger.info("[Agent] embedding endpoint answers again (model=%s)",
                        self.embedding_model)

    async def _prepare_retrieval(self, focus_text: str, memory_key: str = "") -> None:
        """Embed the query and a few new memories before the prompt is built;
        pool rows are backfilled in the background. Never raises."""
        if not self.embedding_model or time.monotonic() < self._embedding_retry_at:
            return
        model, cache = self.embedding_model, self.embedding_cache
        try:
            query = ([focus_text] if focus_text.strip()
                     and not cache.has(model, embeddings.text_key(focus_text)) else [])
            fresh = [text for text in dict.fromkeys(chain(
                (it.get("text", "") for it in self.memories.get(memory_key, [])),
                self._event_texts(memory_key)))
                if embeddings.clip(text) and not cache.has(model, embeddings.text_key(text))]
            fresh = fresh[:embeddings.BATCH_SIZE - len(query)]
            if query or fresh:
                vectors = await self._embed(query + fresh, embeddings.QUERY_TIMEOUT_S)
                if query:
                    cache.put(model, {embeddings.text_key(focus_text): vectors[0]},
                              persist=False)
                if fresh:
                    cache.put(model, {embeddings.text_key(t): v for t, v
                                      in zip(fresh, vectors[len(query):])}, persist=True)
                self._embedding_answered()
            self._start_embedding_backfill()
        except Exception as exc:
            self._embedding_failed(exc)

    def _start_embedding_backfill(self) -> None:
        """Embed every pool row and memory that has no vector yet, in the
        background, one task at a time."""
        if self._embedding_backfill is not None and not self._embedding_backfill.done():
            return
        self._reload_examples_if_stale()
        self._reload_pairs_if_stale()
        self._reload_views_if_stale()
        model, cache = self.embedding_model, self.embedding_cache
        wanted: dict[str, object] = {}
        for row in chain(self._examples_cache, self._pairs_cache,
                         self._view_examples_cache, self._view_pairs_cache):
            wanted[(row.get("_rt") or ranking.row_fields(row))[3]] = row
        for items in self.memories.values():
            for it in items:
                text = it.get("text", "")
                wanted[embeddings.text_key(text)] = text
        for conv in list(self.episode_store.data):
            for text in self._event_texts(conv):
                wanted[embeddings.text_key(text)] = text
        cache.prune(model, set(wanted))
        missing = [(key, src if isinstance(src, str) else ranking.embedding_text(src))
                   for key, src in wanted.items() if not cache.has(model, key)]
        # An empty input fails the whole batch it is in.
        missing = [(key, text) for key, text in missing if embeddings.clip(text)]
        if missing:
            self._embedding_backfill = self._spawn(self._embedding_backfill_run(missing))

    async def _embedding_backfill_run(self, missing: list[tuple[str, str]]) -> None:
        model, cache = self.embedding_model, self.embedding_cache
        try:
            for i in range(0, len(missing), embeddings.BATCH_SIZE):
                batch = missing[i:i + embeddings.BATCH_SIZE]
                vectors = await self._embed([text for _, text in batch],
                                            embeddings.BATCH_TIMEOUT_S)
                cache.put(model, {key: vec for (key, _), vec in zip(batch, vectors)},
                          persist=True)
            self._embedding_answered()
        except Exception as exc:
            self._embedding_failed(exc)

    def _lessons_for_prompt(self, conv_id: str, limit: int = 8) -> str:
        """What people in this chat taught it, from its promoted corrections:
        every turn, unranked, since a name or a fact applies whether or not
        the turn looks like the moment it was taught. Newest `limit` only."""
        if not conv_id:
            return ""
        self._reload_views_if_stale()
        current_scope = self._live_scope(conv_id)
        identity = self.persona_identity
        lessons: list[str] = []
        for row in reversed(self._view_pairs_cache):
            raw = str(row.get("lesson") or "")
            if not raw or not self._scope_authorizes(
                    row.get("scope"), current_scope, identity):
                continue
            # Filtered again here: a view file is hand-editable.
            lesson = _example_field(self._validate_memory_candidate(raw))
            if lesson and lesson not in lessons:
                lessons.append(lesson)
                if len(lessons) >= limit:
                    break
        if not lessons:
            return ""
        return (
            "\n\n<taught_here>\n"
            "What people in this chat taught you by correcting you; go by it when it applies.\n"
            f"{json.dumps(lessons[::-1], ensure_ascii=False)}\n"
            "</taught_here>"
        )

    def _examples_for_prompt(
        self,
        focus_text: str = "",
        mode: str = "",
        limit_pairs: int = 6,
        limit_good: int = 4,
        conv_id: str = "",
    ) -> str:
        """BAD/OK pairs first, then good examples, ranked by ranking.py
        (the newest when the turn gives no signal)."""
        self._reload_examples_if_stale()
        self._reload_pairs_if_stale()
        self._reload_views_if_stale()

        # Normalised like the stored scopes, or long values never match.
        current_scope = self._live_scope(conv_id)

        def _authorized_view(rows: list) -> list:
            # No conversation or no row scope authorizes nothing.
            authorized = []
            if rows and conv_id:
                identity = self.persona_identity
                authorized = [row for row in rows if self._scope_authorizes(
                    row.get("scope"), current_scope, identity)]
            # Edge-triggered warning when a non-empty view is refused whole.
            if authorized:
                self._scope_drop_warned = False
            elif rows and not self._scope_drop_warned:
                self._scope_drop_warned = True
                logger.warning(
                    "[Agent] all %d promoted row(s) refused by scope for "
                    "conv_id=%r — nothing learned can reach a prompt until "
                    "these agree. Live scope: %r. Usual causes: another character "
                    "(persona), PERSONA_VERSION was bumped, or the rows predate "
                    "the persona lineage — adopt their hash with "
                    "`personagent learned lineage adopt <hash>`.",
                    len(rows), conv_id, current_scope)
            return authorized

        scoped_pairs = _authorized_view(self._view_pairs_cache)
        scoped_examples = _authorized_view(self._view_examples_cache)
        pairs_pool = (
            self._pairs_cache + scoped_pairs
            if scoped_pairs else self._pairs_cache
        )
        examples_pool = (
            self._examples_cache + scoped_examples
            if scoped_examples else self._examples_cache
        )

        if not examples_pool and not pairs_pool:
            return ""

        focus_tokens = _focus_tokens(focus_text, self.agent_lang)
        query_vec = self._query_vector(focus_text)
        conv_key = current_scope["conv_id"]
        weights = ranking.EXAMPLE_WEIGHTS
        now = time.time()

        def _scorer(pool: list):
            # Precomputed at load; the fallback covers rows injected directly.
            lexicon = ranking.Lexicon(
                focus_tokens,
                [(ex.get("_rt") or ranking.row_fields(ex))[:2] for ex in pool])

            def _score(ex: dict) -> float:
                scenario_lc, ctx_lc, ts_epoch, key = ex.get("_rt") or ranking.row_fields(ex)
                return ranking.score(
                    weights,
                    lexical=lexicon.score((scenario_lc, ctx_lc), weights.fields),
                    similarity=None if query_vec is None else ranking.cosine(
                        query_vec, self._stored_vector(key)),
                    tier=ranking.scope_tier(ex, conv_key),
                    age_s=(now - ts_epoch) if ts_epoch else None,
                    mode_match=bool(mode) and ex.get("mode") == mode)
            return _score

        have_signal = bool(focus_tokens or mode or query_vec is not None)
        if have_signal:
            pairs = heapq.nlargest(limit_pairs, pairs_pool, key=_scorer(pairs_pool))
        else:
            pairs = pairs_pool[-limit_pairs:]

        parts = ["\n\n<examples>"]

        if pairs:
            parts.append(
                "Replies that missed, each with the better one:"
            )
            # Through `_example_field`: a row must not be able to close this block.
            for p in pairs:
                ctx = _example_field("\n".join(p.get("context", [])))
                parts.append(
                    f"\nScenario: {_example_field(p.get('scenario', '?'))}\n"
                    f"Chat:\n{ctx}\n"
                    f"[BAD] {_example_field(p.get('reply', ''))}\n"
                    f"[OK]  {_example_field(p.get('better', ''))}"
                )

        pair_chosen_set = {p.get("better", "") for p in pairs}
        if have_signal:
            goods = heapq.nlargest(
                limit_good,
                (e for e in examples_pool
                 if e.get("reply", "") not in pair_chosen_set),
                key=_scorer(examples_pool),
            )
        else:
            goods = [e for e in examples_pool
                     if e.get("reply", "") not in pair_chosen_set][-limit_good:]
        if goods:
            parts.append("\nReplies that sounded like you:")
            for e in goods:
                ctx = _example_field("\n".join(e.get("context", [])))
                parts.append(
                    f"\nScenario: {_example_field(e.get('scenario', '?'))}\n"
                    f"Chat:\n{ctx}\n"
                    f"Your reply: {_example_field(e.get('reply', ''))}"
                )

        parts.append("\n</examples>")
        return "\n".join(parts)

    # ---- memory: what a reply recalls --------------------------------------

    @staticmethod
    def _prompt_tz() -> timezone:
        """The zone of the prompt's "Current local time", so a date and a
        time word mean the same day the model is told it is."""
        from .textproc import _env_tz_offset
        return timezone(timedelta(hours=_env_tz_offset()))

    def _memory_budget(self) -> int:
        settings = getattr(self, "settings", None)
        return max(0, int(getattr(settings, "memory_prompt_chars", _MEMORY_PROMPT_CHARS)))

    def _event_texts(self, conv: str) -> list[str]:
        """A chat's event texts and its running summary, for embedding."""
        store = self.episode_store
        texts = [str(ep.get("text", "")) for ep in store.episodes(conv)]
        thread = store.thread(conv)
        if thread:
            texts.append(str(thread.get("text", "")))
        return texts

    def _thread_line(self, conv: str, budget: int | None = None) -> tuple[str, int]:
        """The running summary of earlier parts of this chat, and the
        characters of the budget it takes."""
        thread = self.episode_store.thread(conv) if conv else None
        text = _clean_prompt_source((thread or {}).get("text", "")).strip()
        if not text:
            return "", 0
        budget = self._memory_budget() if budget is None else budget
        if budget < _THREAD_FULL_BUDGET:
            text = text[:max(0, budget // 2 - 2)].strip()
            if not text:
                return "", 0
        quoted = json.dumps(text, ensure_ascii=False)
        tz = self._prompt_tz()
        from_t, to_t = _num(thread.get("from_t")), _num(thread.get("to_t"))
        span = (f" ({_moment(from_t, tz)} to {_moment(to_t, tz)})"
                if from_t and to_t else "")
        return f"Earlier in this chat{span}: {quoted}", len(quoted)

    def _bond_line(self, conv: str) -> str:
        """How the character gets on with this chat's people."""
        # Every write keeps it within the cap; an older, longer one is cut here.
        note = self.core_memory.get(conv, "").strip()[:self.CORE_MEMORY_MAX_CHARS + 3]
        return f"How you get on here: {json.dumps(note, ensure_ascii=False)}" if note else ""

    def _known_for(self, uid: str, now: float, tz) -> str:
        row = self.people_book.known(self._same_person(uid)) if uid else None
        if row and access.is_admin(uid, self._admins()) and (self.admin_relationship or (
                self.admin_name and now - row["first"] < bonds.NEW_DAYS * bonds.DAY_S)):
            # "Robin is your sister" and "you met yesterday" do not go together.
            row["first"] = 0.0
        return bonds.acquaintance(row, now, tz) if row else ""

    def _self_lines(self, conv: str, focus_text: str, now: float,
                    tz) -> tuple[list[str], list[tuple[str, str, str]]]:
        """What it has said about itself: promises due, then what shares words
        with the message, then the newest; shown oldest first."""
        today = datetime.fromtimestamp(now, tz).date()
        words = _focus_tokens(focus_text, "zh")
        ranked = []
        for i, row in enumerate(self.self_book.known_in(conv)):
            days = bonds.plan_day(row, today)
            if row.get("due") and days is None and (
                    row.get("followed") or str(row["due"]) < today.isoformat()):
                continue
            shared = len(words & _focus_tokens(row["text"], "zh"))
            ranked.append(((days is not None, shared, i), days, row))
        ranked.sort(key=lambda r: r[0], reverse=True)
        lines, placed = [], []
        for (_due, _shared, _i), days, row in sorted(ranked[:_SELF_MAX], key=lambda r: r[0][2]):
            when = _days_ago(_num(row.get("born")), now, tz)
            if row.get("due"):
                when += f"; you promised it {_plan_words(days)}" if days is not None \
                    else f"; you promised it for {row['due']}"
            lines.append(f"- {json.dumps(row['text'], ensure_ascii=False)} ({when})")
            placed.append((str(row.get("conv")), "self", str(row["id"])))
        return lines, placed

    def _recall_candidates(self, conv: str, focus_text: str, *,
                           now: float | None = None,
                           span: tuple[float, float] | None = None) -> list[dict]:
        """Every fact and event this chat may recall now, scored, best first.

        Facts: this chat's, plus what other chats' notes may reach it
        (_notes_from_rooms and the travel rules of memory.py); a fact about
        someone counts only while they are present, which a message naming
        them makes them. Events: this chat's own only."""
        now = time.time() if now is None else now
        reader = channels.dm_user(conv)
        own = [it for it in self.memories.get(conv, [])
               if isinstance(it, dict) and isinstance(it.get("text"), str)]
        recent = list(self.buffers.get(conv, []))[-_PRESENCE_LINES:]
        spoke = {str(m["user_id"]) for m in recent if m.get("user_id")}
        named = people.names_in(focus_text, own) if focus_text else set()
        present = spoke | named | self._operator_ids()
        if reader:
            present |= self._same_person(reader)
        rooms = list(self._notes_from_rooms(conv))
        if not reader and self.memory_share_rooms:
            for uid in sorted(named - spoke):
                rooms += self._room_notes_about(uid, conv)
        # The same fact noted in two rooms takes one of a person's few lines.
        known = {it["text"] for it in own}
        pool = [(conv, it) for it in own]
        for key, it in rooms:
            if isinstance(it.get("text"), str) and it["text"] not in known:
                known.add(it["text"])
                pool.append((key, it))
        facts = [(key, it) for key, it in pool
                 if not it.get("user_id") or str(it["user_id"]) in present]
        events = [ep for ep in self.episode_store.episodes(conv)
                  if isinstance(ep.get("text"), str) and ep["text"].strip()]
        if not facts and not events:
            return []

        focus_tokens = _focus_tokens(focus_text, self.agent_lang)
        query_vec = self._query_vector(focus_text)
        weights = ranking.MEMORY_WEIGHTS
        lexicon = ranking.Lexicon(focus_tokens, [(it["text"].lower(),) for _, it in facts]
                                  + [(ep["text"].lower(),) for ep in events])

        def _score(text: str, last: float, row: dict, match: bool) -> float:
            return ranking.score(
                weights,
                lexical=lexicon.score((text.lower(),), weights.fields),
                similarity=None if query_vec is None else ranking.cosine(
                    query_vec, self._stored_vector(embeddings.text_key(text))),
                age_s=now - last, importance=row.get("imp", 3),
                uses=row.get("uses") or 0, time_match=match)

        out: list[dict] = []
        for key, it in facts:
            uid = str(it.get("user_id") or "")
            written = _num(it.get("time", now))
            out.append({
                "kind": "note", "conv": key, "row": it, "when": written,
                "person": (str(it.get("user_name") or "") or uid) if uid else "",
                # One header per person, not per display name.
                "who": min(self._same_person(uid)) if uid else "",
                "match": False,
                "score": _score(it["text"], max(written, _num(it.get("used"))), it, False)})
        for ep in events:
            t1 = _num(ep.get("t1")) or _num(ep.get("t0"))
            match = bool(span) and _overlaps(ep, span)
            out.append({
                "kind": "episode", "conv": conv, "row": ep, "when": t1,
                "person": "", "match": match,
                "score": _score(ep["text"], max(t1, _num(ep.get("used"))), ep, match)})
        out.sort(key=lambda c: (-c["score"], -c["when"], str(c["row"].get("id") or "")))
        return out

    def _memory_block(self, conv: str, focus_text: str = "", *,
                      for_gate: bool = False) -> tuple[str, list[tuple[str, str, str]]]:
        """What the character knows here: the running summary, how it gets on,
        facts and events within MEMORY_PROMPT_CHARS, and its own lines; and
        (chat, kind, id) of each item placed, for `_mark_used`. The gate gets
        the summary alone."""
        budget = self._memory_budget()
        thread, spent = self._thread_line(conv, budget)
        if for_gate or not conv:
            return thread and f"\n\n{thread}", []
        now = time.time()
        tz = self._prompt_tz()
        span = timewords.resolve(focus_text, now, tz, langs=(
            getattr(self, "chat_lang", ""), self.agent_lang)) if focus_text.strip() else None
        focus = focus_text
        if not focus.strip() and thread:
            # A turn nobody started ranks by what the chat was about.
            focus = str((self.episode_store.thread(conv) or {}).get("text", ""))
        candidates = self._recall_candidates(conv, focus, now=now, span=span)
        reader = channels.dm_user(conv)
        here = self._people_here(conv)
        today = datetime.fromtimestamp(now, tz).date()

        def due_now(c: dict) -> bool:
            # A plan of somebody here is placed whatever the message is about.
            return (c["kind"] == "episode" and bonds.plan_day(c["row"], today) is not None
                    and bool(reader or here.keys() & {str(u) for u in c["row"].get("who") or []}))
        candidates.sort(key=due_now, reverse=True)

        left = budget - spent
        events_max = _EVENTS_MAX + (1 if span else 0)
        group: list[str] = []
        persons: dict[str, list[str]] = {}
        heads: dict[str, str] = {}
        events: list[str] = []
        placed: list[tuple[str, str, str]] = []
        for c in candidates:
            row, person = c["row"], c["person"]
            key = c.get("who") or person
            header = 0
            if c["kind"] == "episode":
                if len(events) >= events_max:
                    continue
                line = self._event_line(row, now, tz)
            elif not person:
                if len(group) >= _GROUP_FACTS_MAX:
                    continue
                line = self._fact_line(row, "", now)
            else:
                lines = persons.get(key)
                if lines is None and len(persons) >= _PERSONS_MAX:
                    continue
                if lines is not None and len(lines) >= _PERSON_FACTS_MAX:
                    continue
                if lines is None:
                    # Two members may share a display name; never one header.
                    namesake = any(k != key and c2 == person
                                   for k, c2 in heads.items())
                    uid = str(row.get("user_id") or "")
                    head = _person_header(person, namesake, self._known_for(uid, now, tz))
                    header = len(head) + 1
                line = self._fact_line(row, person, now)
            cost = len(line) + 1 + header
            # A smaller item further down may still fit.
            if cost > left:
                continue
            left -= cost
            if c["kind"] == "episode":
                events.append(line)
            elif not person:
                group.append(line)
            else:
                if key not in persons:
                    heads[key] = person
                    persons[key] = [head]
                persons[key].append(line)
            if row.get("id"):
                placed.append((c["conv"], c["kind"], str(row["id"])))

        past = bool(span and span[1] <= now - 60)
        quoted: list[str] = []
        if (past or _ASKS_SAID.search(focus_text)) and self._few_bear_on(
                candidates, placed, focus_text) and left > 0:
            quoted, left = self._log_lines(conv, focus_text, span if past else None, left, tz)
        nothing_from = ""
        if (past and not quoted and not any(c["match"] for c in candidates)
                and self.episode_store.episodes(conv)):
            nothing_from = timewords.phrase(span, tz=tz)
        parts: list[str] = [line for line in (thread, self._bond_line(conv)) if line]
        if group:
            head = "Things noted in this chat:" if reader else "Things noted about the group:"
            parts.append(head + "\n" + "\n".join(group))
        for lines in persons.values():
            parts.append("\n".join(lines))
        shown = {min(self._same_person(uid)) for uid in here} - persons.keys()
        for uid, name in list(here.items())[:max(0, _PERSONS_MAX - len(persons))]:
            known = self._known_for(uid, now, tz) if min(self._same_person(uid)) in shown else ""
            if known:
                parts.append(f"{_fence_user_data(_clean_prompt_source(name))}: {known}.")
        if events:
            parts.append("What happened:\n" + "\n".join(events))
        if quoted:
            parts.append("Lines from this chat's own record, as they were said "
                         "at the time shown (not now):\n" + "\n".join(quoted))
        if nothing_from:
            parts.append(f"You remember nothing from {nothing_from}.")
        said, own = self._self_lines(conv, focus, now, tz)
        placed += own
        if said:
            parts.append("What you have said about yourself; it stays true unless you now say it "
                         "changed, and a later line wins:\n" + "\n".join(said))
        if not parts:
            return "", placed
        body = "\n\n".join(parts)
        return f"\n\n<memories>\n{_MEMORY_INTRO}\n\n{body}\n</memories>\n", placed

    def _people_here(self, conv: str) -> dict[str, str]:
        """{uid: name} of who wrote the lines a reply reads, newest first."""
        reader = channels.dm_user(conv)
        if reader:
            met = self.people_book.data.get(conv, {}).get(reader, {})
            return {reader: str(met.get("name") or reader)}
        lines = list(self.buffers.get(conv, []))[-_SHOWN_LINES:]
        return {str(m["user_id"]): str(m.get("name") or "")
                for m in reversed(lines) if m.get("user_id")}

    def _few_bear_on(self, candidates: list, placed: list, focus_text: str) -> bool:
        """Do fewer than _LOG_WHEN_FEWER of the placed items share a word with
        the message or fall in the time it asks about?"""
        ids = {item_id for _c, _k, item_id in placed}
        words = _focus_tokens(focus_text, "zh")
        bearing = sum(1 for c in candidates if str(c["row"].get("id") or "") in ids and (
            c["match"] or words & _focus_tokens(str(c["row"].get("text", "")), "zh")))
        return bearing < _LOG_WHEN_FEWER

    def _log_lines(self, conv: str, focus_text: str, span, left: int,
                   tz) -> tuple[list[str], int]:
        """Up to _LOG_LINES lines of the chat's log for a message about the
        past: by its words (inside the time it names), else the newest of
        that time. Lines still in view are not repeated. (lines, budget left)"""
        log = getattr(self, "chat_log", None)
        if log is None or not log.on:
            return [], left
        # The minute's lines not written yet are read too.
        self._log_chat(conv)
        window = getattr(self, "_window_rows", None)
        in_view = {_num(r.get("seq"), int) for r in (window(conv)[1] if window else [])
                   if isinstance(r, dict)}
        since, until = (span or (0.0, 0.0))
        rows = log.read(conv)
        found = log.search(conv, focus_text, since=since, until=until, limit=_LOG_LINES,
                           lang=self.agent_lang, skip=in_view, rows=rows)
        if not found and span:
            found = log.search(conv, "", since=since, until=until, limit=_LOG_LINES,
                               skip=in_view, rows=rows)
        out = []
        for row in sorted(found, key=lambda r: r["seq"]):
            said = f"{_clean_prompt_source(row.get('name')) or '?'}: " \
                   f"{_clean_prompt_source(row.get('text'))}"[:_LOG_LINE_CHARS]
            when = datetime.fromtimestamp(row["t"], tz).strftime("%Y-%m-%d %H:%M")
            line = f"- {json.dumps(said, ensure_ascii=False)} (said {when})"
            if len(line) + 1 <= left:
                out.append(line)
                left -= len(line) + 1
        return out, left

    def _memories_for_prompt(self, group_id: str, focus_text: str = "") -> str:
        return self._memory_block(group_id, focus_text)[0]

    def _fact_line(self, it: dict, person: str, now: float) -> str:
        text = it["text"]
        if person and self.agent_lang == "zh":
            # "我喜欢猫" -> "Alice喜欢猫" (not 我们). A function, since a
            # nickname is no regex template.
            name = _clean_prompt_source(person)
            text = re.sub(r"我(?![们們])", lambda _m: name, text)
        tail = ranking.memory_age(it.get("born"), it.get("time", now), now)
        if it.get("said_by"):
            # Reported speech: one member's word about another.
            who = _clean_prompt_source(it.get("said_by_name") or it["said_by"])
            tail += f", said by {_fence_user_data(who)}"
        return f"- {json.dumps(text, ensure_ascii=False)} ({tail})"

    @staticmethod
    def _event_line(ep: dict, now: float, tz) -> str:
        """Dates made by code from the lines' own times, never by a model."""
        t0 = _num(ep.get("t0"))
        t1 = _num(ep.get("t1")) or t0
        t0 = t0 or t1
        if ep.get("rollup") and t0:
            when = ranking.month_label(t0, tz)
        elif t0:
            when = f"{ranking.date_span(t0, t1, now, tz)}, {_days_ago(t1, now, tz)}"
        else:
            when = "date unknown"
        try:
            days = (date.fromisoformat(str(ep.get("due") or ""))
                    - datetime.fromtimestamp(now, tz).date()).days
            when += f"; planned {_plan_words(days)}"
        except ValueError:
            pass
        names = [n for n in (_clean_prompt_source(n).strip()
                             for n in ep.get("names") or []) if n]
        if names:
            when += f"; {_fence_user_data(', '.join(names))}"
        return f"- {json.dumps(ep['text'], ensure_ascii=False)} ({when})"

    def _remember_recalled(self, conv: str, placed: list[tuple[str, str, str]]) -> None:
        """What this chat's latest prompt placed, for `_mark_used` after the send."""
        if not hasattr(self, "_last_recalled"):
            self._last_recalled = {}
        self._last_recalled[conv] = list(placed)

    def _recalled_row(self, conv: str, kind: str, item_id: str):
        """The live row a placed id names, or None once it is gone."""
        if kind == "episode":
            return self.episode_store.get(conv, item_id)
        if kind == "self":
            return self.self_book.get(item_id)
        return next((it for it in self.memories.get(conv, [])
                     if isinstance(it, dict) and it.get("id") == item_id), None)

    def _mark_used(self, conv: str, reply_text: str) -> None:
        """After a sent reply: each item its prompt placed that shares at least
        two focus tokens with the reply gets one more use, and a plan whose
        day has come is done with. Counted in memory, written at most once a
        minute (`_flush_memory_counters`). What the reply said about the
        character itself is kept."""
        placed = getattr(self, "_last_recalled", {}).pop(conv, None)
        self._keep_self(conv, self._self_said.pop(conv, ""))
        if not placed or not str(reply_text or "").strip():
            return
        said = _focus_tokens(str(reply_text), "zh")
        now = time.time()
        today = datetime.fromtimestamp(now, self._prompt_tz()).date()
        dirty = self.__dict__.setdefault("_memory_counts_dirty", set())
        for key, kind, item_id in placed:
            row = self._recalled_row(key, kind, item_id)
            if row is None:
                continue
            shared = len(_focus_tokens(str(row.get("text", "")), "zh") & said)
            days = bonds.plan_day(row, today)
            # A question about it shares few words with it.
            if shared and days is not None and days <= 0:
                row["followed"] = True
                dirty.add(kind)
            if shared >= _USE_OVERLAP:
                row["uses"] = int(_num(row.get("uses"))) + 1
                row["used"] = now
                dirty.add(kind)
        self._flush_memory_counters()

    def _flush_memory_counters(self, force: bool = False) -> None:
        """Write use counts kept in memory; at most once a minute unless forced.
        A count lost to a crash is harmless."""
        dirty = getattr(self, "_memory_counts_dirty", None)
        if not dirty:
            return
        tick = time.monotonic()
        last = getattr(self, "_memory_counts_flushed", None)
        if not force and last is not None and tick - last < _USE_FLUSH_S:
            return
        self._memory_counts_flushed = tick
        kinds, self._memory_counts_dirty = set(dirty), set()
        if "note" in kinds:
            self._save_memories()
        if "episode" in kinds:
            self._save_episodes()
        if "self" in kinds:
            self._save_self_book()

    def _lorebook_for_prompt(self, history: list, focus_text: str = "") -> str:
        """The entries that are always used, and at most 5 whose keywords appear in recent history or focus_text."""
        self._reload_lorebook_if_stale()
        if not self._lorebook_cache:
            return ""
        scan_pool = [focus_text.lower()] if focus_text else []
        for m in history[-10:]:
            scan_pool.append((m.get("text") or "").lower())
        scan_blob = " ".join(scan_pool)
        # Entries copied from the ones that once shipped name the admin by a placeholder.
        admin = str(getattr(self, "admin_name", "") or "").strip()
        matched = []
        for entry in self._lorebook_cache:
            if entry["always"]:
                continue
            for kw in entry["keywords"]:
                kw = kw.replace(_ADMIN_SLOT, admin.lower()) if kw else kw
                if kw and _ADMIN_SLOT not in kw and _lorebook_keyword_re(kw).search(scan_blob):
                    matched.append(entry)
                    break
            if len(matched) >= 5:
                break
        used = [entry for entry in self._lorebook_cache if entry["always"] or entry in matched]
        if not used:
            return ""
        self._lore_used(used)
        parts = ["\n\n<lorebook>"]
        for entry in used:
            content = entry["content"]
            if _ADMIN_SLOT in content:
                content = content.replace(_ADMIN_SLOT, admin or (
                    "管理员" if _CJK.search(content) else "the admin"))
            parts.append(f"\n[{entry['name']}] {content}")
        parts.append("\n</lorebook>")
        return "".join(parts)

    def _lore_used(self, entries: list[dict]) -> None:
        """Keep, to the hour, when each entry was last in a prompt: the page tells the day."""
        folder, now = self.memory_file.parent, int(time.time())
        times, fresh = lore_used(folder), [embeddings.text_key(entry["content"]) for entry in entries]
        if any(now - times.get(key, 0) > 3600 for key in fresh):
            present = {embeddings.text_key(entry["content"]) for entry in self._lorebook_cache}
            self._save_json(folder / LORE_USED_FILE, {key: at for key, at in times.items() if key in present}
                            | dict.fromkeys(fresh, now), "lore_used")


# A letter or digit that continues a Latin or Cyrillic word. CJK beside a
# keyword does not ("帮我google一下"), so `\b` would be wrong here.
_WORDISH = r"0-9a-zÀ-ɏЀ-ӿ"
_CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯豈-﫿]")


_ADMIN_SLOT = "{admin_name}"


@functools.lru_cache(maxsize=2048)
def _lorebook_keyword_re(kw: str) -> re.Pattern:
    """A lorebook keyword as a whole word: "mid" not in "midnight", 区 not
    in 小区, 88 not in G1880."""
    if kw.isdigit():
        # A number meme stands alone and may run on: 88, 2333333.
        return re.compile(rf"(?<![{_WORDISH}.]){re.escape(kw)}{re.escape(kw[-1])}*"
                          rf"(?![{_WORDISH}])")
    if len(kw) == 1 and _CJK.match(kw):
        return re.compile(rf"(?<!\w){re.escape(kw)}(?!\w)")
    head = rf"(?<![{_WORDISH}])" if re.match(rf"[{_WORDISH}]", kw) else ""
    if re.search(r"[a-zÀ-ɏЀ-ӿ]$", kw):
        tail = rf"(?![{_WORDISH}])"
    elif kw[-1:].isdigit() and not re.search(r"[a-z]", kw):
        tail = r"(?!\d)"
    else:
        tail = ""
    return re.compile(head + re.escape(kw) + tail)
