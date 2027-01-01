"""Local, capability-protected setup, chat and platform connections. No account
is needed to open it. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip,
VK and Stoat are connected directly; the other platforms go through a managed
AstrBot with no login of its own."""
from __future__ import annotations

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor, wait as wait_for
import contextlib
from contextlib import asynccontextmanager
import functools
import importlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time
import traceback
from typing import Callable
from urllib.parse import urlsplit
import webbrowser

import httpx
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from . import __version__, access, approvals, channels, charcard, home as homes, langs, pageaccess
from . import connections as conn
from . import direct  # noqa: F401  tests reach the platforms through welcome.direct
from .direct import base as direct_base
from . import direct_setup
from . import setup_wizard as sw
from . import updates
from . import window as appwindow
from .astrbot_install import STALL_S, AstrBotInstallation, DownloadStalled, install_astrbot, progress_marker
from .config_env import env_bool, vision_endpoint_from_env
from .pagechat import PageChat
from .panels import received
from .panels.settings import Settings
from .service import DOCS as DEPLOY_DOCS
from .services import Services, no_display_hint, stop_leftovers
from .storage import FileLock, LockUnavailable, atomic_write_text, file_stamp, past_others
from .textproc import sample_chats

STATIC = Path(__file__).with_name("static")
ASSETS = STATIC / "welcome"
# The page's languages besides English and Chinese, each a translation in
# ASSETS/i18n/<code>.json. The character still speaks en or zh prompts.
PAGE_LANGUAGES = ("zh-TW", "ja", "ko", "es", "fr", "de", "pt-BR", "ru")
# The modules of persona_agent/panels, each with `mount(app, workspace, body)`.
PANELS = ("health", "runtime", "desk", "settings", "memory", "astrbot", "cards", "lore",
          "detect", "signin", "models", "approvals", "chats", "people", "remote")
TOKEN_HEADER = "x-personagent-setup-token"
# Bytes; a chat message may be 8000 characters, three bytes each in Chinese.
MAX_BODY = 32_768
# How long a new adapter has to fail loudly before it counts as connected.
REJECT_WINDOW = 12
# How long a direct platform may take to accept a new session.
DIRECT_WINDOW = direct_setup.DIRECT_WINDOW
# Refusals a direct platform names, which the page explains one by one.
NAMED_REFUSALS = direct_setup.NAMED_REFUSALS
# What the page on this computer remembers for itself, kept with the home: its address, and
# with it the browser's own storage, changes at every start.
PAGE_CHOICES = frozenset({"page-language", "update-closed", "backup-target"})
LOOPBACK = ("localhost", "127.0.0.1", "::1")
FORWARDED = ("x-forwarded-host", "forwarded", "x-forwarded-for")
# What acts on the computer the page runs on itself: a folder opened there,
# its desktop icon, the app window, quitting it. Refused to another device.
LOCAL_ONLY = frozenset({
    # The whole model key.
    ("POST", "/api/key"),
    ("POST", "/api/show"), ("POST", "/api/exit"), ("POST", "/api/window"), ("POST", "/api/page"),
    ("POST", "/api/desk/shortcut"), ("GET", "/api/desk/shortcuts"),
    ("POST", "/api/health/open"), ("POST", "/api/runtime/background"), ("POST", "/api/runtime/hide"),
    ("POST", "/api/runtime/update"),
    # Who else may open the page.
    ("GET", "/api/remote"), ("POST", "/api/remote"), ("POST", "/api/remote/signout"),
    # A card is saved into a folder of this computer.
    ("POST", "/api/cards/export"),
    # An AstrBot folder the caller names, on this computer.
    ("POST", "/api/astrbot/connect"), ("POST", "/api/astrbot/remove")})
# The media type of what the page fetches; Windows may have its own idea of one.
ASSET_TYPES = {".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".webp": "image/webp",
               ".json": "application/json", ".woff2": "font/woff2"}
# Seconds between the checks that the character still runs.
KEEP_RUNNING_S = 5.0
KEEP_RUNNING_MAX_S = 300.0
START_WAIT_S = 10.0
# How long what the character says of itself counts as now.
NOW_S = 1.0


def reach(kind: str, values: dict, asking=None) -> str:
    """Who the character answers on one platform under the reply settings:
    "all", "groups_listed", "people_listed" or "listed"; "dm_all" and
    "dm_listed" on a platform without groups. Where new chats wait for the
    admin: "approval", "dm_approval", or "channels_approval" where the
    groups are the channels typed in at connecting."""
    from . import access

    asking = access.approval_platforms(values.get(access.APPROVAL_SETTING)) if asking is None else asking
    if approval_applies(kind) and kind in asking:
        if kind in access.CHANNELS_LISTED_AT_CONNECT:
            return "channels_approval"
        return "approval" if conn.platform(kind).groups else "dm_approval"
    identity = access.identity_from_env(values)
    groups = bool(access.entries_on(kind, identity.groups))
    people = bool(access.entries_on(kind, identity.dm_users))
    if not conn.platform(kind).groups:
        return "dm_listed" if people else "dm_all"
    return ("listed" if groups and people else "groups_listed" if groups
            else "people_listed" if people else "all")


def approval_applies(kind: str) -> bool:
    """Whether a platform has chats approval could hold: not Twitch, whose
    only chats are the channels typed in at connecting."""
    return kind not in access.NOTHING_TO_APPROVE


