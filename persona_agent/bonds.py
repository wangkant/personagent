"""What the character has said about itself (runtime/self.json), how long it
has known each person (runtime/people.json), and what each chat is called
where it is (runtime/chats.json). Dates come from code."""
from __future__ import annotations

import json
import re
import time
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Optional

from . import memstore
from .storage import load_rebuildable_json, save_state_text
from .storage import num as _num

SELF_MAX = 200
#: A plan is brought up from the day before it to this many days after.
PLAN_DAYS_AFTER = 3
PEOPLE_MAX = 500
PLACES_MAX = 1000
LINK_CHARS = 512
#: Somebody met less than this many days ago is new.
NEW_DAYS = 14
DAY_S = 86400.0

_PROMISE = re.compile(r"\s*(\d{4}-\d{2}-\d{2})[\s:,.，。：、-]*(.*)", re.DOTALL)
#: Said to somebody or about them, so it stays in the chat it was said in.
_OF_SOMEBODY = re.compile(
    r"\bt['’]"
    r"|\b(?:you|your|yours|yoursel(?:f|ves)|y['’]?all|u|ur|du|dich|dir|dein\w*|ihr|ihre[mnrs]?|euch|euer|eure\w*|te|toi|ton|ta|tes"
    r"|vous|votre|vos|tú|ti|tus?|tuy[oa]s?|contigo|usted\w*|vosotr[oa]s|vuestr[oa]s?|voc[êe]\w*|vcs?|cê|teus?|tuas?|seus?|suas?|ты|тебя|тебе"
    r"|тобо[йю]|тво\w+|вы|вас|вам|вами|ваш\w*"
    r"|he|him|his|she|hers?|they|them|theirs?|er|ihn|ihm|ihnen|sie|sein[a-z]{1,2}|ils?|elles?|lui|leurs?"
    r"|él|ell[ao]s?|sus?|[dn]?el[ea]s?|lhes?|он[аи]?|его|е[её]|ему|ей|их|им|ими|ними|н(?:[её]м|е[йёе])|них|ним)\b"
    r"|[你您妳她]|(?<![其吉])他|あなた|アナタ|あんた|アンタ(?!ッ)|貴[方女様]|きみ(?!どり)|キミ|君(?!子)|お前(?!菜)|おまえ|オマエ|てめ[えぇ]|彼(?!岸)|あの[人子]|あいつ|너(?!무)|너희|당신|그대(?!로)"
    r"|(?<![가-힣])(?:네가|니(?:가|들|네|도|한테|랑)?(?![가-힣])|(?:넌|널)(?![가-힣])|네(?=\s+(?!명|개|시|번|살|달|마리|장|권|잔|병|대|곳|가지|배)[가-힣])|자네)"
    r"|(?<![가-힣])그(?:녀|는|가|를|의|에게|분|들| 사람)|[걔쟤얘](?!기)",
    re.IGNORECASE)


def split_promise(line: str) -> tuple[str, str]:
    """(day, text) of a line that opens on a date, else ("", line)."""
    m = _PROMISE.fullmatch(line)
    if not m:
        return "", line
    try:
        return date.fromisoformat(m.group(1)).isoformat(), m.group(2).strip()
    except ValueError:
        return "", line


def of_somebody(text: str) -> bool:
    return bool(_OF_SOMEBODY.search(text))


def plan_day(row: dict, today: date) -> Optional[int]:
    """Days from `today` to the row's plan while it is worth bringing up."""
    try:
        days = (date.fromisoformat(str(row.get("due") or "")) - today).days
    except ValueError:
        return None
    return days if not row.get("followed") and -PLAN_DAYS_AFTER <= days <= 1 else None


