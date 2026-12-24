"""The astrbot panel: an AstrBot the user already runs."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import threading

from fastapi import Request

from .. import connections as conn
from .. import setup_wizard as sw
from ..astrbot_install import AstrBotInstallation
from ..storage import atomic_write_text

# Error codes this panel raises as ValueError, which the page may show.
ERRORS: frozenset[str] = frozenset({
    "astrbot_write_failed", "astrbot_not_found", "astrbot_managed", "astrbot_bad_url",
    "astrbot_not_connected", "astrbot_bad_ids", "astrbot_service_failed",
})

MAX_IDS = 500

# One change to an AstrBot's files at a time.
_busy = threading.Lock()


def _same(a, b) -> bool:
    return os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _managed(workspace) -> Path:
    return AstrBotInstallation(workspace.home).root / "data"


def _memory(workspace) -> Path:
    return workspace.home / "runtime" / "desktop" / "agents.json"


def _remembered(workspace) -> Path | None:
    saved = str(_read_json(_memory(workspace)).get("astrbot") or "")
    return Path(saved) if saved else None


def _remember(workspace, data: Path | None) -> None:
    path = _memory(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, json.dumps({"astrbot": str(data) if data else ""}, ensure_ascii=False))


def _found(workspace) -> Path | None:
    """The first AstrBot on the usual paths that is not the one this app manages."""
    for root in sw.astrbot_roots():
        try:
            found = sw.resolve_astrbot_data(root)
        except OSError:
            continue
        if found and not _same(found, _managed(workspace)):
            return found
    return None


def _ours(data: Path, token: str) -> bool:
    return (bool(token) and (data / "plugins" / sw.PLUGIN_NAME).is_dir()
            and str(sw.read_astrbot_config(data).get("connector_token") or "") == token)


def _loopback(url: str) -> bool:
    return bool(re.match(r"^http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?/?$", url.strip()))


def _overview(workspace) -> dict:
    token = workspace.config().get("CONNECTOR_TOKEN", "")
    saved = _remembered(workspace)
    try:
        saved = sw.resolve_astrbot_data(saved) if saved else None
    except OSError:
        saved = None
    data = saved if saved and _ours(saved, token) else (_found(workspace) or saved)
    connected = bool(data) and _ours(data, token)
    cfg = sw.read_astrbot_config(data) if connected else {}
    url = str(cfg.get("personagent_url") or "")
    return {"folder": str(data or ""), "connected": connected,
            "docker": bool(data) and sw.astrbot_in_docker(data),
            "url": "" if _loopback(url) else url,
            "groups": [str(g) for g in cfg.get("groups") or []],
            "dmUsers": [str(u) for u in cfg.get("dm_users") or []]}


def _folder(workspace, raw) -> Path:
    raw = str(raw or "").strip()
    if not raw or len(raw) > 1024 or "\x00" in raw:
        raise ValueError("astrbot_not_found")
    try:
        data = sw.resolve_astrbot_data(Path(raw))
    except (OSError, ValueError):
        data = None
    if data is None:
        raise ValueError("astrbot_not_found")
    if _same(data, _managed(workspace)):
        raise ValueError("astrbot_managed")
    return data.resolve()


def _drop_qq(workspace, routed: bool) -> bool:
    """CONNECTOR_QQ_PLATFORMS once the external plugin is gone; True when it changed."""
    current = sw.split_ids(workspace.config().get("CONNECTOR_QQ_PLATFORMS", ""))
    kept = [p for p in current if p != "aiocqhttp" or routed]
    if kept == current:
        return False
    sw.write_env(workspace.env, {"CONNECTOR_QQ_PLATFORMS": ",".join(kept)})
    return True


def _connect(workspace, payload: dict) -> None:
    data = _folder(workspace, payload.get("dataDir"))
    url = str(payload.get("url") or "").strip()
    workspace._idle()
    if not workspace.config().get("LLM_API_KEY"):
        raise ValueError("key_required")
    token = workspace.config().get("CONNECTOR_TOKEN", "")
    if url and (len(url) > 512 or "${" in url or not sw.personagent_url_accepted(url, token or "token")):
        raise ValueError("astrbot_bad_url")
    was_paused = workspace.paused()
    workspace._resume()
    try:
        if not token:
            sw.write_env(workspace.env, {"CONNECTOR_TOKEN": secrets.token_urlsafe(32)})
            workspace._restart_agent()
        # The service picks its port as it starts, and the plugin posts to that port.
        workspace.services.start_agent()
    except Exception:
        raise ValueError("astrbot_service_failed") from None
    port = workspace.config().get("SERVER_PORT") or "8080"
    old = str(sw.read_astrbot_config(data).get("personagent_url") or "")
    if not url and _loopback(old) and not old.rstrip("/").endswith(f":{port}"):
        url = f"http://127.0.0.1:{port}"
    before = workspace.config().get("CONNECTOR_QQ_PLATFORMS", "")
    values: dict = {}
    try:
        sw.connect_astrbot(workspace.env, values, data_dir=data, qq=None, groups=None,
                           dm_users=None, url_override=url)
        sw.write_env(workspace.env, values)
    except OSError:
        raise ValueError("astrbot_write_failed") from None
    _remember(workspace, data)
    if values.get("CONNECTOR_QQ_PLATFORMS", before) != before:
        workspace._restart_agent()
    if was_paused:
        workspace.start_job("start")  # the other apps come back with it


def _remove(workspace, payload: dict) -> None:
    data = _folder(workspace, payload.get("dataDir"))
    workspace._idle()
    plugin = data / "plugins" / sw.PLUGIN_NAME
    if not plugin.is_dir():
        raise ValueError("astrbot_not_connected")
    try:
        shutil.rmtree(plugin)
        sw.astrbot_config_path(data).unlink(missing_ok=True)
    except OSError:
        raise ValueError("astrbot_write_failed") from None
    _remember(workspace, None)
    if _drop_qq(workspace, "aiocqhttp" in conn.connected(_managed(workspace))):
        workspace._restart_agent()


def _ids(value) -> list[str]:
    if isinstance(value, str):
        items = sw.split_ids(value)
    elif isinstance(value, list):
        items = [str(v).strip() for v in value if str(v).strip()]
    else:
        raise ValueError("astrbot_bad_ids")
    if len(items) > MAX_IDS or any(len(i) > 128 or any(c.isspace() for c in i) or "${" in i
                                   for i in items):
        raise ValueError("astrbot_bad_ids")
    return list(dict.fromkeys(items))


def _allow(workspace, payload: dict) -> None:
    data = _folder(workspace, payload.get("dataDir"))
    # Another device changes the reply lists of the AstrBot connected here, and no other folder.
    if payload.get("_remote"):
        saved = _remembered(workspace)
        if saved is None or not _same(data, sw.resolve_astrbot_data(saved) or saved):
            raise ValueError("local_only")
    groups, dm_users = _ids(payload.get("groups", [])), _ids(payload.get("dmUsers", []))
    if not _ours(data, workspace.config().get("CONNECTOR_TOKEN", "")):
        raise ValueError("astrbot_not_connected")
    cfg = sw.read_astrbot_config(data)
    cfg.update(groups=groups, dm_users=dm_users)
    try:
        sw.write_astrbot_config(data, cfg)
    except OSError:
        raise ValueError("astrbot_write_failed") from None


def mount(app, workspace, body) -> None:
    def overview() -> dict:
        return {"name": workspace.config().get("PERSONA_NAME", ""), **_overview(workspace)}

    def one_at_a_time(work, payload: dict) -> dict:
        if not _busy.acquire(blocking=False):
            raise ValueError("busy")
        try:
            work(workspace, payload)
        finally:
            _busy.release()
        return overview()

    @app.get("/api/astrbot")
    async def astrbot_overview():
        return await asyncio.to_thread(overview)

    def route(path: str, work) -> None:
        async def handler(request: Request):
            payload = await body(request)
            payload["_remote"] = bool(getattr(request.state, "remote", False))
            return await asyncio.to_thread(one_at_a_time, work, payload)
        app.post(f"/api/astrbot/{path}")(handler)

    for path, work in (("connect", _connect), ("remove", _remove), ("allow", _allow)):
        route(path, work)
