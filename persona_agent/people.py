"""Who is the same person across chats. Only the operator is linked: every
admin account (ADMIN_IDS) and every page chat id (`browser:<token>`, minted
anew on New chat). Nobody else is ever linked, whatever a chat claims."""
from __future__ import annotations

import re
from typing import Callable, Iterable

from . import access, channels

_PAGE_PREFIX = access.PAGE_PLATFORM + ":"
_CJK_CHARS = "぀-ヿ㐀-鿿가-힯豈-﫿"
_CJK = re.compile(f"[{_CJK_CHARS}]")
#: A letter or digit of a script that puts spaces between words.
_SPACED = rf"[^\W{_CJK_CHARS}]"
_RUN = re.compile(rf"[{_CJK_CHARS}]+|{_SPACED}+")
_CYRILLIC = re.compile("[\u0400-\u04ff]")
#: A family name before a given name of two characters: 王小明, 김민수.
_FULL_CJK = re.compile("[\u4e00-\u9fff\uac00-\ud7af]{3}")


def is_page_id(uid: str) -> bool:
    return str(uid or "").startswith(_PAGE_PREFIX)


def operator_ids(admins: Iterable[str], memories: dict, met: Iterable[str] = ()) -> frozenset[str]:
    """The admin ids plus every page id memory.json knows, as a key or as a
    note's subject, and those among the ids `met`."""
    ids = {str(a) for a in admins if a} | {uid for uid in met if is_page_id(uid)}
    for key, rows in memories.items():
        uid = channels.dm_user(key)
        if is_page_id(uid):
            ids.add(uid)
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and is_page_id(row.get("user_id")):
                ids.add(str(row["user_id"]))
    return frozenset(ids)


def same_person(uid: str, operator: frozenset[str]) -> frozenset[str]:
    """Every id that is `uid`'s person: the operator set for the operator,
    else just `uid`."""
    uid = str(uid or "")
    if not uid:
        return frozenset()
    if uid in operator or is_page_id(uid):
        return frozenset(operator | {uid})
    return frozenset({uid})


def is_operator_dm(key: str, operator: frozenset[str]) -> bool:
    uid = channels.dm_user(key)
    return bool(uid) and (uid in operator or is_page_id(uid))


def names_in(text: str, rows: Iterable[dict]) -> set[str]:
    """Subjects of `rows` whose display name (2+ characters) `text` names:
    whole words in spaced scripts, any substring for CJK; any case."""
    low = str(text or "").lower()
    found: set[str] = set()
    for row in rows:
        uid, name = str(row.get("user_id") or ""), str(row.get("user_name") or "").strip()
        if not uid or len(name) < 2 or uid in found:
            continue
        if _in(low, name.lower()):
            found.add(uid)
    return found


def _in(low: str, name: str) -> bool:
    if _CJK.search(name):
        return name in low
    return bool(re.search(rf"(?<!{_SPACED}){re.escape(name)}(?!{_SPACED})", low))


def names_part_of(text: str, names: Iterable[str]) -> bool:
    """Does `text` hold any word of any of these display names: "Alice" of
    Alice Smith, 小明 of 小明🌸 or 王小明?"""
    low = str(text or "").lower()
    parts: set[str] = set()
    for name in names:
        for run in _RUN.findall(str(name or "").lower()):
            parts.add(run)
            if _CJK.search(run) and len(run) in (3, 4):
                parts.add(run[-2:])
    return any(len(part) > 1 and _in(low, part) for part in parts)


def naming(names: Iterable[str], shared: Iterable[str] = (), never: Iterable[str] = ()) -> Callable[[str], bool]:
    """A test whether a text names somebody called `names`: by the whole name, or by one word of it ("Alice" of
    Alice Smith) that is not `shared` with others. A capital counts, so Will does not claim every "will"; what is
    in `never` (everyday words, the operator's own name) names nobody."""
    shared, never = {str(w).lower() for w in shared}, {str(w).lower() for w in never}
    words, phrases = set(), set()
    for name in {" ".join(str(n or "").split()) for n in names}:
        runs = _RUN.findall(name)
        if len(runs) != 1 and len(name) > 1 and name.lower() not in never:
            phrases.add(name.lower())
        for run in runs:
            # Its own only word is the name, whoever else has it too.
            taken = never if len(runs) == 1 else shared | never
            parts = [run, *([run[1:]] if _FULL_CJK.fullmatch(run) else [])]
            words |= {part for part in parts if part.lower() not in taken
                      and len(part) > (1 if _CJK.search(run) or len(runs) == 1 else 2)
                      and not (part.isdigit() and len(runs) > 1)}

    def hit(text: str) -> bool:
        text = str(text or "")
        low = text.lower()
        if any(_in(low, phrase) for phrase in phrases):
            return True
        found = set(_RUN.findall(text))
        return any(word in low if _CJK.search(word) else any(_is_name(word, other) for other in found)
                   for word in words)
    return hit


def _is_name(name: str, word: str) -> bool:
    """`word` is the name, or a case of it: Theos in German, Анны in Russian."""
    if name[:1].isupper() and not word[:1].isupper():
        return False
    name, word = name.lower(), word.lower()
    if _CYRILLIC.search(name) and len(name) > 3:
        stem = name[:-1] if name[-1] in "аяйьео" else name
        return word.startswith(stem) and len(word) <= len(name) + (2 if len(name) > 4 else 1)
    return word in (name, name + "s")


def words_of(names: Iterable[str]) -> set[str]:
    """Every word of these display names, in lower case."""
    return {run.lower() for name in names for run in _RUN.findall(str(name or ""))}
