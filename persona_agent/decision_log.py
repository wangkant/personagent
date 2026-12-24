"""Recent speak decisions per conversation, in memory for `personagent chat`;
what is kept of them on disk is beside each chat's log (chatlog.py)."""
from __future__ import annotations

import contextvars
import threading
import time
from collections import OrderedDict, deque

MAX_PER_CONVERSATION = 50
MAX_CONVERSATIONS = 256
EXCERPT_CHARS = 60
NAME_CHARS = 32
_REASON_CHARS = 80
# Outcomes of a call: each person who called gets their own row.
_PER_PERSON = frozenset({"model failed", "blocked", "delivery failed",
                         "answered together"})


# The web searches of the turn under way; a list shared by reference, so a
# task the turn starts adds to the same one.
_SEARCHES: contextvars.ContextVar = contextvars.ContextVar("turn_searches", default=None)


def start_turn() -> list:
    searches: list = []
    _SEARCHES.set(searches)
    return searches


def note_search(query: str) -> None:
    searches = _SEARCHES.get()
    if searches is not None:
        searches.append(query)


def _searched() -> bool:
    """Whether the turn searched, told once: the next turn starts with none."""
    searches = _SEARCHES.get()
    found = bool(searches)
    if found:
        searches.clear()
    return found


def _clip(text, limit: int) -> str:
    value = "".join(ch if ch.isprintable() else " " for ch in str(text or ""))
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit - 1] + "…"


class DecisionLog:
    def __init__(self, per_conversation: int = MAX_PER_CONVERSATION,
                 conversations: int = MAX_CONVERSATIONS) -> None:
        self.per_conversation = per_conversation
        self.max_conversations = conversations
        self._rows: OrderedDict[str, deque] = OrderedDict()
        self._lock = threading.Lock()

    def record(self, conv_id: str, mode: str, spoke: bool, reason: str,
               excerpt: str = "", *, answered: str = "", sender: str = "",
               now: float | None = None) -> bool:
        key = str(conv_id or "")
        row = {"ts": time.time() if now is None else float(now),
               "mode": _clip(mode, 16), "spoke": bool(spoke),
               "reason": _clip(reason, _REASON_CHARS),
               "excerpt": _clip(excerpt, EXCERPT_CHARS),
               "answered": _clip(answered, EXCERPT_CHARS) if spoke else "",
               "sender": _clip(sender, NAME_CHARS), "count": 1}
        if spoke:
            row["searched"] = _searched()
        with self._lock:
            rows = self._rows.pop(key, None)
            if rows is None:
                rows = deque(maxlen=self.per_conversation)
            last = rows[-1] if rows else None
            # A run of identical silences (every message below the trigger
            # count) is one line, or it would push out every real decision.
            # A failure that silenced someone else is not the same line.
            if (last is not None and not spoke and not last["spoke"]
                    and last["mode"] == row["mode"]
                    and last["reason"] == row["reason"]
                    and (row["reason"] not in _PER_PERSON
                         or last["sender"] == row["sender"])):
                row["count"] = last["count"] + 1
                rows[-1] = row
            else:
                rows.append(row)
            self._rows[key] = rows
            while len(self._rows) > self.max_conversations:
                self._rows.popitem(last=False)
        return bool(row.get("searched"))

    def recent(self, conv_id: str) -> list[dict]:
        """Newest first."""
        with self._lock:
            rows = self._rows.get(str(conv_id or ""))
            return [dict(r) for r in reversed(rows)] if rows else []

    def drop_where(self, conv_id: str, gone) -> int:
        """Remove one conversation's rows whose message or answer `gone(text)`
        holds; how many went."""
        with self._lock:
            rows = self._rows.get(str(conv_id or ""))
            if not rows:
                return 0
            kept = [r for r in rows if not (gone(r["excerpt"]) or gone(r["answered"]))]
            cut = len(rows) - len(kept)
            rows.clear()
            rows.extend(kept)
            return cut

    def forget(self, conv_id: str, senders=None) -> None:
        """A forgotten chat's rows go; with `senders`, only those these people's messages led to."""
        with self._lock:
            rows = self._rows.pop(str(conv_id or ""), None)
            if rows is None or senders is None:
                return
            names = {_clip(name, NAME_CHARS) for name in senders}
            self._rows[str(conv_id)] = deque((r for r in rows if r["sender"] not in names), rows.maxlen)

    def clear(self) -> None:
        with self._lock:
            self._rows.clear()


LOG = DecisionLog()


def record(conv_id: str, mode: str, spoke: bool, reason: str,
           excerpt: str = "", *, answered: str = "", sender: str = "") -> bool:
    """Note a final speak or stay-quiet decision; whether the web was searched
    for what it said. `answered` is the message a reply answered; `sender`
    wrote that message, or the one it let pass."""
    return LOG.record(conv_id, mode, spoke, reason, excerpt,
                      answered=answered, sender=sender)