class Workspace(PageChat):
    def __init__(self, home: Path):
        self.home = home.resolve()
        self.services = Services(self.home)
        self.settings = Settings(self)
        self._config: tuple = (None, {})
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="personagent-setup")
        self._lock = threading.RLock()
        # How often a saved setting restarted the character: a reply lost to that is asked for again.
        self._restarts = 0
        self._future = None
        self._closed = False
        self._cancelled = False
        # Paused from the page: nothing starts by itself, also after the app was closed and opened.
        self.held = bool(app_settings(self.home / "runtime" / "desktop").get("held"))
        # What the running character last said of itself (now).
        self._now_lock, self._now_at, self._now = asyncio.Lock(), -NOW_S, {}
        # Set when a job took a platform away from AstrBot, which then needs a restart.
        self._astrbot_changed = False
        # A platform whose saved state belongs to a login that just ended.
        self._stale_state = ""
        # A platform the running job connects for the first time.
        self._new_platform = ""
        self._was_connected = False
        self._open_chat()
        self._choices_path = self._history_path.with_name("page.json")
        # Every job has a number of its own, also after the app was closed and opened.
        self.job = {"id": int(time.time()), "state": "idle", "stage": "", "error": "", "ended": None}

    @property
    def env(self) -> Path:
        return self.home / ".env"

    def config(self) -> dict:
        # Parsed again only when the file changed: several polls a second ask.
        # A file written just now may change again within one tick of its time.
        stamp = file_stamp(self.env)
        if self._config[0] != stamp:
            values = past_others(lambda: dotenv_values(self.env))
            settled = time.time_ns() - stamp[1] > 1_000_000_000
            self._config = stamp if settled else None, {k: str(v or "") for k, v in values.items()}
        return dict(self._config[1])

    def paused(self) -> bool:
        """Paused from the page, or by AGENT_ENABLED=false in a home from before: nothing starts until Start."""
        return self.held or not env_bool("AGENT_ENABLED", True, env={**os.environ, **self.config()})

    def status(self) -> str:
        """"setup", "starting", "running", "paused" or "stopped" (it should run, and does not)."""
        if not self.config().get("LLM_API_KEY"):
            return "setup"
        if self.paused():
            return "paused"
        if self.services.running("agent"):
            return "starting" if "agent" in self.services.starting else "running"
        return "stopped" if self.job["state"] == "error" else "starting"

    def summary(self) -> dict:
        """The state the page polls; `state_of` adds what depends on who asks."""
        with self._lock:
            values = self.config()
            updates.refresh_soon(self.home)
            look = self.character(values)
            return {"version": __version__, "update": updates.notice(self.home), "status": self.status(),
                    "name": values.get("PERSONA_NAME", ""), "lang": langs.normalize(values.get("AGENT_LANG")),
                    # What the page calls the person at it, where a name is set.
                    "adminName": values.get("ADMIN_NAME", "").strip()[:64],
                    "model": values.get("LLM_MODEL", ""),
                    "character": look["key"], "characterUpdate": look["update"], "avatar": look["avatar"],
                    # Changes with the file, so the page fetches a replaced picture again.
                    "ownAvatar": self._own_avatar_version(sw.own_avatar(self.home)),
                    # Whether a picture in the page's chat would be seen: without a model for it, it is not.
                    "pictures": bool(values.get("VISION_MODEL") and all(vision_endpoint_from_env(values))),
                    "apps": self._apps(values), "job": dict(self.job), "page": self._choices()}

    def platforms(self) -> list[str]:
        """The connected platforms, in the catalog's order."""
        connected = {*direct_base.load_credentials(self.home),
                     *conn.connected(AstrBotInstallation(self.home).root / "data")}
        return [p.kind for p in conn.PLATFORMS if p.kind in connected]

    def _apps(self, values: dict) -> list[dict]:
        """Each connected platform: how it stands, whom it answers, who waits there."""
        kinds = self.platforms()
        if not kinds:
            return []
        stored, states = direct_base.load_credentials(self.home), direct_base.read_status(self.home)
        direct_on, astrbot_on = self.services.running("direct"), self.services.running("astrbot")
        asking = approvals.current_policy(self.home)
        try:
            waiting, admins = approvals.waiting_counts(self.home), approvals.admins(self.home, values)
        except OSError:
            waiting, admins = {}, None
        apps = []
        for kind in kinds:
            told, detail, where = states.get(kind, {}), "", ""
            if kind in stored:
                # A refusal outlives the runner, which exits once nothing is left to run.
                state = told.get("state")
                status = ("failed" if state in ("refused", "error") else "paused" if not direct_on
                          else "running" if state == "connected"
                          else "retrying" if state == "retrying" else "connecting")
                # Only the named codes: any other detail may quote the platform's own text.
                if status != "paused" and told.get("detail") in NAMED_REFUSALS:
                    detail, where = told["detail"], str(told.get("where") or "")
            else:
                status = "running" if astrbot_on else "paused"
            approval = kind in asking if approval_applies(kind) else None
            bot = {"name": str(told["name"]), "link": str(told.get("link") or "")} if told.get("name") else None
            apps.append({"id": kind, "status": status, "detail": detail, "where": where,
                         "reach": reach(kind, values, asking),
                         "approval": approval, "waiting": waiting.get(kind, 0), "bot": bot,
                         # You have still to write to it first.
                         "hello": bool(approval and status == "running" and admins is not None
                                       and not access.entries_on(kind, admins))})
        return apps

    def character(self, values: dict) -> dict:
        """The ready character persona.txt holds, or "custom", its figure, and whether its text has a newer version."""
        origin, earlier = self.origin()
        # An earlier release's template is on no menu: it maps to the plain one,
        # which a character without a persona.txt speaks from as well.
        key = (sw.default_character(origin) if origin else earlier
               or ("custom" if (self.home / "persona.txt").is_file()
                   else sw.TEMPLATE if values.get("LLM_API_KEY") else "warm-listener"))
        avatar = values.get("PERSONA_AVATAR", "").strip()
        if not (sw.own_avatar(self.home) if avatar == sw.OWN_AVATAR else sw.has_figure(avatar)):
            avatar = sw.avatar_for(key)
        return {"key": key, "avatar": avatar, "update": bool(earlier)}

    def origin(self) -> tuple:
        """(the shipped character persona.txt is, or None; the ready one whose earlier text it is, or "")."""
        card = self.home / "persona.txt"
        if not card.is_file():
            return None, ""
        text = card.read_text(encoding="utf-8", errors="replace")
        origin = sw.shipped_persona(text)
        return origin, "" if origin else sw.earlier_character(text, self.config().get("PERSONA_NAME", ""))

    def _choices(self) -> dict:
        return {name: value for name, value in sw._read_json(self._choices_path).items() if name in PAGE_CHOICES}

    def keep_choices(self, payload: dict) -> dict:
        """Keep what the page remembers for itself; an empty value drops one."""
        if any(name not in PAGE_CHOICES or not isinstance(value, str) or len(value) > 64
               for name, value in payload.items()):
            raise ValueError("generic")
        with self._lock:
            kept = {name: value for name, value in {**self._choices(), **payload}.items() if value}
            atomic_write_text(self._choices_path, json.dumps(kept))
            return {"page": kept}

    def _idle(self) -> None:
        """Refuse a change while a job runs; the character's own start, over in seconds, is waited for."""
        future = self._future
        if future is None or future.done():
            return
        if self.job.get("action") == "start":
            wait_for([future], timeout=START_WAIT_S)
        if not future.done():
            raise ValueError("busy")

    @staticmethod
    def _own_avatar_version(path: Path | None) -> str:
        try:
            return str(path.stat().st_mtime_ns) if path else ""
        except OSError:
            return ""

    def _restart_agent(self) -> None:
        """A running agent reads its settings and persona only as it starts."""
        self._restarts += 1
        was_running = self.services.running("agent")
        self.services.stop("agent")
        if self.paused():
            self.services.close()  # the setting just saved may be the one that pauses
        elif was_running:
            self.services.start_agent()
            if self.services.running("astrbot"):
                self._connect_plugin()

    def persona(self, character: str = "", name: str = "", lang: str = "") -> dict:
        """The persona the agent runs on: persona.txt, else the bundled
        template filled in the way the agent fills it. With `character`,
        what saving that ready character would write."""
        with self._lock:
            if character:
                if character not in sw.PERSONA_KEYS:
                    raise ValueError("invalid_character")
                values, lang = self.config(), langs.normalize(lang) or "en"
                return {"text": sw.persona_text(
                    character, name=name.strip()[:64] or sw.DEFAULT_NAMES[lang], lang=lang,
                    admin_name=values.get("ADMIN_NAME", ""),
                    admin_relationship=values.get("ADMIN_RELATIONSHIP", "")).strip()}
            path = self.home / "persona.txt"
            if path.is_file():
                return {"text": path.read_text(encoding="utf-8").strip()}
            values = self.config()
            lang = langs.normalize(values.get("AGENT_LANG")) or "en"
            text = sw.persona_text(sw.TEMPLATE, name=values.get("PERSONA_NAME") or sw.DEFAULT_NAMES[lang],
                                   lang=lang, admin_name=values.get("ADMIN_NAME", ""),
                                   admin_relationship=values.get("ADMIN_RELATIONSHIP", ""))
            return {"text": text.strip()}

    def save_own_avatar(self, data: bytes) -> None:
        """Keep `data` as the character's picture on this page and show it."""
        if len(data) > sw.MAX_OWN_AVATAR:
            raise ValueError("avatar_too_large")
        if not sw.own_avatar_kind(data):
            raise ValueError("avatar_type")
        with self._lock:
            sw.write_own_avatar(self.home, data)
            sw.copy_env_template(self.home)
            sw.write_env(self.env, {"PERSONA_AVATAR": sw.OWN_AVATAR})

    def remove_own_avatar(self) -> None:
        """Delete the picture; the character goes back to its own figure, if it has one."""
        with self._lock:
            for kind in sw.OWN_AVATAR_TYPES:
                path = self.home / f"avatar.{kind}"
                if path.is_file() and not path.is_symlink():
                    path.unlink(missing_ok=True)
            if self.config().get("PERSONA_AVATAR", "").strip() == sw.OWN_AVATAR:
                origin, earlier = self.origin()
                sw.write_env(self.env, {"PERSONA_AVATAR": sw.avatar_for(origin[0] if origin else earlier)})

    def start(self) -> None:
        """Start character and apps; this ends a pause."""
        with self._lock:
            self._may_begin()
            self._resume()
            self.start_job("start")

    def stop(self) -> None:
        """Pause: character and apps stop, and stay stopped until Start."""
        with self._lock:
            self._idle()
            self._hold(True)
        self.services.close()

    def _hold(self, on: bool) -> None:
        self.held = on
        # A full disk keeps nobody from stopping it.
        with contextlib.suppress(OSError):
            save_app_settings(self.home / "runtime" / "desktop", held=on)

    def _resume(self) -> None:
        if not self.paused():
            return
        # The old switch "Reply to messages" paused it too.
        if not env_bool("AGENT_ENABLED", True, env={**os.environ, **self.config()}):
            sw.write_env(self.env, {"AGENT_ENABLED": "true"})
        self._hold(False)

    def _may_begin(self) -> None:
        if self._future is not None and not self._future.done():
            raise ValueError("busy")
        if not self.config().get("LLM_API_KEY"):
            raise ValueError("key_required")

    def start_job(self, action: str, kind: str = "", values: dict | None = None) -> None:
        """Run `action` in the background: "start", or "scan", "connect" or
        "disconnect" for one platform. Field errors are raised here, before
        anything is downloaded."""
        with self._lock:
            self._may_begin()
            if action == "start":
                if self.paused():
                    raise ValueError("paused")
                args = ()
            elif action in ("scan", "connect", "disconnect"):
                spec = conn.platform(kind)
                # A scan platform may also take pasted values, if it has fields.
                if action == "scan" and spec.group != conn.SCAN or action == "connect" and not spec.fields:
                    raise ValueError("invalid_platform")
                args = (spec, conn.clean_values(spec, values or {})) if action == "connect" else (spec,)
            else:
                raise ValueError("invalid_action")
            own = bool(args) and conn.is_direct(kind)
            # A platform connected for the first time starts out asking for approval of new chats.
            self._new_platform = kind if action in ("scan", "connect") else ""
            # Already connected (from before approval existed, or set up again): the owner's choice stands.
            self._was_connected = bool(self._new_platform) and self._connected(kind)
            stage = ("start" if action in ("start", "disconnect") else
                     "prepare" if own and action == "scan" else "check" if own else "install")
            self.job = {"id": self.job["id"] + 1, "state": "working", "stage": stage, "error": "", "action": action,
                        "platform": kind, "ended": None}
            self._cancelled = False
            self._astrbot_changed = False
            self._stale_state = ""
            self._future = self.worker.submit(self._job, action, *args)

    def _job(self, action: str, *args) -> None:
        own = bool(args) and conn.is_direct(args[0].kind)
        try:
            if own:
                {"scan": self._scan_direct, "connect": self._connect_direct,
                 "disconnect": self._disconnect_direct}[action](*args)
            elif action == "connect":
                self._connect(*args)
            elif action == "disconnect":
                self._disconnect(*args)
            # Written before anything starts, so no message gets past it; the running service reads it at once.
            if self._new_platform:
                approvals.adopt(self.home, self._new_platform, connected=self._was_connected)
            if action != "disconnect":
                self._resume()  # connecting an app is asking the character to be there
            elif self.paused():
                self._clear_stale_state()
                self.job = {**self.job, "state": "ready", "stage": "ready", "ended": time.time()}
                return
            self._stage("start")
            self.services.start_agent()
            if self._closed:
                return
            data = AstrBotInstallation(self.home).root / "data"
            if conn.connected(data):
                self._connect_plugin()
                if self._closed:
                    return
                if own and self._astrbot_changed:
                    self.services.restart_astrbot()
                elif action == "start" or own:
                    self.services.start_astrbot()
                else:
                    # AstrBot reads its platform list only when it starts.
                    offset = self.services.restart_astrbot()
                    if action != "disconnect":
                        self._stage("check")
                        if self.services.logged("astrbot", offset, conn.failure_pattern(args[0].kind),
                                                REJECT_WINDOW):
                            # Its log line can quote the credential; report only that it failed.
                            self._disconnect(args[0])
                            self._put_back_astrbot()
                            raise RuntimeError("platform_rejected")
            else:
                self.services.stop("astrbot")
            if own:
                self.services.restart_direct(between=self._clear_stale_state)
                if action != "disconnect":
                    self._await_direct(args[0])
            else:
                self.services.start_direct()
            self.job = {**self.job, "state": "ready", "stage": "ready", "error": "", "ended": time.time()}
        except Exception as exc:
            if not self._closed:
                # Detailed dependency logs stay on disk; do not return secrets.
                reason = str(exc)
                # Services name what did not start: "agent could not start; ...".
                service = reason.split(" ", 1)[0] if reason.split(" ", 1)[0] in ("agent", "astrbot", "direct") else ""
                error = ("download_failed" if isinstance(exc, subprocess.CalledProcessError)
                         else "download_stalled" if isinstance(exc, DownloadStalled)
                         else reason if reason in NAMED_REFUSALS
                         or reason in ("scan_failed", "platform_rejected", "network_failed")
                         else "agent_failed" if service == "agent"
                         else "service_failed" if self.job.get("stage") == "start"
                         else "setup_failed")
                self.job = ({"id": self.job["id"], "state": "idle", "stage": "", "error": ""} if self._cancelled else
                            {**self.job, "state": "error", "stage": "", "error": error, "service": service,
                             "field": direct_setup.refused_field(args[0], error) if own else ""}
                            ) | {"ended": time.time()}
                if self.job.get("platform") and not (service or self.paused() or self.services.running("agent")):
                    self._start_after_failure()
        finally:
            if self._closed:
                self.services.close()

    def _start_after_failure(self) -> None:
        """The character, still off when connecting an app failed: a start of
        its own (keep_running) would take the reason off the page."""
        self.services.start_agent()
        if conn.connected(AstrBotInstallation(self.home).root / "data"):
            self._connect_plugin()
            self.services.start_astrbot()
        self.services.start_direct()

    def _connected(self, kind: str) -> bool:
        return (kind in direct_base.load_credentials(self.home)
                or kind in conn.connected(AstrBotInstallation(self.home).root / "data"))

    def _stage(self, stage: str) -> None:
        self.job = {**self.job, "stage": stage}

    def _connect_plugin(self) -> None:
        direct_setup.connect_plugin(self.home)

    def _install(self) -> Path:
        installation = AstrBotInstallation(self.home)
        run = functools.partial(self.services.run, "install",
                                should_stop=lambda: self._cancelled or self._closed,
                                progress=functools.partial(progress_marker, installation),
                                stall_s=STALL_S)

        def step(name: str) -> None:
            # Which download is running, for the page to say.
            self.job = {**self.job, "installStep": name}
        try:
            data = install_astrbot(self.home, run=run, step=step,
                                   mirror=self.config().get("PERSONAGENT_MIRROR", ""))
        except subprocess.CalledProcessError as exc:
            # The page says only that the download failed; why is for this window.
            print(langs.term("AstrBot could not be installed; see runtime/desktop/install.log"), file=sys.stderr)
            print(exc.output or "", file=sys.stderr, flush=True)
            raise
        self._still_wanted()
        return data

    def _still_wanted(self) -> None:
        """Before an app is saved: one cancelled later would stay, without the question for approval."""
        if self._closed or self._cancelled:
            raise RuntimeError("cancelled")

    def _add(self, data: Path, spec: conn.Platform, values: dict) -> None:
        template = conn.astrbot_template(AstrBotInstallation(self.home), spec.kind)
        self._still_wanted()
        conn.save_entry(data, conn.entry(template, spec, values))
        self._connect_plugin()
        sw.write_astrbot_config(data, conn.scope(sw.read_astrbot_config(data), spec.kind, allow=True))

    def _connect(self, spec: conn.Platform, values: dict) -> None:
        self._before_astrbot = direct_setup.astrbot_entry(self.home, spec)
        self._add(self._install(), spec, values)

    def _disconnect(self, spec: conn.Platform) -> None:
        direct_setup.astrbot_disconnect(self.home, spec)

    def _put_back_astrbot(self) -> None:
        """After a refusal: the connection through AstrBot that worked before."""
        if self._before_astrbot:
            direct_setup.astrbot_put_back(self.home, self._before_astrbot)
            self.services.restart_astrbot()

    # ---- platforms personagent connects itself

    def _store_direct(self, spec: conn.Platform, values: dict) -> None:
        self._still_wanted()
        self._stale_state = spec.kind
        self._before = direct_base.load_credentials(self.home).get(spec.kind)
        self._before_astrbot = direct_setup.astrbot_entry(self.home, spec)
        if direct_setup.store(self.home, spec, values):
            self._astrbot_changed = True

    def _connect_direct(self, spec: conn.Platform, values: dict) -> None:
        if spec.sign_in:
            # The fields name the app; the sign-in adds the tokens, then the whole is checked.
            values = self._sign_in(spec, values)
            self._stage("check")
        values = direct_setup.check(self.home, spec, values) or values
        self._store_direct(spec, values)

    def _scan_direct(self, spec: conn.Platform) -> None:
        self._store_direct(spec, self._sign_in(spec, {}))

    def _sign_in(self, spec: conn.Platform, values: dict) -> dict:
        """Run a platform's QR or link login, showing what it asks to show;
        the values to store."""
        def show(content: str, lasts: float) -> None:
            import base64
            import io
            import qrcode

            image = io.BytesIO()
            qrcode.make(content).save(image, format="PNG")
            self.job = {**self.job, "stage": "scan", "qrUrl": content, "expires": int(time.time() + lasts),
                        "qrImage": "data:image/png;base64," + base64.b64encode(image.getvalue()).decode()}

        async def ask(again: bool) -> str:
            self._digits = ""
            self.job = {**self.job, "stage": "digits", "again": again}
            while not self._digits:
                await asyncio.sleep(0.2)
            self.job = {**self.job, "stage": "confirm"}
            return self._digits

        return direct_setup.sign_in(spec, values, show, lambda: self._cancelled or self._closed, ask)

    def give_digits(self, digits: str) -> None:
        """The digits a sign-in asked for (stage "digits"), typed on the page."""
        if self.job.get("stage") != "digits":
            raise ValueError("invalid_action")
        digits = "".join(digits.split())
        if not digits.isascii() or not digits.isdigit() or len(digits) > 12:
            raise ValueError("invalid_digits")
        self._digits = digits

    def _disconnect_direct(self, spec: conn.Platform) -> None:
        self._stale_state = spec.kind
        if direct_setup.remove(self.home, spec):
            self._astrbot_changed = True

    def _clear_stale_state(self) -> None:
        """Run between stopping and starting the direct process: the old
        process would otherwise write the ended login's state back."""
        if self._stale_state:
            self._before_state = direct_setup.clear_state(self.home, self._stale_state)

    def _await_direct(self, spec: conn.Platform) -> None:
        """Wait for the new session to be accepted; a refusal is rolled back."""
        deadline = time.monotonic() + DIRECT_WINDOW
        self._stage("check")
        while time.monotonic() < deadline and not self._closed:
            result = direct_setup.verdict(direct_base.read_status(self.home).get(spec.kind, {}),
                                          self.services.running("direct"))
            if result == "connected":
                return
            if result:
                between = self._clear_stale_state
                if self._before:
                    # With its own state: Twitch takes only the newest refresh token.
                    between = functools.partial(direct_setup.clear_state, self.home, spec.kind, self._before_state)
                    direct_base.save_credentials(self.home, spec.kind, self._before)
                else:
                    self._disconnect_direct(spec)
                self.services.restart_direct(between=between)
                self._put_back_astrbot()
                raise RuntimeError(result)
            time.sleep(0.5)
        # Still connecting: kept, and the page shows it as connecting.

    def cancel(self) -> None:
        self._cancelled = True

    def _activity_token(self) -> str:
        try:
            return (self._runtime() / "dashboard.token").read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            return ""

    async def _activity_call(self, method: str, path: str, **kwargs) -> dict | None:
        """The service's answer; None while it is not running, {"off": True}
        when DASHBOARD_ENABLED is off."""
        if not self.services.running("agent"):
            return None
        if "agent" in self.services.starting:
            raise ValueError("activity_unavailable")
        headers = {"X-Personagent-Dashboard-Token": self._activity_token()}
        if method == "POST":
            headers["X-Personagent-Dashboard"] = "1"
        try:
            # Plain HTTP on this computer: loading certificates would cost each poll a tenth of a second.
            # An action is waited for: a forget rewrites the record of every chat.
            wait = 120 if method == "POST" else 10
            async with httpx.AsyncClient(trust_env=False, timeout=wait, verify=False) as client:
                response = await client.request(method, self.services.agent_url + path,
                                                headers=headers, **kwargs)
            value = response.json()
        except (httpx.HTTPError, ValueError):
            raise ValueError("activity_unavailable") from None
        if response.status_code == 404 and value.get("detail") == "Not Found":
            return {"off": True}
        if response.status_code == 409:
            raise ValueError("activity_changed")
        if response.status_code == 404 and value.get("code") == "restore_gone":
            raise ValueError("activity_restore_gone")
        if response.status_code == 400 and value.get("code") == "invalid_person":
            raise ValueError("invalid_person")
        if response.status_code != 200:
            raise ValueError("activity_unavailable")
        return value

    async def _memory_call(self, method: str, path: str, work, **kwargs) -> dict:
        """What the running character answers; else work(files) on the home's own files."""
        from .panels import memory
        try:
            raw = await self._activity_call(method, path, **kwargs)
        except ValueError as error:
            # Still starting: its files can be read, not written.
            if method != "GET" or str(error) != "activity_unavailable":
                raise
            raw = None
        if raw is not None and raw.get("off"):
            if method != "GET":
                raise ValueError("activity_unavailable")
            raw = None
        if raw is None:
            raw = await asyncio.to_thread(memory.read if method == "GET" else memory.write, self, work)
        if method == "POST" and not path.endswith("/restore"):
            self.drop_commands()
        return raw

    async def now(self) -> dict:
        """What only the running character knows: whether its model is out of reach, and the chats it is
        answering. Asked at most once a second, whoever looks; nothing while it cannot say."""
        async with self._now_lock:
            if time.monotonic() - self._now_at >= NOW_S:
                try:
                    raw = await self._activity_call("GET", "/api/dashboard/now") or {}
                except ValueError:
                    raw = {}
                self._now_at, self._now = time.monotonic(), raw
        # The page's own chat is asked at its lock: it knows of a message before the character does.
        answering = [chat for chat in self._now.get("answering", ())
                     if channels.platform_of(chat) != access.PAGE_PLATFORM]
        return {"model_unreachable": bool(self._now.get("model_unreachable")),
                "answering": answering + ["page"] * self._chat_lock.locked()}

    def close(self) -> None:
        with self._lock:
            self._closed = True
        self.services.shutdown()
        self.worker.shutdown(wait=False, cancel_futures=True)