class SelfBook:
    """[{id, text, born, conv, all, of, due?, followed?, refs?}], oldest first.
    `all` rows are known in every chat, the rest only where they were said.
    `of` is the character that said it (lineage.py); `who` is the present one,
    and what another said waits until that one is back."""

    def __init__(self, path: Path):
        self.path = Path(path)

        def rows(data) -> list[dict]:
            return [row for row in data if memstore.readable_row(row)]
        self.rows: list[dict] = load_rebuildable_json(self.path, rows) or []
        self.who = 1

    def save(self) -> None:
        memstore.save_json(self.path, self.rows)

    def add(self, text: str, conv: str, now: float, *, everywhere: bool = False,
            due: str = "", refs: Iterable[int] = ()) -> dict:
        row = {"id": memstore.new_id("s", {str(r.get("id")) for r in self.rows}),
               "text": text, "born": now, "conv": conv, "all": everywhere, "of": self.who}
        if due:
            row["due"] = due
        if refs:
            row["refs"] = list(refs)
        self.rows.append(row)
        return row

    def get(self, row_id: str) -> Optional[dict]:
        return next((r for r in self.rows if r.get("id") == row_id), None)

    def said_in(self, conv: str) -> list[dict]:
        return [r for r in self.rows if r.get("conv") == conv]

    def own(self) -> list[dict]:
        return [r for r in self.rows if r.get("of", 1) == self.who]

    def known_in(self, conv: str) -> list[dict]:
        return [r for r in self.own() if r.get("all") or r.get("conv") == conv]

    def remove(self, gone: Iterable[dict]) -> bool:
        ids = {id(r) for r in gone}
        kept = [r for r in self.rows if id(r) not in ids]
        changed = len(kept) != len(self.rows)
        self.rows = kept
        return changed


class PeopleBook:
    """{conv: {uid: {name, first, last, prev, days, since}}}: `days` counts the
    days they wrote since `since`; `prev` is the day before the last one."""

    def __init__(self, path: Path):
        self.path = Path(path)

        def chats(data) -> dict:
            return {conv: {uid: row for uid, row in people.items() if isinstance(row, dict)}
                    for conv, people in data.items()}
        self.data: dict[str, dict[str, dict]] = load_rebuildable_json(self.path, chats) or {}

    def met(self, conv: str, uid: str, name: str, now: float, tz, earlier) -> None:
        """They wrote. Written once a day per person. `earlier()` gives the
        (first, last) time they were around before this book began; a first
        time of 0 means nobody can tell."""
        people = self.data.setdefault(conv, {})
        row = people.get(uid)
        if row is None:
            first, last = earlier()
            row = people[uid] = {"first": first, "last": last,
                                 "prev": 0.0, "days": 0, "since": now}
            if len(people) > PEOPLE_MAX:
                del people[min(people, key=lambda u: _num(people[u].get("last")))]
        elif _day(_num(row.get("last")), tz) == _day(now, tz):
            return
        if _day(_num(row["last"]), tz) != _day(now, tz):
            row["prev"] = row["last"]
        row.update(name=name, last=now, days=int(_num(row.get("days"))) + 1)
        self.save()

    def began(self) -> float:
        return min((_num(row.get("since")) for people in self.data.values()
                    for row in people.values()), default=0.0)

    def save(self) -> None:
        memstore.save_json(self.path, self.data)

    def drop_conv(self, conv: str) -> None:
        if self.data.pop(conv, None) is not None:
            self.save()

    def forget(self, uid: str) -> bool:
        """This person's rows go, in every chat."""
        kept = {conv: {u: row for u, row in people.items() if u != uid} for conv, people in self.data.items()}
        kept = {conv: people for conv, people in kept.items() if people}
        if kept == self.data:
            return False
        self.data = kept
        self.save()
        return True

    def known(self, uids: Iterable[str]) -> Optional[dict]:
        """One person's record over all their chats and accounts."""
        rows = [people[uid] for people in self.data.values() for uid in uids if uid in people]
        if not rows:
            return None
        return {"first": min(_num(r.get("first")) for r in rows),
                "last": max(_num(r.get("last")) for r in rows),
                "seen": [_num(r.get(at)) for r in rows for at in ("last", "prev")],
                "since": min(_num(r.get("since")) for r in rows),
                "days": max(int(_num(r.get("days"))) for r in rows)}


