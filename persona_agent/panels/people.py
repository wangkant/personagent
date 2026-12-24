"""What belongs to one chat besides its lines: the story, the events, who is
there; pausing one group; and forgetting one person everywhere."""
from __future__ import annotations

import asyncio

from fastapi import Request

from .. import access, approvals, channels, setup_wizard as sw
from . import chats, settings
from .learned import _env

ERRORS: frozenset[str] = frozenset({"invalid_person"})


async def about(workspace, chat: str) -> dict:
    from ..dashboard import about_payload

    if not 0 < len(chat) <= 512:
        raise ValueError("invalid_chat")
    raw = await workspace._memory_call("GET", "/api/dashboard/memory/about", lambda files: about_payload(files, chat),
                                       params={"id": chat})
    store = approvals.Store(approvals.store_path(workspace.home))
    # Approved, and nobody has written there yet.
    if not raw.pop("known") and (channels.dm_user(chat) or chat) not in store.view()[raw["kind"]]:
        raise ValueError("invalid_chat")
    return raw


async def forget(workspace, payload: dict) -> dict:
    uid = payload.get("id")
    if not isinstance(uid, str) or not 0 < len(uid) <= 512:
        raise ValueError("invalid_person")

    def work(files) -> dict:
        count = files._forget_person(uid)
        if count is None:
            raise ValueError("invalid_person")
        return {"forgotten": count}

    raw = await workspace._memory_call("POST", "/api/dashboard/memory/forget_person", work, json={"id": uid})
    await asyncio.to_thread(chats.unmark, workspace, [channels.dm_routing_key(uid)])
    return {"ok": True, "forgotten": raw["forgotten"]}


def _natives(workspace) -> list[str]:
    return sw.split_ids(_env(workspace).get("CONNECTOR_QQ_PLATFORMS", ""))


def _proved(workspace) -> frozenset[str]:
    return approvals.Store(approvals.store_path(workspace.home)).view()["admins"]


def accounts(workspace) -> list[dict]:
    """Your accounts in the apps: those the settings name, and those proved by a code."""
    proved, listed = _proved(workspace), chats.of(workspace)
    named = access.canonical_ids(_env(workspace).get("ADMIN_IDS", ""), native_platforms=_natives(workspace))
    return [{"id": uid, "name": listed.person_name(uid), "proved": uid in proved}
            for uid in dict.fromkeys([*named, *sorted(proved)])]


def unlink(workspace, payload: dict) -> dict:
    """An account that is not yours after all, taken out wherever it says so."""
    uid, natives = payload.get("id"), _natives(workspace)
    if uid not in [one["id"] for one in accounts(workspace)]:
        raise ValueError("invalid_person")
    named = sw.split_ids(_env(workspace).get("ADMIN_IDS", ""))
    others = [entry for entry in named if uid not in access.parse_ids([entry], native_platforms=natives)]
    if others != named:
        settings.Settings(workspace).save({"you": {"ids": others}})
    if uid in _proved(workspace):
        approvals.Store(approvals.store_path(workspace.home)).undo(uid)
    return {"accounts": accounts(workspace)}


def paused_groups(workspace) -> list[str]:
    return sw.split_ids(_env(workspace).get("ACCESS_PAUSED_GROUPS", ""))


def mute(workspace, payload: dict) -> dict:
    """Let the character leave a group alone, or come back to it: it reads this setting as it changes."""
    from ..dashboard import PAGE_ID

    chat, muted = str(payload.get("id") or ""), payload.get("muted")
    # One id of a comma list in .env.
    if (channels.is_dm(chat) or chat == PAGE_ID or not approvals.storable(chat) or "," in chat or "${" in chat
            or not isinstance(muted, bool)):
        raise ValueError("invalid_chat")
    # Read before the change: a group nothing is kept of is listed only while it is muted.
    row = chats.of(workspace).row(chat)
    native = _natives(workspace)
    # A thread is muted with its group, and so comes back with it.
    ends = {chat} if muted else {chat, row["parent"]}
    with workspace._lock:
        others = [entry for entry in paused_groups(workspace)
                  if not ends & access.parse_ids([entry], native_platforms=native)]
        sw.write_env(workspace.env, {"ACCESS_PAUSED_GROUPS": ",".join([*others, chat] if muted else others)})
    return {**row, "muted": muted}


def mount(app, workspace, body) -> None:
    @app.get("/api/chats/about")
    async def chat_about(id: str = ""):
        return await about(workspace, id)

    @app.post("/api/people/forget")
    async def person_forget(request: Request):
        return await forget(workspace, await body(request))

    @app.post("/api/people/unlink")
    async def person_unlink(request: Request):
        left = await asyncio.to_thread(unlink, workspace, await body(request))
        return {"state": await app.state.state_of(request), **left}

    @app.post("/api/chats/mute")
    async def chat_mute(request: Request):
        return await asyncio.to_thread(mute, workspace, await body(request))