def _local_caller(request: Request, host: str | None) -> bool:
    """A caller on this computer, addressing it by a loopback name, through no proxy."""
    client = request.client.host if request.client else ""
    return (pageaccess.is_loopback(client) and host in LOOPBACK
            and not any(request.headers.get(key) for key in FORWARDED))


async def _fail_wait() -> None:
    # Slowed, so guessing costs time even before the address is shut out.
    await asyncio.sleep(pageaccess.FAIL_DELAY_S)


def _secure_request(request: Request) -> bool:
    # Behind a proxy that ends TLS only the browser's side says https.
    return (request.url.scheme == "https"
            or request.headers.get("x-forwarded-proto", "").strip().lower() == "https"
            or request.headers.get("origin", "").startswith("https://"))


async def keep_running(workspace: Workspace) -> None:
    """While the page runs, so do the character and its apps: started once a
    model is set, started again after they stopped, waiting longer after each
    start that failed. A pause holds until Start."""
    failures, retry_at, started, wait = 0, 0.0, False, 0.0
    while not workspace._closed:
        await asyncio.sleep(wait)
        wait = KEEP_RUNNING_S
        try:
            ready = await asyncio.to_thread(
                lambda: bool(workspace.config().get("LLM_API_KEY")) and not workspace.paused())
            future = workspace._future
            if (future is not None and not future.done()) or not ready:
                continue
            if workspace.services.running("agent") and not workspace.services.crashed("direct"):
                failures, started = 0, False
                continue
            if started:
                # What this loop started is not running: the next try waits longer.
                failures += 1
                retry_at = time.monotonic() + min(KEEP_RUNNING_S * 2 ** failures, KEEP_RUNNING_MAX_S)
                started = False
            if time.monotonic() < retry_at:
                continue
            await asyncio.to_thread(workspace.start_job, "start")
            started = True
        except ValueError:
            continue
        except Exception:
            traceback.print_exc()
            wait = KEEP_RUNNING_MAX_S


def served_files() -> dict[str, tuple[Path, str]]:
    """Every file under /assets/ and how long a browser may keep it; no other path is served."""
    found = {}
    for folder, under, endings, kept in (
            (ASSETS, "", (".js", ".css", ".svg", ".webp"), "no-store"),
            (ASSETS / "i18n", "i18n/", (".json",), "no-store"),
            (STATIC / "fonts", "fonts/", (".woff2",), "max-age=86400"),
            (sw.FIGURES, "figures/", (".webp",), "max-age=86400")):
        for path in folder.rglob("*"):
            if path.suffix in endings and path.is_file():
                found[under + path.relative_to(folder).as_posix()] = (path, kept)
    return found


def create_app(home: Path, token: str, *, workspace: Workspace | None = None,
               gate: pageaccess.Gate | None = None, headless: bool = False) -> FastAPI:
    """The page. With `gate` it also admits callers from other devices that
    signed in with the page password; `headless` is the page `up` serves."""
    workspace = workspace or Workspace(home)

    @asynccontextmanager
    async def lifespan(app):
        later = [asyncio.create_task(workspace.outbox_loop()), asyncio.create_task(keep_running(workspace))]
        try:
            yield
        finally:
            for task in later:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
            if app.state.door:
                await app.state.door.close()
            if headless:
                with contextlib.suppress(OSError):
                    await asyncio.to_thread(workspace.services.finish_replies, app.state.at_once)
            await asyncio.to_thread(workspace.close)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.workspace = workspace
    app.state.gate = gate
    app.state.headless = headless
    # What lets other devices in while the page runs; set by who serves it.
    app.state.door = None
    # Whether a stop may no longer wait for the replies under way; set by who serves it.
    app.state.at_once = lambda: False

    def refuse(code: str = "forbidden", status: int = 403) -> JSONResponse:
        return JSONResponse({"error": code}, status_code=status)

    def judge(request: Request) -> JSONResponse | None:
        """None when the request may go on; sets whether it came from another device."""
        request.state.remote = request.state.signed_in = False
        # As it is routed: some versions of starlette read the end of a strange Host into request.url.
        path = request.scope["path"]
        try:
            host = urlsplit("//" + request.headers.get("host", "")).hostname
        except ValueError:
            return refuse()
        here = _local_caller(request, host)
        # By the address it was reached at: behind a proxy on this computer the client is the visitor.
        if gate and not (gate.settings().remote or pageaccess.is_loopback(request.scope["server"][0])):
            # Shut from the page since it was started for other devices.
            return refuse()
        if gate is None or gate.closed or here:
            if host not in LOOPBACK:
                return refuse()
            if path.startswith("/auth/"):
                return refuse("not_found", 404)
            if path.startswith("/api/"):
                if not secrets.compare_digest(request.headers.get(TOKEN_HEADER, "").encode(), token.encode()):
                    return refuse()
                origin = request.headers.get("origin")
                if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
                    return refuse()
                if any(request.headers.get(key) for key in FORWARDED):
                    return refuse()
            return None
        # Another device: only at an address the owner configured, and only signed in.
        request.state.remote = True
        if not pageaccess.host_allowed(request.headers.get("host", ""), gate.settings().allowed):
            return refuse()
        if path.startswith(("/api/", "/auth/")):
            fetched = request.headers.get("sec-fetch-site", "")
            if fetched and fetched not in ("same-origin", "none"):
                return refuse()
            if not pageaccess.same_origin(request.headers.get("origin", ""), request.headers.get("host", "")):
                # The sign-in page names the likely cause (a proxy's Host); both headers are the caller's own.
                return refuse("signin_origin" if path.startswith("/auth/") else "forbidden")
        request.state.signed_in = gate.session(request.cookies.get(pageaccess.COOKIE))
        if path.startswith("/api/"):
            if not request.state.signed_in or request.headers.get(pageaccess.SESSION_HEADER) != "1":
                return refuse("signin_required", 401)
            if (request.method, path) in LOCAL_ONLY:
                return refuse("local_only")
        return None

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        response = judge(request) or await call_next(request)
        # Fonts and figures set their own: they never change while the page runs.
        response.headers.setdefault("Cache-Control", "no-store")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
            "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        return response

    async def body(request: Request, limit: int = MAX_BODY) -> dict:
        try:
            raw = await received(request, limit, "too_large")
        except ValueError as error:
            raise HTTPException(413, str(error)) from None
        try:
            value = json.loads(raw or b"{}")
        except ValueError:
            raise HTTPException(400, "invalid_json") from None
        if not isinstance(value, dict):
            raise HTTPException(400, "invalid_json")
        return value

    @app.exception_handler(ValueError)
    async def bad_value(request, exc):
        allowed = {"busy", "paused", "key_required", "invalid_message", "invalid_platform", "invalid_digits",
                   "field_required", "invalid_field", "invalid_character", "invalid_chat", "activity_unavailable", "activity_changed",
                   "activity_restore_gone", "activity_restore_exists",
                   "avatar_type", "avatar_too_large", "local_only"}
        error = str(exc)
        known = error in allowed or any(
            error in importlib.import_module(f"{__package__}.panels.{name}").ERRORS for name in PANELS)
        field = getattr(exc, "key", "") if known else ""
        return JSONResponse({"error": error if known else "generic", **({"field": field} if field else {})},
                            status_code=400)

    @app.exception_handler(Exception)
    async def broken(request, exc):
        # Logged by the server too. A full disk is the usual one the owner can do something about.
        full = isinstance(exc, OSError) and not isinstance(exc, ConnectionError)
        return JSONResponse({"error": "save_failed" if full else "generic"}, status_code=500)

    @app.get("/")
    async def index(request: Request):
        # Another device sees the sign-in page until it has signed in.
        if request.state.remote and not request.state.signed_in:
            return FileResponse(ASSETS / "signin.html")
        return FileResponse(ASSETS / "index.html")

    @app.get("/health")
    async def health():
        # For a container's health check: that the page answers, nothing more.
        return {"ok": True}

    @app.post("/auth/signin")
    async def sign_in(request: Request):
        address = request.client.host if request.client else ""
        payload = await body(request, 4096)
        # Full: refused at once, and not held against this caller.
        if not gate.checks.take():
            return JSONResponse({"error": "signin_busy", "seconds": 1}, status_code=429)
        try:
            state, wait = gate.limiter.begin(address)
            if state != "ok":
                return JSONResponse({"error": "signin_locked" if state == "locked" else "signin_busy",
                                     "seconds": wait}, status_code=429)
            attempt = payload.get("password")
            stored = gate.settings().password
            ok = False
            try:
                if isinstance(attempt, str) and stored:
                    ok = await asyncio.get_running_loop().run_in_executor(
                        gate.checks.pool(), pageaccess.verify, stored, attempt)
            finally:
                left = gate.limiter.finish(address, ok)
        finally:
            gate.checks.give_back()
        if not ok:
            await _fail_wait()
            if not left:
                return JSONResponse({"error": "signin_locked", "seconds": pageaccess.LOCK_S}, status_code=429)
            return JSONResponse({"error": "signin_wrong", "left": left}, status_code=401)
        response = JSONResponse({"ok": True})
        response.set_cookie(pageaccess.COOKIE, gate.sessions.create(
            pageaccess.fingerprint(stored), pageaccess.device_name(request.headers.get("user-agent", ""), address)),
                            max_age=pageaccess.SESSION_S, path="/", httponly=True, samesite="strict",
                            secure=_secure_request(request))
        return response

    @app.post("/auth/signout")
    async def sign_out(request: Request):
        await body(request, 1024)
        if not request.state.signed_in or request.headers.get(pageaccess.SESSION_HEADER) != "1":
            return JSONResponse({"error": "signin_required"}, status_code=401)
        gate.sessions.end(request.cookies.get(pageaccess.COOKIE, ""))
        response = JSONResponse({"ok": True})
        response.delete_cookie(pageaccess.COOKIE, path="/", httponly=True, samesite="strict",
                               secure=_secure_request(request))
        return response

    served, figures = served_files(), {c.key: sw.figure(c.key) for c in sw.CHARACTERS}

    @app.get("/assets/{path:path}")
    async def asset(path: str):
        if path not in served:
            raise HTTPException(404)
        file, kept = served[path]
        return FileResponse(file, media_type=ASSET_TYPES[file.suffix], headers={"Cache-Control": kept})

    async def state_of(request: Request) -> dict:
        """The whole state, for the poll and for every answer that changed it."""
        summary, now = await asyncio.to_thread(workspace.summary), await workspace.now()
        return {**summary, "modelUnreachable": summary["status"] == "running" and now["model_unreachable"],
                # What the page hides or words differently: another device, no window, a container.
                "remote": bool(request.state.remote), "headless": headless,
                "remoteAccess": bool(app.state.door and not request.state.remote), "container": pageaccess.in_container(),
                "attention": await asyncio.to_thread(app.state.attention)}

    app.state.state_of = state_of

    @app.get("/api/state")
    async def state(request: Request):
        return await state_of(request)

    @app.post("/api/page")
    async def keep_choices(request: Request):
        return await asyncio.to_thread(workspace.keep_choices, await body(request))

    @app.get("/api/catalog")
    async def catalog():
        return {"providers": [{"id": p.key, "name": list(p.name), "note": list(p.note), "baseUrl": p.base_url,
                               "model": p.model, "keyUrl": p.key_url} for p in sw.PROVIDERS],
                "characters": [{"id": c.key, "name": list(c.title),
                                "figure": figures[c.key],
                                # By the character's language.
                                "defaultNames": {lang: c.name_in(lang) for lang in sw.LANGS} if c.stem else None,
                                # Two or more short exchanges in its own voice, by language.
                                "samples": {lang: sample_chats(sw.persona_source(c.key, lang).read_text(
                                    encoding="utf-8")) for lang in sw.LANGS}}
                               for c in sw.CHARACTERS],
                "ownAvatarLimit": sw.MAX_OWN_AVATAR, "personaLimit": charcard.PERSONA_LIMIT,
                "platforms": conn.catalog()}

    @app.get("/api/persona")
    async def persona(character: str = "", name: str = "", lang: str = ""):
        return await asyncio.to_thread(workspace.persona, character, name, lang)

    @app.get("/api/avatar")
    async def own_avatar():
        path = sw.own_avatar(workspace.home)
        if path is None:
            raise HTTPException(404)
        return FileResponse(path, media_type=sw.OWN_AVATAR_TYPES[path.suffix[1:]])

    @app.post("/api/avatar")
    async def save_own_avatar(request: Request):
        data = await received(request, sw.MAX_OWN_AVATAR, "avatar_too_large")
        await asyncio.to_thread(workspace.save_own_avatar, data)
        return await state_of(request)

    @app.post("/api/avatar/remove")
    async def remove_own_avatar(request: Request):
        await body(request)
        await asyncio.to_thread(workspace.remove_own_avatar)
        return await state_of(request)

    @app.post("/api/key")
    async def reveal(request: Request):
        await body(request)
        return {"apiKey": workspace.config().get("LLM_API_KEY", "")}

    @app.get("/api/platforms/values")
    async def platform_values(platform: str = ""):
        return await asyncio.to_thread(direct_setup.saved_values, workspace.home, conn.platform(platform))

    @app.post("/api/platforms/connect")
    async def connect_platform(request: Request):
        payload = await body(request)
        spec = conn.platform(str(payload.get("platform") or ""))
        # A scan platform takes pasted values only when the page says so.
        if spec.group == conn.SCAN and payload.get("mode") != "paste":
            workspace.start_job("scan", spec.kind)
        else:
            workspace.start_job("connect", spec.kind, await asyncio.to_thread(
                direct_setup.with_saved_secrets, workspace.home, spec, payload.get("values") or {}))
        return await state_of(request)

    @app.post("/api/platforms/disconnect")
    async def disconnect_platform(request: Request):
        payload = await body(request)
        workspace.start_job("disconnect", str(payload.get("platform") or ""))
        return await state_of(request)

    @app.post("/api/platforms/digits")
    async def sign_in_digits(request: Request):
        payload = await body(request)
        workspace.give_digits(str(payload.get("digits") or ""))
        return await state_of(request)

    @app.post("/api/platforms/cancel")
    async def cancel_platform(request: Request):
        await body(request)
        workspace.cancel()
        return await state_of(request)

    @app.post("/api/start")
    async def start(request: Request):
        await body(request)
        await asyncio.to_thread(workspace.start)
        return await state_of(request)

    @app.post("/api/stop")
    async def stop(request: Request):
        await body(request)
        await asyncio.to_thread(workspace.stop)
        return await state_of(request)

    @app.post("/api/show")
    async def show(request: Request):
        await body(request)
        callback = getattr(app.state, "show", None)
        return {"ok": True, "window": bool(callback and await asyncio.to_thread(callback))}

    @app.post("/api/exit")
    async def exit_app(request: Request):
        await body(request)
        await asyncio.to_thread(workspace.close)
        callback = getattr(app.state, "shutdown", None)
        if callback:
            callback()
        return {"ok": True}

    for name in PANELS:
        importlib.import_module(f"{__package__}.panels.{name}").mount(app, workspace, body)
    return app


