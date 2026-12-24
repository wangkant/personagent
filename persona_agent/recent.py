"""The recent lines of each chat on disk (runtime/recent.json), so a restart
does not lose the conversation. Rebuildable: written without fsync, and a
damaged file is moved aside and every chat starts empty."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

from .storage import load_rebuildable_json, shorten
from .storage import num as _num

FORMAT = 1
KEEP_HOURS = 72.0
MAX_CONVS = 256
LINES_MAX = 60
SPILL_MAX = 240
DM_MAX = 60
#: What a private chat longer than DM_MAX is cut down to: its last lines are always held.
DM_KEPT = 40
DM_SPILL_MAX = 120
UNANSWERED_MAX = 3

#: Each list of a chat's entry and how many of its newest rows are kept.
CAPS = {"lines": LINES_MAX, "spill": SPILL_MAX, "dm": DM_MAX,
        "dm_spill": DM_SPILL_MAX, "unanswered": UNANSWERED_MAX}

#: Times kept per chat beside its lines (see clean_entry).
MARKS = ("heard", "reply", "opener", "proactive")


class Waiting(str):
    """A private message not answered yet, when (`at`) and by whom (`name`);
    `mid` tells a resend of it, `kept` one that waited on disk, and `seq` is
    its line in the chat's log once the character let it pass."""
    mid, kept, seq, at, name = "", False, 0, 0.0, ""

    @classmethod
    def said(cls, text: str, mid: str, seq: int = 0, at: float = 0.0, name: str = "") -> "Waiting":
        line = cls(text)
        line.mid, line.seq, line.at, line.name = mid, seq, at, name
        return line

    @classmethod
    def restored(cls, row) -> "Waiting":
        row = row if isinstance(row, dict) else {"text": row}
        line = cls.said(row["text"], str(row.get("mid") or ""), _num(row.get("seq"), int),
                        _num(row.get("at")) or time.time(), str(row.get("name") or ""))
        line.kept = bool(line.mid)
        return line

    @staticmethod
    def row(said: str) -> dict:
        return {"text": str(said), **{key: getattr(said, key) for key in ("mid", "seq", "at", "name")
                                      if getattr(said, key, "")}}


def clean_entry(entry: dict) -> tuple[dict, int]:
    """One chat's entry with every list capped to its newest rows: (entry,
    how many spill rows did not fit)."""
    out: dict = {"seq": _num(entry.get("seq"), int),
                 "folded_upto": _num(entry.get("folded_upto"), int),
                 "last_at": _num(entry.get("last_at"))}
    marks = entry.get("marks")
    # When somebody last wrote, and it last spoke, opened, or tried to open there: a restart must not
    # make it speak first again where it was just ignored.
    out["marks"] = {k: _num(v) for k, v in marks.items()
                    if k in MARKS and _num(v) > 0} if isinstance(marks, dict) else {}
    lost = 0
    for key, cap in CAPS.items():
        rows = entry.get(key)
        rows = list(rows) if isinstance(rows, list) else []
        if key == "unanswered":
            rows = [r for r in rows if isinstance(r, str) or isinstance(r, dict) and isinstance(r.get("text"), str)]
        else:
            rows = [r for r in rows if isinstance(r, dict)]
        if len(rows) > cap:
            if key in ("spill", "dm_spill"):
                lost += len(rows) - cap
            rows = rows[-cap:]
        out[key] = rows
    return out, lost


def _parse(data) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("convs"), dict):
        raise ValueError("not a recent.json")
    return {str(conv): clean_entry(entry)[0]
            for conv, entry in data["convs"].items() if isinstance(entry, dict)}


class RecentStore:
    """{conv: entry}; see `clean_entry` for an entry's keys."""

    def __init__(self, path: Path, keep_hours: float = KEEP_HOURS,
                 max_convs: int = MAX_CONVS):
        self.path = Path(path)
        self.keep_hours = keep_hours
        self.max_convs = max_convs
        self.convs: dict[str, dict] = {}

    def load(self) -> dict:
        self.convs = load_rebuildable_json(self.path, _parse) or {}
        return self.convs

    def snapshot(self, conv: str) -> Optional[dict]:
        return self.convs.get(conv)

    def put(self, conv: str, state: dict) -> int:
        """Store a chat's entry, capped; returns the spill rows that did not fit."""
        entry, lost = clean_entry(state)
        self.convs[conv] = entry
        return lost

    def drop(self, conv: str) -> bool:
        return self.convs.pop(conv, None) is not None

    def trim(self, now: Optional[float] = None) -> list[str]:
        """Drop chats quiet for longer than keep_hours, then all but the
        newest max_convs; returns the dropped keys."""
        now = time.time() if now is None else now
        cutoff = now - self.keep_hours * 3600.0
        order = sorted(self.convs, key=lambda c: self.convs[c]["last_at"],
                       reverse=True)
        keep = [c for c in order if self.convs[c]["last_at"] >= cutoff][:self.max_convs]
        kept = set(keep)
        dropped = [c for c in order if c not in kept]
        for conv in dropped:
            del self.convs[conv]
        return dropped

    def write(self) -> None:
        shorten(self.path, json.dumps(
            {"format": FORMAT, "convs": self.convs}, ensure_ascii=False,
            separators=(",", ":")), fsync=False)

    def delete(self) -> None:
        """MEMORY_KEEP_RECENT=false: nothing of the chats stays on disk."""
        self.convs = {}
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass
