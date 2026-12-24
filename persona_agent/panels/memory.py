"""The memory panel: what the character remembers of people and of itself. A
running character is asked; a stopped one's files are read and edited in its
place, with the functions it uses itself."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re

from fastapi import Request

from .. import access, channels, memory_admin
from ..episodes import WORDING_MAX
from ..pagechat import PAGE_SENDER
from ..settings import AgentSettings
from ..storage import LockUnavailable, RuntimeInstanceLock
from . import learned
from .learned import _env, _runtime, _secrets

ERRORS: frozenset[str] = learned.ERRORS | {"memory_invalid", "memory_elsewhere"}
TID = re.compile(r"r[0-9a-f]{10}")


def _files(workspace):
    env = _env(workspace)
    runtime = _runtime(workspace, env)
    settings = AgentSettings.from_env(env)
    return memory_admin.files_of(workspace.home, runtime / settings.memory_file,
                                 runtime / "core_memory.json", runtime, settings)


def read(workspace, work):
    """work(files) on a home whose character is stopped, or starting."""
    from ..dashboard import _scrub
    return _scrub(work(_files(workspace)), _secrets(_env(workspace)))


def write(workspace, work):
    """The same, holding the home, so that nothing starts on it meanwhile."""
    with workspace._lock:
        future = workspace._future
        if future is not None and not future.done():
            raise ValueError("busy")
        lock = RuntimeInstanceLock(workspace.home)
        try:
            lock.acquire()
        except LockUnavailable:
            raise ValueError("memory_elsewhere") from None
        try:
            return work(_files(workspace))
        finally:
            lock.release()


def _note(note: dict) -> dict:
    page = channels.platform_of(note["conv"]) == access.PAGE_PLATFORM
    said = note.get("said_by_name") or ""
    return {"id": note["id"], "conv": note["conv"], "text": note["text"], "by": note.get("by", ""),
            "born": note.get("born", 0), "used": note.get("used", 0),
            "checked": note.get("checked") or 0, "refs": len(note.get("refs") or []),
            # Said by the person at this page, whom the page names itself.
            "saidBy": "" if page and said == PAGE_SENDER else said,
            **({"saidBySelf": True} if page and said == PAGE_SENDER else {})}


def _person(row: dict) -> dict:
    return {**row, "notes": [_note(note) for note in row["notes"]]}


def stamped(answer: dict, seen: str) -> dict:
    """The answer with its hash, or only that it is the one the page has already `seen`."""
    stamp = hashlib.sha256(json.dumps(answer, ensure_ascii=False).encode()).hexdigest()[:16]
    return {"stamp": stamp, "same": True} if stamp == seen else {"stamp": stamp, **answer}


async def overview(workspace) -> dict:
    from ..dashboard import memory_overview
    from .people import accounts

    raw = await workspace._memory_call("GET", "/api/dashboard/memory/overview", memory_overview)
    return {"you": {**_person(raw["you"]), "accounts": await asyncio.to_thread(accounts, workspace)},
            "people": [_person(row) for row in raw["people"]],
            "said": raw["said"], "removed": raw["removed"], "limits": WORDING_MAX}


def _item(payload) -> tuple[str, str, str]:
    """(chat, kind, id) of the one item a request names."""
    conv, kind, item = (str(payload.get(key) or "") for key in ("conv", "kind", "id"))
    if not conv or len(conv) > 512 or kind not in memory_admin.KINDS or len(item) > 128:
        raise ValueError("memory_invalid")
    return conv, kind, item


async def correct(workspace, payload: dict) -> dict:
    """A person's own wording for one item; the trash id of the earlier one comes back for Undo."""
    conv, kind, item = _item(payload)
    text = str(payload.get("text") or "").strip()
    if not text or len(text) > 2000:
        raise ValueError("memory_invalid")

    def work(files) -> dict:
        tid = files._correct_item(conv, kind, item, text)
        if not tid:
            raise ValueError("activity_changed")
        return {"tid": tid}

    raw = await workspace._memory_call("POST", "/api/dashboard/memory/correct", work,
                                       json={"conv": conv, "kind": kind, "id": item, "text": text})
    if raw["tid"] == "invalid":
        raise ValueError("memory_invalid")
    return {"tid": "" if raw["tid"] == "-" else raw["tid"]}


async def forget(workspace, payload: dict) -> dict:
    """Forget one item; the trash id comes back for Undo."""
    conv, kind, item = _item(payload)

    def work(files) -> dict:
        tid = files._forget_item(conv, kind, item)
        if not tid:
            raise ValueError("activity_changed")
        return {"tid": "" if tid == "-" else tid}

    raw = await workspace._memory_call("POST", "/api/dashboard/memory/forget", work,
                                       json={"conv": conv, "kind": kind, "id": item})
    return {"tid": raw["tid"]}


async def restore(workspace, payload: dict) -> dict:
    """Bring back an item the character or a person removed."""
    tid = str(payload.get("tid") or "")
    if not TID.fullmatch(tid):
        raise ValueError("activity_restore_gone")

    def work(files) -> dict:
        result = files._restore(tid)
        if result != "ok":
            raise ValueError("activity_restore_exists" if result == "exists" else "activity_restore_gone")
        return {}

    try:
        await workspace._memory_call("POST", "/api/dashboard/memory/restore", work, json={"tid": tid})
    except ValueError as error:
        if str(error) == "activity_changed":
            raise ValueError("activity_restore_exists") from None
        raise
    return {"ok": True}


async def source(workspace, conv: str, kind: str, item: str) -> dict:
    """The logged lines one remembered fact or event rests on."""
    from ..dashboard import EVIDENCE_KINDS, evidence_lines

    if not conv or len(conv) > 512 or kind not in EVIDENCE_KINDS or not item or len(item) > 128:
        raise ValueError("invalid_chat")

    def work(files) -> dict:
        found = evidence_lines(files, conv, kind, item)
        if found is None:
            raise ValueError("activity_changed")
        return found

    raw = await workspace._memory_call("GET", "/api/dashboard/memory/evidence", work,
                                       params={"conv": conv, "kind": kind, "id": item})
    page = channels.platform_of(conv) == access.PAGE_PLATFORM
    return {"refs": raw["refs"], "on": raw["on"],
            "lines": [{"at": row["t"], "self": row["self"], "person": row["person"], "text": row["text"],
                       "name": "" if page and row["name"] == PAGE_SENDER else row["name"]} for row in raw["lines"]]}


def mount(app, workspace, body) -> None:
    learned.mount(app, workspace, body)

    @app.get("/api/memory")
    async def memory_view(stamp: str = ""):
        return stamped(await overview(workspace), stamp)

    @app.get("/api/memory/source")
    async def memory_source(conv: str = "", kind: str = "", id: str = ""):
        return await source(workspace, conv, kind, id)

    def route(path: str, work) -> None:
        async def handler(request: Request):
            return await work(workspace, await body(request))
        app.post(f"/api/memory/{path}")(handler)

    for path, work in {"correct": correct, "forget": forget, "restore": restore}.items():
        route(path, work)