def _raise_window(url: str) -> bool:
    """Ask the personagent already running to bring its window to the front."""
    address = urlsplit(url)
    if os.name == "nt":
        import ctypes
        # Windows lets a window take the foreground only when the process the
        # person just started says it may.
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    try:
        answer = httpx.post(f"{address.scheme}://{address.netloc}/api/show", json={}, timeout=5,
                            trust_env=False,
                            headers={TOKEN_HEADER: address.fragment.partition("token=")[2]})
        return bool(answer.json().get("window"))
    except (httpx.HTTPError, ValueError, AttributeError):
        return False


def app_settings(desktop: Path) -> dict:
    """What the person chose about the app itself, not about the character."""
    return sw._read_json(desktop / "app.json")


_app_settings_lock = threading.Lock()


def save_app_settings(desktop: Path, **changes) -> dict:
    with _app_settings_lock:
        values = {**app_settings(desktop), **changes}
        atomic_write_text(desktop / "app.json", json.dumps(values))
    return values


def _serve_in_window(app: FastAPI, server, sockets: list, url: str, desktop: Path,
                     hidden: bool = False) -> None:
    """The page in its own window on this thread, the server behind it on another."""
    services = app.state.workspace.services

    def confirm() -> str:
        if not (services.running("direct") or services.running("astrbot")):
            return ""
        return langs.term("Closing personagent takes the character out of your chats "
                          "until you open it again. Close it?")

    def words() -> dict:
        return {"open": langs.term("Open personagent"), "quit": langs.term("Quit"),
                "still": langs.term("personagent is still running here, and the character keeps answering.")}

    window = appwindow.AppWindow(
        url, storage=desktop / "webview", confirm=confirm, words=words,
        background=lambda: bool(app_settings(desktop).get("background")),
        # Hidden only makes sense where closing can hide too.
        start_hidden=hidden and bool(app_settings(desktop).get("background")))
    app.state.window = window

    def stop() -> None:
        app.state.workspace.held = True
        services.stop("agent")  # or a reply still under way holds the server open
        server.should_exit = True
        window.close()

    def serve() -> None:
        try:
            server.run(sockets=sockets)
        finally:
            window.close()

    app.state.shutdown = stop
    app.state.show = window.show
    serving = threading.Thread(target=serve, name="personagent-page")
    serving.start()
    try:
        # No error and no window: it was closed before it finished opening.
        if not window.run() and window.error:
            app.state.show = None
            print(langs.term("No window opened, so the page is in your browser.")
                  + f" ({window.error})", flush=True)
            webbrowser.open(url)
            while serving.is_alive():
                serving.join(0.5)
    except KeyboardInterrupt:
        # Ctrl+C closed the window; the signal itself may land only here.
        pass
    finally:
        stop()
        serving.join()


