"""The chats panel: every chat in one list, what was said and decided in each,
and this page's own chat. All of it is read from the home's files, whether the
character runs or not; forgetting goes through the character where it does."""
from __future__ import annotations

import asyncio
from bisect import bisect_left, bisect_right
from collections import OrderedDict
from dataclasses import dataclass
import json
from pathlib import Path
import threading
import time

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from .. import access, approvals, channels, chatlog, pagechat, people
from ..astrbot_install import AstrBotInstallation
from ..decision_log import _clip
from ..direct import base as direct_base
from ..settings import AgentSettings
from ..storage import atomic_write_text, remove
from ..storage import num as _num
from . import received
from .learned import _env, _runtime, _secrets
from .memory import stamped

ERRORS: frozenset[str] = frozenset({"paused"})

#: The page's own chat, whichever thread of it is open.
PAGE = "page"
LISTED = 300
PREVIEW_CHARS = 160
#: The count of new lines says "this many or more" from here on.
NEW_MAX = 99
#: What of a log the list reads, and of its moments: the newest is the last.
TAIL, MOMENT_TAIL = 64 * 1024, 4 * 1024
LINES, LINES_MAX = 60, 200
#: Chats whose whole log stays parsed.
OPEN_KEPT = 4


class _Reader:
    """What was read of each file, read again only once it changed. One that
    cannot be read for an instant keeps its last reading; one that went has none."""

    def __init__(self, keep: int = 0):
        self.keep, self.held = keep, OrderedDict()

    def __call__(self, path: Path, load, nothing):
        try:
            stat = path.stat()
            stamp = stat.st_mtime_ns, stat.st_size
            if path not in self.held or self.held[path][0] != stamp:
                self.held[path] = stamp, load(path)
        except FileNotFoundError:
            self.held.pop(path, None)
            return nothing
        except (OSError, ValueError):
            if path not in self.held:
                return nothing
        self.held.move_to_end(path)
        found = self.held[path][1]
        while self.keep and len(self.held) > self.keep:
            self.held.popitem(last=False)
        return found