def web_link(value) -> str:
    """An https address as it stands, else ""."""
    text = value if isinstance(value, str) else ""
    ok = text.startswith("https://") and len(text) <= LINK_CHARS and text.isprintable() and " " not in text
    return text if ok else ""


class Places:
    """{conv: {name, link, parent, at}}: a group's own name and address, as its
    messages bring them, the group it is a thread of, and when somebody last
    wrote in the chat."""

    #: While only the time moves, write at most this often.
    TOUCH_FLUSH_S = 300.0

    def __init__(self, path: Path):
        self.path = Path(path)

        def rows(data) -> dict:
            return {conv: {"name": str(row.get("name") or ""), "link": web_link(row.get("link")),
                           "parent": str(row.get("parent") or ""), "at": _num(row.get("at"))}
                    for conv, row in data.items() if isinstance(row, dict)}
        self.data: dict[str, dict] = load_rebuildable_json(self.path, rows) or {}
        self._dirty = False
        self._flushed_at = float("-inf")

    def heard(self, conv: str, at: float, name: str = "", link="", parent: str = "") -> None:
        """A message came in there; what it does not name stays as it was."""
        old = self.data.get(conv)
        row = {"name": name or (old or {}).get("name", ""), "link": web_link(link) or (old or {}).get("link", ""),
               "parent": parent or (old or {}).get("parent", ""), "at": max(at, _num((old or {}).get("at")))}
        self.data[conv] = row
        if len(self.data) > PLACES_MAX:
            del self.data[min(self.data, key=lambda key: self.data[key]["at"])]
        self._dirty = True
        self.flush(force=old is None or {**old, "at": 0} != {**row, "at": 0})

    def forget(self, conv: str) -> bool:
        if self.data.pop(conv, None) is None:
            return False
        self._dirty = True
        self.flush(force=True)
        return True

    def flush(self, force: bool = False) -> None:
        now = time.monotonic()
        if self._dirty and (force or now - self._flushed_at >= self.TOUCH_FLUSH_S):
            # No fsync: the next message brings a lost entry back.
            self._dirty = not save_state_text(self.path, json.dumps(
                self.data, ensure_ascii=False, separators=(",", ":")))
            self._flushed_at = now


def _day(t: float, tz) -> date:
    return datetime.fromtimestamp(t, tz).date()


def _count(n: int, unit: str) -> str:
    return f"{n} {unit}{'' if n == 1 else 's'}"


def _length(days: int) -> str:
    if days < 14:
        return _count(days, "day")
    if days < 60:
        return _count(days // 7, "week")
    if days < 730:
        return _count(days // 30, "month")
    return _count(days // 365, "year")


def acquaintance(row: dict, now: float, tz) -> str:
    """"you have known each other for 5 months, talking most weeks; last time
    3 weeks ago"."""
    today = _day(now, tz)
    before = max((t for t in row["seen"] if t and _day(t, tz) != today), default=0.0)
    away = (today - _day(before, tz)).days if before else 0
    last = f"last time {_length(away)} ago" if away >= 3 else ""
    if not row["first"]:
        return last
    known = (today - _day(row["first"], tz)).days
    if known <= 0:
        return "you have only just met"
    if known < NEW_DAYS:
        text = "you met yesterday" if known == 1 else f"you met {known} days ago"
    else:
        text = f"you have known each other for {_length(known)}"
        counted = (today - _day(row["since"], tz)).days
        if counted >= 14:
            share = row["days"] / counted
            text += (", talking most days" if share >= 0.5 else
                     ", talking most weeks" if share >= 0.1 else ", talking now and then")
    return f"{text}; {last}" if last else text