def main(argv: list[str] | None = None, prog: str = "personagent start") -> int:
    parser = argparse.ArgumentParser(prog=prog, description=langs.term("Open the page in a window of its own"))
    parser.add_argument("--browser", action="store_true", help=langs.term("open the page in your browser instead of a window"))
    parser.add_argument("--no-browser", action="store_true", help=langs.term("print the link of the page and open nothing"))
    parser.add_argument("--background", action="store_true", help=langs.term("start behind the notification-area icon, when closing the window is set to keep it running"))
    parser.add_argument("--terminal", action="store_true", help=langs.term("use the terminal menu instead"))
    parser.add_argument("--port", type=int, default=0, help=langs.term("port of the page (default: choose automatically)"))
    args = parser.parse_args(argv)
    if args.terminal:
        return sw.start_main([])
    home = homes.find_home()
    desktop = home / "runtime" / "desktop"
    # Started by pythonw, as the shortcut does: no terminal, so sentences go to
    # a log and a refusal to a dialog.
    quiet = sys.stdout is None or sys.stderr is None
    log = None
    if quiet:
        desktop.mkdir(parents=True, exist_ok=True)
        # Appended: a second start must not empty the log of the one running.
        log = sys.stdout = sys.stderr = open(desktop / "app.log", "a", encoding="utf-8", buffering=1)

    def refuse(text: str) -> int:
        print(text, flush=True)
        if quiet:
            appwindow.alert(text)
        return 1

    # With a terminal cli.main has said it; without one it has nowhere to.
    problem = homes.env_problem(home)
    if problem:
        return refuse(problem)
    try:
        return _start(args, home, refuse, log)
    except Exception:
        if not quiet:
            raise
        from .cli import report_line

        traceback.print_exc()
        # In the log too: a link cannot be copied out of a dialog.
        print(report_line(), flush=True)
        appwindow.alert(langs.term(f"personagent could not start. The details are in {desktop / 'app.log'}.")
                        + "\n" + report_line())
        return 1