def _table(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _tables(path: Path) -> dict[str, dict]:
    return {str(key): row for key, row in _table(path).items() if isinstance(row, dict)}


def _filled(path: Path) -> frozenset[str]:
    """The chats a store holds something of."""
    return frozenset(str(conv) for conv, rows in _table(path).items() if rows)


def _connectors(path: Path) -> dict[str, str]:
    """{chat: the connector its messages come by}."""
    return {conv: str(row.get("connector_id") or "") for conv, row in _tables(path).items()}


def _recent(path: Path) -> dict[str, list[str]]:
    """{chat: its private messages that no turn has read yet}: one that was let pass has its line in the log."""
    convs = _table(path).get("convs")
    return {str(conv): [str(row.get("text")) for row in entry.get("unanswered") or []
                        if isinstance(row, dict) and not row.get("seq")]
            for conv, entry in (convs if isinstance(convs, dict) else {}).items() if isinstance(entry, dict)}


def _approved(path: Path) -> dict[str, dict]:
    """{chat: its row in approvals.json}."""
    rows = _table(path).get("approved")
    return {channels.dm_routing_key(row["id"]) if row.get("kind") == "dm" else str(row["id"]): row
            for row in (rows if isinstance(rows, list) else []) if isinstance(row, dict) and row.get("id")}


def _speaker(path: Path) -> str:
    """The first person heard in a log: tells the private chat an unnamed one is."""
    return next((row["user_id"] for row in chatlog.read_rows(path) if row["user_id"]), "")


@dataclass(frozen=True)
class _Tail:
    """The end of a log: its last line, the highest number given out (that line
    may be forgotten since), the last name there that is not the character's,
    and of each line (number, time, own)."""
    last: dict | None
    end: int
    name: str
    lines: tuple[tuple[int, float, bool], ...]
    whole: bool


def _tail(path: Path) -> _Tail:
    whole = path.stat().st_size <= TAIL
    read = chatlog.read_rows(path, TAIL)
    rows = [row for row in read if not row.get("gone")]
    return _Tail(rows[-1] if rows else None, read[-1]["seq"] if read else 0,
                 next((row["name"] for row in reversed(rows) if not row.get("self") and row["name"]), ""),
                 tuple((row["seq"], row["t"], bool(row.get("self"))) for row in rows), whole)


def _last_moment(path: Path) -> dict | None:
    rows = chatlog.read_moments(path, MOMENT_TAIL)
    return rows[-1] if rows else None


def _end(row: dict) -> float:
    return row.get("t1") or row["t"]


# ---------------------------------------------------------------- one chat's rows

def _answered(lines: list[dict], at: int, moment: dict, spoken: dict[int, dict]) -> bool:
    """Whether the line at `at`, let pass first, got its answer: it grew by
    another message of the same person, and the character's line follows."""
    after = lines[at + 1] if at + 1 < len(lines) else None
    if after is None or not after.get("self"):
        return False
    said = spoken.get(after["seq"])
    # An own line without a moment is an apology for a failure, or answers a memory command.
    return said["mode"] != "proactive" if said else moment["reason"] != "model failed"


def _decision(moment: dict) -> dict:
    return {"mode": moment["mode"], "reason": moment["reason"], "why": moment.get("why", "")}


def timeline(lines: list[dict], moments: list[dict], waiting: list[str], *, reader: str, mine) -> list[dict]:
    """A chat's lines, each reply with why it came and each silence after the
    line it let pass. `reader`: whose private chat it is; `waiting`: what they
    wrote that has no line yet."""
    spoken = {m["seq"]: m for m in moments if m["spoke"]}
    seqs = [line["seq"] for line in lines]
    after: dict[int, list[dict]] = {}
    for moment in moments:
        if moment["spoke"]:
            continue
        if reader:
            # Its words became a line with the next turn that said something.
            at = bisect_left(seqs, moment["seq"])
            while at < len(lines) and lines[at].get("self"):
                at += 1
        else:
            at = bisect_right(seqs, moment["seq"]) - 1
            if at < 0 or seqs[at] < moment["from"]:
                continue
        if at < len(lines) and _answered(lines, at, moment, spoken):
            at -= 1
            if reader or at < 0 or seqs[at] < moment["from"] or moment["count"] < 2:
                continue
            moment = {**moment, "count": moment["count"] - 1}
        after.setdefault(at, []).append(
            {"kind": "quiet", "seq": moment["seq"], "from": moment["from"], "at": moment["t"],
             "until": moment["t1"], **_decision(moment), "count": moment["count"]})

    rows: list[dict] = []
    for i, line in enumerate(lines):
        if line.get("self"):
            said = spoken.get(line["seq"])
            rows.append({"kind": "self", "seq": line["seq"], "at": line["t"], "text": line["text"],
                         **({**_decision(said), "searched": bool(said.get("searched"))} if said else {})})
        else:
            rows.append({"kind": "said", "seq": line["seq"], "at": line["t"],
                         "person": "" if mine(line["user_id"]) else line["user_id"],
                         "name": line["name"], "text": line["text"]})
        rows += after.pop(i, ())
    if waiting:
        rows += [{"kind": "said", "seq": None, "at": 0.0, "person": "" if mine(reader) else reader, "name": "",
                  "text": text, "waiting": True} for text in waiting]
        rows += after.pop(len(lines), ())
    return rows


def _page_rows(messages: list[dict], whys: dict[int, str]) -> list[dict]:
    rows = []
    for m in messages:
        role = m.get("role")
        row = {"kind": {"user": "said", "assistant": "self"}.get(role, role), "seq": m["seq"], "at": m.get("at") or 0.0}
        if role == "quiet":
            row.update({"until": row["at"], "from": m["seq"], "mode": access.ADMIN_MODE, "reason": m["reason"],
                        "why": whys.get(m["seq"], ""), "count": 1})
        elif role != "break":
            row["text"] = str(m.get("text") or "")
            row.update({key: m[key] for key in ("picture", "failed", "command") if m.get(key)})
            if m.get("of"):
                row.pop("failed", None)  # told once, below the last of the messages sent together
            if role == "user":
                row.update(person="", name="")
            elif m.get("mode"):
                row.update(mode=m["mode"], reason=m["mode"], why=whys.get(m["seq"], ""), searched=False)
        rows.append(row)
    return rows


def window(rows: list[dict], before: int | None, after: int | None, limit: int) -> tuple[list[dict], bool]:
    """The newest `limit` lines, those before a number, or everything from one
    on, with the silences among them; and whether older lines stand before."""
    lines = [i for i, row in enumerate(rows) if row["kind"] in ("said", "self") and row["seq"] is not None]
    end = len(rows)
    if after is not None:
        start = next((i for i, row in enumerate(rows) if row["seq"] is None or row["seq"] >= after), len(rows))
    else:
        if before is not None:
            end = next((i for i in lines if rows[i]["seq"] >= before), len(rows))
            lines = [i for i in lines if i < end]
        start = lines[-limit] if len(lines) > limit else 0
    return rows[start:end], bool(lines) and lines[0] < start


# ---------------------------------------------------------------- the home

@dataclass
class _Home:
    """What one answer needs of the home's settings and files."""
    env: dict
    runtime: Path
    base: Path
    days: int
    admins: frozenset[str]
    people: dict[str, dict]
    places: dict[str, dict]
    approved: dict[str, dict]
    identity: access.Identity
    waiting: dict[str, list[str]]
    links: dict[str, dict]
    connectors: dict[str, str]
    connected: frozenset[str]
    managed: bool

    def mine(self, uid: str) -> bool:
        return uid in self.admins or people.is_page_id(uid)

    def log(self, conv: str) -> Path:
        return self.base / "log" / chatlog.file_name(conv)

    def gone(self, conv: str, app: str) -> bool:
        """Nothing comes from there any more. Of an app that an AstrBot of one's own
        or another connector brings, nobody can tell. "api" is the interface that
        programs had up to 1.6.0."""
        return app not in self.connected and (
            app == "api" or self.managed or self.connectors.get(conv, "").startswith("direct-"))


class Chats:
    def __init__(self, workspace):
        self.workspace = workspace
        self.lock = threading.Lock()
        self.small, self.tails, self.cuts, self.whole = _Reader(), _Reader(), _Reader(), _Reader(2 * OPEN_KEPT)
        self.marks_path = workspace.home / "runtime" / "desktop" / "seen.json"
        #: The marks a full disk did not take.
        self.unsaved: dict = {}

    def _home(self) -> _Home:
        env = _env(self.workspace)
        runtime = _runtime(self.workspace, env)
        base = (runtime / (env.get("MEMORY_FILE") or AgentSettings.memory_file)).parent
        approved = self.small(approvals.path_in(runtime), _approved, {})
        identity = access.identity_from_env(env)
        return _Home(
            env=env, runtime=runtime, base=base, days=pagechat.log_days(env),
            admins=identity.admins | access.page_owner(runtime) | {str(row["id"]) for row in approved.values()
                                                                   if row.get("admin")},
            people=self.small(base / "people.json", _tables, {}), places=self.small(base / "chats.json", _tables, {}),
            approved=approved, identity=identity,
            waiting=self.small(base / "recent.json", _recent, {}), links=direct_base.read_status(self.workspace.home),
            connectors=self.small(base / "connector_handles.json", _connectors, {}),
            connected=frozenset(self.workspace.platforms()),
            managed=AstrBotInstallation(self.workspace.home).root.is_dir())

    def _ids(self, home: _Home) -> list[str]:
        """Every chat but the page's own that has a log, somebody who wrote, something
        remembered, or an approval younger than its forgetting, and every muted group."""
        base = home.base
        # A muted group stays listed, or nobody could let it be answered again.
        held = {*home.people, *home.places, *home.identity.paused_groups,
                *(conv for conv, row in home.approved.items() if not row.get("empty"))}
        for name in (Path(home.env.get("MEMORY_FILE") or AgentSettings.memory_file).name,
                     "core_memory.json", "episodes.json"):
            held |= self.small(base / name, _filled, frozenset())
        try:
            logs = {p.with_suffix(".jsonl").name for p in (base / "log").iterdir()
                    if p.suffix in (".jsonl", ".moments") and not p.name.startswith(".")}
        except OSError:
            logs = set()
        # An address alone lists nothing: it outlives a chat that was forgotten.
        known = held | set(home.waiting) | home.connectors.keys() | home.identity.groups
        names = {chatlog.file_name(conv): conv for conv in known}
        held |= {names[name] for name in logs & names.keys()}
        for name in logs - names.keys():
            conv = channels.dm_routing_key(self.small(base / "log" / name, _speaker, ""))
            if chatlog.file_name(conv) == name:
                held.add(conv)
        return [conv for conv in held if conv and channels.platform_of(conv) != access.PAGE_PLATFORM]

    # ---- seen marks -----------------------------------------------------------

    def _marks(self) -> dict:
        marks = self.unsaved or self.small(self.marks_path, _table, {})
        if _num(marks.get("since")) > time.time() or not marks:
            # What was there before anybody looked is not news. A time to come is of a clock put right since.
            marks = {"since": time.time(), "chats": marks.get("chats") or {}}
            self._write_marks(marks)
        return marks

    def _write_marks(self, marks: dict) -> None:
        try:
            atomic_write_text(self.marks_path, json.dumps(marks), fsync=False)
            self.unsaved = {}
            # Two writes within one tick of the clock look the same from outside.
            self.small.held.pop(self.marks_path, None)
        except OSError:
            self.unsaved = marks

    def seen(self, payload: dict) -> dict:
        chat, seq = payload.get("id"), payload.get("seq")
        with self.lock:
            home = self._home()
            ids = {PAGE, *self._ids(home)}
            if chat not in ids or not isinstance(seq, int) or isinstance(seq, bool):
                raise ValueError("invalid_chat")
            last = self.workspace._seq if chat == PAGE else self._last_seq(home, chat)
            marks = self._marks()
            old = marks["chats"].get(chat, 0)
            new = {**marks["chats"], chat: max(min(seq, last), old if old <= last else 0)}
            kept = {conv: mark for conv, mark in new.items() if conv in ids}
            if kept != marks["chats"]:
                self._write_marks({**marks, "chats": kept})
        return {"ok": True}

    def unmark(self, ids) -> None:
        with self.lock:
            marks = self._marks()
            kept = {conv: mark for conv, mark in marks["chats"].items() if conv not in set(ids)}
            if kept != marks["chats"]:
                self._write_marks({**marks, "chats": kept})

    def _last_seq(self, home: _Home, conv: str) -> int:
        tail = self.tails(home.log(conv), _tail, None)
        return tail.end if tail else 0

    # ---- the list -------------------------------------------------------------

    def _new(self, tail: _Tail, mark: int, since: float) -> int:
        if not 0 < mark <= tail.end:  # none, or from before the numbers began again
            return min(NEW_MAX, sum(1 for _seq, at, _own in tail.lines if at > since))
        if not tail.whole and tail.lines[0][0] > mark + 1:
            return min(NEW_MAX, tail.last["seq"] - mark)
        return min(NEW_MAX, sum(1 for seq, _at, _own in tail.lines if seq > mark))

    def _row(self, home: _Home, conv: str, marks: dict, answering: bool) -> dict:
        uid, app = channels.dm_user(conv), channels.platform_of(conv)
        members, place = home.people.get(conv) or {}, home.places.get(conv) or {}
        parent = str(place.get("parent") or "")
        named = str((home.approved.get(conv) or {}).get("name") or "")
        tail = self.tails(home.log(conv), _tail, None) if home.days else None
        if uid:
            # The log knows who wrote before there was a people book.
            named = named or (tail.name if tail else "")
            name = str((members.get(uid) or {}).get("name") or "") or next(
                (str(chat[uid].get("name")) for chat in home.people.values()
                 if isinstance(chat.get(uid), dict) and chat[uid].get("name")), named)
        else:
            name = str(place.get("name") or "") or named
        row = {"id": conv, "app": app, "kind": "dm" if uid else "group", "name": name,
               "person": None if not uid else "" if home.mine(uid) else uid,
               "at": 0.0, "last": None, "quiet": None, "new": 0, "answering": answering,
               "members": 0 if uid else len(members), "parent": parent or None,
               "muted": bool(home.identity.paused_groups & {conv, parent}), "gone": home.gone(conv, app),
               "link": (str((home.links.get(app) or {}).get("link") or "") if home.mine(uid) else "")
               if uid else str(place.get("link") or "")}
        row["link"] = row["link"] or None
        last = tail.last if tail else None
        waiting = home.waiting.get(conv) if home.days else None
        moment = self.tails(chatlog.moments_path(home.log(conv)), _last_moment, None) if last or waiting else None
        passed = moment and not moment["spoke"] and not answering
        if waiting:
            row["last"] = {"self": False, "name": "", "text": _clip(waiting[-1], PREVIEW_CHARS)}
            passed = passed and moment["seq"] > (last["seq"] if last else 0)
            row["at"] = max(_end(last) if last else 0.0, _num(place.get("at")), moment["t1"] if passed else 0.0)
        elif last:
            row["last"] = {"self": bool(last.get("self")), "name": "" if last.get("self") else last["name"],
                           "text": _clip(last["text"], PREVIEW_CHARS)}
            row["at"] = _end(last)
            # A line that grew since, or came after, is still being read.
            passed = (passed and not last.get("self") and moment["t1"] >= _end(last)
                      and (moment["seq"] >= last["seq"]))
        if row["last"] and passed:
            row["quiet"] = {"reason": moment["reason"], "count": moment["count"]}
        if last:
            row["new"] = self._new(tail, _num(marks["chats"].get(conv), int), _num(marks["since"]))
        row["at"] = row["at"] or _num(place.get("at")) or max(
            (_num(met.get("last")) for met in members.values() if isinstance(met, dict)),
            default=0.0) or _num((home.approved.get(conv) or {}).get("at"))
        return row

    def _page_row(self, marks: dict) -> dict:
        page = self.workspace
        rows = [m for m in page._history if m.get("role") in ("user", "assistant", "quiet")]
        said = next((m for m in reversed(rows) if m["role"] != "quiet"), None)
        mark, since = _num(marks["chats"].get(PAGE), int), _num(marks["since"])
        own = [m for m in rows if m["role"] == "assistant"
               and (m["seq"] > mark if 0 < mark <= page._seq else (m.get("at") or 0.0) > since)]
        return {"id": PAGE, "app": access.PAGE_PLATFORM, "kind": "dm", "name": "", "person": "",
                "at": (rows[-1].get("at") or 0.0) if rows else 0.0,
                "last": {"self": said["role"] == "assistant", "name": "",
                         "text": _clip(said.get("text"), PREVIEW_CHARS)} if said else None,
                "quiet": {"reason": rows[-1]["reason"], "count": 1} if rows and rows[-1]["role"] == "quiet" else None,
                "new": min(NEW_MAX, len(own)), "answering": page._chat_lock.locked(), "members": 0,
                "parent": None, "muted": False, "gone": False, "link": None}

    def listing(self, answering) -> dict:
        """Who waits to be let in, and every chat, the page's own first."""
        with self.lock:
            home, marks = self._home(), self._marks()
            rows = [self._row(home, conv, marks, conv in answering) for conv in self._ids(home)]
            rows.sort(key=lambda row: (-row["at"], row["id"]))
            return self._scrubbed(home, {"kept": home.days > 0, "days": home.days, **self._requests(home),
                                         "chats": [self._page_row(marks), *rows][:LISTED]})

    def person_name(self, uid: str) -> str:
        with self.lock:
            return self._row(self._home(), channels.dm_routing_key(uid), self._marks(), False)["name"]

    def row(self, chat) -> dict:
        """One platform chat of the list, for what changes it."""
        with self.lock:
            home = self._home()
            if chat not in self._ids(home):
                raise ValueError("invalid_chat")
            return self._scrubbed(home, self._row(home, chat, self._marks(), False))

    def _requests(self, home: _Home) -> dict:
        waiting = sorted(approvals.Store(approvals.path_in(home.runtime)).snapshot()["waiting"],
                         key=lambda w: -_num(w.get("at")))
        kinds = [(str(w.get("platform") or ""), w["kind"]) for w in waiting]
        return {"requests": [
            {"id": channels.dm_routing_key(w["id"]) if w["kind"] == "dm" else str(w["id"]),
             "app": str(w.get("platform") or ""), "kind": w["kind"],
             "name": approvals.clean_text(w.get("name"), approvals.NAME_CHARS),
             "words": approvals.clean_text(w.get("words"), approvals.WORDS_CHARS),
             "at": _num(w.get("at")), "until": _num(w.get("expires")),
             "unverified": approvals.unverified(str(w["id"])),
             "hasAdmin": bool(access.entries_on(channels.platform_of(str(w["id"])), home.admins))}
            for w in waiting],
            "full": sorted(f"{app}:{kind}" for app, kind in set(kinds)
                           if kinds.count((app, kind)) >= approvals.MAX_WAITING[kind])}

    # ---- one chat -------------------------------------------------------------

    def messages(self, chat: str, before: int | None = None, after: int | None = None, limit: int = LINES) -> dict:
        with self.lock:
            home = self._home()
            if chat == PAGE:
                rows, cut = _page_rows(self.workspace._history, self.workspace.whys()), self.workspace._cut
            elif chat in self._ids(home):
                path = home.log(chat)
                beside = chatlog.moments_path(path)
                # The marks first: what a cut takes between the two reads shows as a new mark next time.
                cut = "-".join(self.cuts(file, chatlog.cut_of, "0") for file in (path, beside))
                rows = []
                if home.days:
                    rows = timeline([line for line in self.whole(path, chatlog.read_rows, []) if not line.get("gone")],
                                    self.whole(beside, chatlog.read_moments, []),
                                    home.waiting.get(chat) or [], reader=channels.dm_user(chat), mine=home.mine)
            else:
                raise ValueError("invalid_chat")
            shown, more = window(rows, before, after, max(1, min(limit, LINES_MAX)))
            last = max((row["seq"] for row in rows if row["seq"] is not None and (chat == PAGE or row["kind"] != "quiet")),
                       default=0)
            return self._scrubbed(home, {"id": chat, "last": last, "more": more, "cut": cut, "kept": home.days > 0,
                                         "days": home.days, "rows": shown})

    def known(self, chat) -> bool:
        with self.lock:
            return chat == PAGE or chat in self._ids(self._home())

    @staticmethod
    def _scrubbed(home: _Home, answer: dict) -> dict:
        from ..dashboard import _scrub
        return _scrub(answer, _secrets(home.env))


def of(workspace) -> Chats:
    """The home's one reader of its chats."""
    return workspace.__dict__.setdefault("_chats", Chats(workspace))


def unmark(workspace, ids) -> None:
    """Forgotten chats lose their seen marks."""
    of(workspace).unmark(ids)


def forget_marks(workspace) -> None:
    """Starting over: nothing was seen yet."""
    chats = of(workspace)
    with chats.lock:
        chats.unsaved = {}
        remove(chats.marks_path)


async def forget(workspace, chat) -> dict:
    """Forget one chat: its lines, its decisions and what is remembered of it.
    A stopped character stays stopped."""
    if not await asyncio.to_thread(of(workspace).known, chat):
        raise ValueError("invalid_chat")
    if chat == PAGE:
        answer = await workspace.forget_chat()
    else:
        raw = await workspace._memory_call("POST", "/api/dashboard/memory/forget_chat",
                                           lambda files: workspace._forget_in(files, chat), json={"conv": chat})
        answer = {"ok": True, "forgotten": int(raw.get("forgotten") or 0)}
    await asyncio.to_thread(unmark, workspace, [chat])
    return answer


def mount(app, workspace, body) -> None:
    chats = of(workspace)

    def number(value) -> int | None:
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @app.get("/api/chats")
    async def chat_list(stamp: str = ""):
        workspace.tidy()
        now = await workspace.now()
        return stamped(await asyncio.to_thread(chats.listing, frozenset(now.get("answering") or ())), stamp)

    @app.get("/api/chats/messages")
    async def chat_messages(id: str = "", before: int | None = None, after: int | None = None, limit: int = LINES):
        if id == PAGE:
            workspace.tidy()
        return await asyncio.to_thread(chats.messages, id, before, after, limit)

    @app.post("/api/chats/seen")
    async def chat_seen(request: Request):
        return await asyncio.to_thread(chats.seen, await body(request))

    @app.post("/api/chats/forget")
    async def chat_forget(request: Request):
        return await forget(workspace, (await body(request)).get("id"))

    # ---- this page's own chat -------------------------------------------------

    @app.post("/api/chat")
    async def chat(request: Request):
        payload = await body(request)
        try:
            await workspace.chat(str(payload.get("text") or ""), number(payload.get("retry")),
                                 map(str, payload.get("pictures") or ()))
        except ValueError:
            raise
        except Exception as error:
            return JSONResponse({"error": pagechat.chat_failure(error)}, status_code=502)
        workspace.tidy()
        return await asyncio.to_thread(chats.messages, PAGE, None, number(payload.get("after")))

    @app.post("/api/chat/reset")
    async def chat_reset(request: Request):
        await body(request)
        async with workspace._chat_lock:
            workspace.reset_chat()
        return await asyncio.to_thread(chats.messages, PAGE)

    @app.post("/api/chat/picture")
    async def choose_picture(request: Request):
        data = await received(request, pagechat.MAX_PICTURE, "avatar_too_large")
        return {"name": await asyncio.to_thread(workspace.choose_picture, data)}

    @app.get("/api/chat/picture/{name}")
    async def chat_picture(name: str):
        path = workspace.picture(name)
        if path is None:
            raise HTTPException(404)
        # Not cached: a picture removed since must show as removed.
        return FileResponse(path, media_type=pagechat.PICTURE_TYPES[path.suffix[1:]])