def _no_display(platform: str = sys.platform, env=os.environ) -> bool:
    """Linux with no screen to open a browser on, as over SSH: Python would
    start a text browser in this terminal. BROWSER is how a remote editor
    opens links on the user's own computer, so it counts as a display."""
    return platform.startswith("linux") and not (
        env.get("DISPLAY") or env.get("WAYLAND_DISPLAY") or env.get("BROWSER"))


def _start(args: argparse.Namespace, home: Path, refuse: Callable[[str], int], log=None) -> int:
    import uvicorn
    desktop = home / "runtime" / "desktop"
    info = desktop / "welcome.json"
    lock = FileLock(info.with_suffix(".lock"), timeout=0)
    try:
        lock.acquire()
        if log:
            # This start is the one that runs: its log begins here.
            log.truncate(0)
    except LockUnavailable:
        url = sw._read_json(info).get("url", "")
        if not url:
            return refuse(langs.term("personagent is starting. Try again in a moment."))
        print(url, flush=True)
        if not args.no_browser and (args.browser or not _raise_window(url)):
            webbrowser.open(url)
        return 0
    token = secrets.token_urlsafe(32)
    sockets: list[socket.socket] = []
    try:
        settings = pageaccess.read(home)
        problem = page_problem(settings)
        if problem:
            return refuse(problem)
        stopped = stop_leftovers(home)
        if stopped:
            print(langs.term(f"Stopped what an earlier personagent left running: {', '.join(stopped)}."))
        port = settings.port_or(args.port)
        try:
            sockets = pageaccess.listen(settings, port)
        except OSError:
            if args.port:
                return refuse(langs.term(f"Port {args.port} is in use. Leave --port out to pick a free one."))
            return refuse(_port_taken(port))
        port = sockets[0].getsockname()[1]
        url = f"http://{pageaccess.local_link_host(settings)}:{port}/#token={token}"
        try:
            atomic_write_text(info, json.dumps({"url": url}))
        except OSError as error:
            return refuse(langs.term(f"personagent cannot write to {desktop}: {error.strerror or error}. "
                                     f"Free some space or check who may write there, then start it again."))
        windowed = not (args.browser or args.no_browser) and appwindow.available()
        if windowed:
            print(langs.term(f"personagent {__version__}\n\n  {url}\n\nClose the personagent window to stop."), flush=True)
        else:
            print(langs.term(f"personagent {__version__}\n\n  {url}\n\nKeep this window open. Press Ctrl+C to stop."), flush=True)
        for line in remote_lines(settings, port):
            print(line, flush=True)
        notice = updates.start_line(home)
        if notice:
            print(notice, flush=True)
        gate = pageaccess.Gate(home)
        app = create_app(home, token, gate=gate)
        app.state.door = pageaccess.Door(app, gate, settings, port)
        server = uvicorn.Server(uvicorn.Config(app, host=settings.host, port=port, log_level="warning"))
        if windowed:
            _serve_in_window(app, server, sockets, url, desktop, hidden=args.background)
            return 0
        if not args.no_browser and not args.browser and _no_display():
            print(no_display_hint(home), flush=True)
        elif not args.no_browser:
            # The socket already listens, so an early request waits its turn.
            timer = threading.Timer(0, webbrowser.open, args=(url,))
            timer.daemon = True
            timer.start()
        app.state.shutdown = lambda: setattr(server, "should_exit", True)
        server.run(sockets=sockets)
        return 0
    finally:
        for sock in sockets:
            sock.close()
        info.unlink(missing_ok=True)
        lock.release()


def page_problem(settings: pageaccess.Settings) -> str:
    """Why the page may not listen as configured, one line per setting; '' when it may."""
    return "\n".join(f"{key}: {langs.term(sentence)}" for level, key, sentence in pageaccess.problems(settings)
                     if level == "ERROR")


def _port_taken(port: int) -> str:
    return langs.term(f"Port {port} is in use, or PAGE_HOST is not an address of this computer. "
                      f"Set PAGE_PORT to another port, or correct PAGE_HOST.")


def remote_lines(settings: pageaccess.Settings, port: int) -> list[str]:
    """Where another device finds the page, and what plain HTTP exposes; none on loopback."""
    if not settings.remote:
        return []
    if pageaccess.in_container():
        where = langs.term(f"From another device, open the port this container publishes (it listens on "
                           f"{port} inside) on the computer running it, and sign in with the page password.")
    else:
        address = settings.host if not pageaccess.is_wildcard(settings.host) else pageaccess.guess_address()
        if address:
            shown = f"[{address}]" if ":" in address else address
            where = langs.term(f"From another device, open http://{shown}:{port}/ and sign in with the page password.")
        else:
            where = langs.term(f"From another device, open this computer's address at port {port} "
                               f"and sign in with the page password.")
    return [where, langs.term(
        "The page is served over plain HTTP, so on a network the password and the session can be read "
        "in transit. Reach it through an SSH tunnel, a VPN such as Tailscale, or a reverse proxy with "
        f"HTTPS; {DEPLOY_DOCS}#reaching-the-page-safely shows how.")]


def _first_password(home: Path) -> str:
    """In a container with no page password: a random one, saved as a hash; '' otherwise."""
    settings = pageaccess.read(home)
    if not (settings.remote and not settings.password and not settings.invalid and pageaccess.in_container()):
        return ""
    password = secrets.token_urlsafe(18)
    sw.copy_env_template(home)
    sw.write_env(home / ".env", {"PAGE_PASSWORD": pageaccess.hash_password(password)})
    return password


def serve_headless(home: Path) -> int:
    """`personagent up` with the page: the character, its platforms and the
    page together, with no window and no browser. Setup may happen on the
    page, so no model key is needed to start."""
    import uvicorn
    from .storage import ALREADY_RUNNING, RuntimeInstanceLock
    from .services import _memory_problem

    generated = _first_password(home)
    settings = pageaccess.read(home)
    problem = page_problem(settings)
    if problem:
        print(problem, file=sys.stderr)
        return 2
    if sw.env_get(home / ".env", "LLM_API_KEY"):
        damaged = _memory_problem(home)
        if damaged:
            print(damaged, file=sys.stderr)
            return 2
        if not sw.env_get(home / ".env", "CONNECTOR_TOKEN"):
            # As `up` without the page: the connectors sign with it.
            sw.write_env(home / ".env", {"CONNECTOR_TOKEN": secrets.token_urlsafe(32)})
    desktop = home / "runtime" / "desktop"
    info = desktop / "welcome.json"
    lock = FileLock(info.with_suffix(".lock"), timeout=0)
    try:
        lock.acquire()
    except LockUnavailable:
        print(langs.term(ALREADY_RUNNING.format(home=home)), file=sys.stderr)
        return 2
    sockets: list[socket.socket] = []
    try:
        probe = RuntimeInstanceLock(home)
        try:
            probe.acquire()
        except LockUnavailable:
            print(langs.term(ALREADY_RUNNING.format(home=home)), file=sys.stderr)
            return 2
        probe.release()
        updates.refresh_soon(home)
        stopped = stop_leftovers(home)
        if stopped:
            print(langs.term(f"Stopped what an earlier personagent left running: {', '.join(stopped)}."))
        port = settings.port_or()
        try:
            sockets = pageaccess.listen(settings, port)
        except OSError:
            print(_port_taken(port), file=sys.stderr)
            return 1
        port = sockets[0].getsockname()[1]
        token = secrets.token_urlsafe(32)
        url = f"http://{pageaccess.local_link_host(settings)}:{port}/#token={token}"
        atomic_write_text(info, json.dumps({"url": url}))
        print(langs.term(f"personagent {__version__}\n\n  {url}\n\nKeep this window open. Press Ctrl+C to stop."))
        for line in remote_lines(settings, port):
            print(line)
        if generated:
            # Printed once: only its hash is kept.
            print(langs.term(f"The page password, made for this first start and shown only this once: {generated}",
                             keep=(generated,)))
            print(langs.term("Change it with `personagent page password`."))
        if not sw.env_get(home / ".env", "LLM_API_KEY"):
            print(langs.term("No model key yet: open the page to finish the setup. The character starts once it is saved."))
        print(langs.term(f"Logs are in {desktop}."))
        notice = updates.start_line(home, "up")
        if notice:
            print(notice)
        gate = pageaccess.Gate(home)
        app = create_app(home, token, gate=gate, headless=True)
        app.state.door = pageaccess.Door(app, gate, settings, port)
        server = uvicorn.Server(uvicorn.Config(app, host=settings.host, port=port, log_level="warning"))
        app.state.shutdown = lambda: setattr(server, "should_exit", True)
        app.state.at_once = lambda: server.force_exit      # a second Ctrl+C
        # uvicorn raises the Ctrl+C again once everything has stopped.
        with contextlib.suppress(KeyboardInterrupt):
            server.run(sockets=sockets)
        return 0
    finally:
        for sock in sockets:
            sock.close()
        info.unlink(missing_ok=True)
        lock.release()
