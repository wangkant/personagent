"""The desk panel: desktop icon, start at sign-in, where the data is, backups,
and starting over."""
from __future__ import annotations

import asyncio
import contextlib
import errno
import json
import os
import re
import shutil
import time
import zipfile
import zlib
from pathlib import Path

from dotenv import dotenv_values
from fastapi import Request

from .. import __version__, approvals, direct, langs, pageaccess, shortcut, usage
from .. import connections as conn
from .. import home as homes
from .. import setup_wizard as sw
from ..astrbot_install import AstrBotInstallation
from ..direct import base as direct_base
from ..stickers import drop_contexts
from ..storage import (PRIVATE_FILE_MODE, TRIAL_LOCK, LockUnavailable, RuntimeInstanceLock,
                       atomic_write_text, replace)
from . import chats

ERRORS: frozenset[str] = frozenset({
    "desk_unsupported", "desk_uvx", "desk_shortcut_failed", "desk_shortcut_no_folder", "desk_invalid_place",
    "desk_missing", "desk_backup_failed", "desk_invalid_backup",
    "desk_restore_failed", "desk_restore_undone", "desk_runtime_elsewhere", "desk_reset_failed",
    "desk_service_elsewhere"})

# Where a backup may go; nothing from a request is ever a path.
TARGETS = ("desktop", "documents", "backups")
# "desktop;documents" in place of the real folders, for tests and trial runs.
DIRS_ENV = "PERSONAGENT_USER_DIRS"
PREFIX = "personagent-backup-"
BACKUP_NAME = re.compile(r"personagent-backup-[0-9A-Za-z_-]{1,64}\.zip")
MANIFEST = "personagent-backup.json"
# A backup's own layout; runtime/ and stickers/ map to wherever this home keeps them.
ASTRBOT_FILE = "platforms/astrbot/data/cmd_config.json"
# All that a backup of 1.6.0 or before looked for; a later one lists it in its manifest.
FIRST_FILES = (".env", "persona.txt", "persona.card.json", "platforms/direct.json", ASTRBOT_FILE)
SINGLE_FILES = (*FIRST_FILES, *(f"avatar.{kind}" for kind in sw.OWN_AVATAR_TYPES))
# Tool servers of 1.6 and earlier: not read and not backed up, as 1.6 refuses a backup that has it.
OLD_TOOLS_FILE = "mcp.json"
# Rebuilt by the service, or only meaningful to the process that wrote it.
SKIP_NAMES = {"dashboard.token", "gateway_nonces.json", "__pycache__"}
SKIP_SUFFIXES = (".lock", ".tmp", ".pyc", ".part")
HELD_WAIT_S = 10.0
# What "forget" leaves in the runtime folder: the sticker library, who may chat and
# the record of model use (the person's check on their bill) are not memory.
KEEP_ON_FORGET = {"stickers.json", "dashboard.token", approvals.FILE_NAME, usage.USAGE_FILE, usage.PAGE_USAGE_FILE}
SERVICES = ("agent", "astrbot", "direct")
# What reading a damaged zip raises.
DAMAGED = (EOFError, zipfile.BadZipFile, zlib.error)
MAX_MEMBERS = 50_000
MAX_UNPACKED = 4 * 1024 ** 3


def _known_folder(kind: str) -> Path | None:
    override = os.environ.get(DIRS_ENV, "").strip()
    if override:
        parts = dict(zip(("desktop", "documents"), override.split(os.pathsep)))
        return Path(parts[kind]) if parts.get(kind) else None
    if os.name == "nt":
        import ctypes

        # CSIDL_DESKTOPDIRECTORY, CSIDL_PERSONAL: right even when OneDrive moved them.
        buffer = ctypes.create_unicode_buffer(260)
        csidl = {"desktop": 0x10, "documents": 0x05}[kind]
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buffer) == 0 and buffer.value:
            return Path(buffer.value)
        return None
    home = Path.home()
    path = _xdg_folder(kind, home) or home / ("Desktop" if kind == "desktop" else "Documents")
    return path if path.is_dir() else None


def _xdg_folder(kind: str, home: Path) -> Path | None:
    """The folder a Linux desktop names in user-dirs.dirs, where Desktop and
    Documents carry the names of the system's language (Schreibtisch, 桌面)."""
    config = os.environ.get("XDG_CONFIG_HOME", "").strip()
    try:
        text = ((Path(config) if config else home / ".config") / "user-dirs.dirs").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    name = "XDG_DESKTOP_DIR" if kind == "desktop" else "XDG_DOCUMENTS_DIR"
    found = None
    for line in text.splitlines():
        # NAME="$HOME/folder" or NAME="/folder", shell-escaped: the only forms the file allows.
        match = re.fullmatch(rf'\s*{name}\s*=\s*"(.*)"\s*', line)
        if not match:
            continue
        value = re.sub(r"\\(.)", r"\1", match[1])
        if value.startswith("$HOME/"):
            path = home / value[len("$HOME/"):]
        elif value.startswith("/"):
            path = Path(value)
        else:
            continue
        # A folder that is turned off is written as the home folder itself.
        found = path if path != home and path.is_dir() else None
    return found


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _move(source: Path, target: Path) -> None:
    try:
        replace(source, target)
    except OSError as exc:
        # backups/ or stickers/ may be a link to another disk.
        if exc.errno != errno.EXDEV:
            raise
        part = target.with_name(target.name + ".part")
        shutil.copy2(source, part)
        replace(part, target)
        _delete(source)


def _delete(path: Path) -> None:
    if os.name == "nt":  # a read-only file cannot be deleted there
        path.chmod(PRIVATE_FILE_MODE)
    path.unlink()


class Desk:
    def __init__(self, workspace):
        self.workspace = workspace
        self.home: Path = workspace.home

    # ---- where things are

    def runtime(self) -> Path:
        # Read the way the service's own process reads it: .env over this process.
        configured = dotenv_values(self.home / ".env").get("AGENT_RUNTIME_DIR")
        if configured is None:
            configured = os.environ.get("AGENT_RUNTIME_DIR", "")
        path = Path(str(configured or "").strip() or "runtime").expanduser()
        path = (path if path.is_absolute() else self.home / path).resolve()
        if path == self.home or not path.is_relative_to(self.home):
            raise ValueError("desk_runtime_elsewhere")
        return path

    def _page(self) -> dict:
        """Who may open the page: that belongs to this computer, not to the character."""
        values = self.workspace.config()
        return {name: values.get(name, "") for name in pageaccess.SETTINGS}

    def _roots(self) -> dict[str, Path]:
        return {"data": self.home / "data", "runtime": self.runtime(), "stickers": self.home / "stickers"}

    def target(self, name: str) -> Path | None:
        if name not in TARGETS:
            raise ValueError("desk_invalid_place")
        return self.home / "backups" if name == "backups" else _known_folder(name)

    def overview(self) -> dict:
        targets = [{"id": name, "path": str(path)} for name in TARGETS
                   if (path := self.target(name)) is not None]
        return {"home": str(self.home), "targets": targets, "backups": self.backups()}

    # ---- shortcuts

    def shortcuts(self) -> dict:
        if not shortcut.WINDOWS:
            return {"supported": False, "uvx": False, "icon": "off", "login": "off"}
        try:
            found = shortcut.status(self.home)
        except (RuntimeError, ValueError):
            raise ValueError("desk_shortcut_failed") from None
        icon = [found[k] for k in shortcut.ICON]
        return {"supported": True, "uvx": langs.under_uvx(),
                "icon": "on" if all(s == "on" for s in icon) else
                        "off" if all(s == "off" for s in icon) else "other",
                "login": found["startup"]}

    def set_shortcut(self, which: str, on: bool) -> dict:
        if which not in ("icon", "login"):
            raise ValueError("desk_invalid_place")
        if not shortcut.WINDOWS:
            raise ValueError("desk_unsupported")
        if on and langs.under_uvx():
            raise ValueError("desk_uvx")
        kinds = shortcut.ICON if which == "icon" else shortcut.LOGIN
        try:
            failed = shortcut.run(shortcut.script(self.home, remove=not on, kinds=kinds))
        except ValueError:
            failed = "redirected folders"
        if failed:
            raise ValueError("desk_shortcut_no_folder" if shortcut.NO_FOLDER in failed else "desk_shortcut_failed")
        return self.shortcuts()

    # ---- backups

    def _members(self) -> list[tuple[Path, str]]:
        """(file on disk, name in the zip) for everything a backup holds."""
        found: list[tuple[Path, str]] = []
        for name in SINGLE_FILES:
            path = self.home / name
            if path.is_file():
                found.append((path, name))
        logs = (self.home / "runtime" / "desktop").resolve()
        roots = self._roots()
        for label, root in roots.items():
            if not root.is_dir():
                continue
            for path in sorted(root.rglob("*")):
                if not path.is_file() or path.is_symlink():
                    continue
                relative, real = path.relative_to(root), path.resolve()
                # The runtime folder may lie inside data/ or stickers/; its files are listed once.
                if label != "runtime" and real.is_relative_to(roots["runtime"]):
                    continue
                if (real.is_relative_to(logs) or SKIP_NAMES & set(relative.parts)
                        or path.name.endswith(SKIP_SUFFIXES)):
                    continue
                # `personagent chat` works on a throwaway copy.
                # The chat log is never copied: a forget must reach every line of it.
                if label == "runtime" and relative.parts[0] in ("trial", "log"):
                    continue
                found.append((path, f"{label}/{relative.as_posix()}"))
        return found

    def _write_backup(self, folder: Path, tag: str = "") -> Path:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        path, n = folder / f"{PREFIX}{stamp}{tag}.zip", 1
        while path.exists():
            n += 1
            path = folder / f"{PREFIX}{stamp}{tag}-{n}.zip"
        partial = path.with_suffix(".zip.part")
        try:
            folder.mkdir(parents=True, exist_ok=True)
            with open(partial, "wb") as out:
                with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr(MANIFEST, json.dumps(
                        {"version": __version__, "created": int(time.time()), "files": SINGLE_FILES}))
                    for source, member in self._members():
                        try:
                            archive.write(source, member)
                        except FileNotFoundError:
                            # Replaced mid-walk by an atomic write; nothing to copy.
                            continue
                # What follows a safety backup deletes data: it has to survive a power cut.
                os.fsync(out.fileno())
            partial.replace(path)
        except OSError:
            # The folder itself may be what is wrong, so tidying up can fail too.
            with contextlib.suppress(OSError):
                partial.unlink()
            raise ValueError("desk_backup_failed") from None
        return path

    def backup(self, to: str) -> dict:
        folder = self.target(to)
        if folder is None:
            raise ValueError("desk_missing")
        path = self._write_backup(folder)
        return {"path": str(path), "name": path.name, "size": _size(path), "backups": self.backups()}

    def backups(self) -> list[dict]:
        found = []
        for where in TARGETS:
            folder = self.target(where)
            if folder is None or not folder.is_dir():
                continue
            for path in folder.glob(f"{PREFIX}*.zip"):
                if BACKUP_NAME.fullmatch(path.name) and path.is_file():
                    found.append({"place": where, "name": path.name, "size": _size(path),
                                  "when": int(path.stat().st_mtime)})
        return sorted(found, key=lambda item: -item["when"])[:20]

    def _destination(self, member: str) -> Path | None:
        """Where a member of a backup goes in this home; None if it may not."""
        if "\\" in member or member.startswith("/") or ":" in member:
            return None
        parts = member.split("/")
        if any(p in ("", ".", "..") for p in parts):
            return None
        if member in SINGLE_FILES:
            return self.home / member
        roots = self._roots()
        if parts[0] not in roots or len(parts) < 2:
            return None
        root = roots[parts[0]].resolve()
        path = root.joinpath(*parts[1:]).resolve()
        # Logs and the app's own records are never in a backup.
        if path.is_relative_to((self.home / "runtime" / "desktop").resolve()):
            return None
        return path if path.is_relative_to(root) and path != root else None

    def _check(self, path: Path) -> tuple[list[tuple[zipfile.ZipInfo, Path]], set[str]]:
        """(each member and where it goes, the single files this backup answers for)."""
        try:
            with zipfile.ZipFile(path) as archive:
                infos = archive.infolist()
                manifest = json.loads(archive.read(MANIFEST))
        except (OSError, KeyError, ValueError, *DAMAGED):
            raise ValueError("desk_invalid_backup") from None
        if len(infos) > MAX_MEMBERS or sum(i.file_size for i in infos) > MAX_UNPACKED:
            raise ValueError("desk_invalid_backup")
        plan = []
        for info in infos:
            if info.is_dir() or info.filename == MANIFEST:
                continue
            target = self._destination(info.filename)
            if target is None:
                raise ValueError("desk_invalid_backup")
            plan.append((info, target))
        return plan, set(manifest.get("files", FIRST_FILES))

    def _stop(self) -> set[str]:
        """Stop every service before files change;
        the services that were running."""
        services = self.workspace.services
        was = {name for name in SERVICES if services.running(name)}
        services.close()
        return was

    def _start_again(self, was: set[str]) -> None:
        """Bring back exactly the services that ran before, in the background; a backup may hold a paused home."""
        if not was or self.workspace.paused() or not self.workspace.config().get("LLM_API_KEY"):
            return

        def start() -> None:
            services = self.workspace.services
            for name in SERVICES:
                if name not in was:
                    continue
                try:
                    if name == "agent":
                        services.start_agent()
                    elif name == "astrbot":
                        if conn.connected(AstrBotInstallation(self.home).root / "data"):
                            self.workspace._connect_plugin()
                            services.start_astrbot()
                    else:
                        services.start_direct()
                except Exception:
                    continue  # the page shows what is not running
        try:
            self.workspace._future = self.workspace.worker.submit(start)
        except RuntimeError:
            pass  # the app is closing

    @contextlib.contextmanager
    def _held(self):
        # Held while files change: a service started elsewhere, or starting now, cannot load them.
        lock = RuntimeInstanceLock(self.home)
        # The service this page just stopped lets go of the lock a moment after
        # its launcher has ended: wait for that before blaming another process.
        deadline = time.monotonic() + HELD_WAIT_S
        while True:
            try:
                lock.acquire()
                break
            except LockUnavailable:
                if time.monotonic() >= deadline:
                    raise ValueError("desk_service_elsewhere") from None
                time.sleep(0.2)
        try:
            yield
        finally:
            lock.release()

    def _while_stopped(self, tag: str, work, *, restart: bool = True) -> Path:
        """Stop everything, save a safety backup, run work(runtime, safety); the backup's path.
        What ran is started again afterwards, and always after a failure."""
        runtime = self.runtime()  # before anything stops or is deleted
        with self.workspace._lock:
            self.workspace._idle()
            was = self._stop()
            done = False
            try:
                with self._held():
                    safety = self._write_backup(self.home / "backups", tag)
                    work(runtime, safety)
                done = True
                self.workspace.clear_chat()
                chats.forget_marks(self.workspace)
            finally:
                if restart or not done:
                    self._start_again(was)
        return safety

    def _clear_runtime(self, runtime: Path, keep: set[str]) -> None:
        logs = (self.home / "runtime" / "desktop").resolve()
        if not runtime.is_dir():
            return
        for path in runtime.iterdir():
            # A lock deleted while it is held lets a second holder in.
            if path.resolve() == logs or path.name in keep or path.name == TRIAL_LOCK:
                continue
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
        drop_contexts(runtime / "stickers.json")

    def _replaced(self, plan, singles: set[str]) -> list[Path]:
        """The files here that give way to a backup's: all that it would have held."""
        names = {info.filename for info, _ in plan}
        unknown = set(SINGLE_FILES) - singles
        clone = homes.is_checkout(self.home)  # its data/ holds the shipped files too
        return [path for path, member in self._members()
                if member in names or not (member in unknown or clone and member.startswith("data/"))]

    def _swap_in(self, path: Path, plan, singles: set[str]) -> None:
        """Put a backup's files in place of the present ones: all of them, or none."""
        backups = self.home / "backups"
        for left in backups.glob("restoring-*"):  # by a restore cut off; its safety backup holds all of it
            self._discard(left)
        aside = backups / f"restoring-{time.time_ns()}"
        aside.mkdir()
        # Not in mkdir: on Windows a mode there keeps every other account out of the restored files.
        aside.chmod(0o700)
        try:
            olds = [(old, aside / f"old-{n}") for n, old in enumerate(self._replaced(plan, singles))]
            news = []
            with zipfile.ZipFile(path) as archive:
                for n, (info, target) in enumerate(plan):
                    new = aside / f"new-{n}"
                    with archive.open(info) as source, open(new, "wb") as out:
                        shutil.copyfileobj(source, out)
                    new.chmod(PRIVATE_FILE_MODE)
                    if info.filename == ".env":
                        # As it is here, not as in the backup: where the memory goes, and who may open the page.
                        sw.write_env(new, {"AGENT_RUNTIME_DIR": self.runtime().relative_to(self.home).as_posix(), **self._page()})
                    news.append((new, target))
            # For the next start, should this one end before the files are in place.
            atomic_write_text(aside / homes.MOVES, json.dumps(
                [[(str(old), str(kept)) for old, kept in olds], [str(target) for _, target in news]]))
            done = []
            try:
                for source, target in olds + news:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    _move(source, target)
                    done.append((source, target))
            except OSError:
                stuck = False
                for source, target in reversed(done):
                    try:
                        _move(target, source)
                    except OSError:
                        stuck = True  # the others still go back
                if stuck:
                    raise ValueError("desk_restore_failed") from None
                raise
        finally:
            self._discard(aside)

    def _discard(self, aside: Path) -> None:
        # What another program holds open stays until the next restore.
        with contextlib.suppress(OSError):
            (aside / homes.MOVES).unlink(missing_ok=True)  # first: with this gone, nothing is undone
            for path in aside.iterdir():
                with contextlib.suppress(OSError):
                    _delete(path)
            aside.rmdir()

    def restore(self, place: str, name: str) -> dict:
        folder = self.target(place) if place in TARGETS else None
        if folder is None or not BACKUP_NAME.fullmatch(name):
            raise ValueError("desk_invalid_backup")
        path = folder / name
        if not path.is_file():
            raise ValueError("desk_missing")
        plan, singles = self._check(path)

        def work(runtime: Path, safety: Path) -> None:
            self._check(safety)  # one that could not be restored is no safety
            try:
                self._swap_in(path, plan, singles)
            except DAMAGED:
                raise ValueError("desk_invalid_backup") from None
            except OSError:
                raise ValueError("desk_restore_undone") from None
            # What `personagent chat` kept is of the character that was here.
            shutil.rmtree(runtime / "trial", ignore_errors=True)
        safety = self._while_stopped("-before-restore", work)
        return {"files": len(plan), "safety": str(safety), "backups": self.backups()}

    # ---- starting over

    def forget(self) -> dict:
        def work(runtime: Path, safety: Path) -> None:
            try:
                self._clear_runtime(runtime, keep=KEEP_ON_FORGET)
                approvals.Store(approvals.path_in(runtime)).emptied()
            except OSError:
                raise ValueError("desk_reset_failed") from None
        safety = self._while_stopped("-before-forget", work)
        return {"safety": str(safety), "backups": self.backups()}

    def reset(self, remote: bool = False) -> dict:
        def work(runtime: Path, safety: Path) -> None:
            page = self._page()
            try:
                data = AstrBotInstallation(self.home).root / "data"
                for kind in conn.connected(data):
                    conn.remove_entry(data, kind)
                    sw.write_astrbot_config(data, conn.scope(sw.read_astrbot_config(data), kind, allow=False))
                direct_base.status_path(self.home).unlink(missing_ok=True)
                for kind in direct.KINDS:  # tokens of its login
                    direct.state_path(self.home, kind).unlink(missing_ok=True)
                for name in (*SINGLE_FILES, OLD_TOOLS_FILE):
                    path = self.home / name
                    if name != ASTRBOT_FILE and path.exists():  # its platforms are gone; the rest is AstrBot's own
                        _delete(path)
                if remote and page["PAGE_PASSWORD"]:  # another device asked, which would be shut out
                    sw.copy_env_template(self.home)
                    sw.write_env(self.workspace.env, page)
                self._clear_runtime(runtime, keep={"stickers.json"})
            except (OSError, ValueError):
                raise ValueError("desk_reset_failed") from None
        # Nothing is set up afterwards, so nothing starts again.
        safety = self._while_stopped("-before-reset", work, restart=False)
        return {"safety": str(safety), "backups": self.backups()}


def mount(app, workspace, body) -> None:
    desk = Desk(workspace)

    @app.get("/api/desk")
    async def overview():
        return await asyncio.to_thread(desk.overview)

    @app.get("/api/desk/shortcuts")
    async def shortcuts():
        return await asyncio.to_thread(desk.shortcuts)

    @app.post("/api/desk/shortcut")
    async def set_shortcut(request: Request):
        payload = await body(request)
        return await asyncio.to_thread(desk.set_shortcut, str(payload.get("which") or ""),
                                       payload.get("on") is True)

    @app.post("/api/desk/backup")
    async def backup(request: Request):
        payload = await body(request)
        return await asyncio.to_thread(desk.backup, str(payload.get("to") or ""))

    @app.post("/api/desk/restore")
    async def restore(request: Request):
        payload = await body(request)
        # The chat lock keeps the page's chat from starting the character mid-way.
        async with workspace._chat_lock:
            return await asyncio.to_thread(desk.restore, str(payload.get("place") or ""),
                                           str(payload.get("name") or ""))

    @app.post("/api/desk/forget")
    async def forget(request: Request):
        await body(request)
        async with workspace._chat_lock:
            return await asyncio.to_thread(desk.forget)

    @app.post("/api/desk/reset")
    async def reset(request: Request):
        await body(request)
        async with workspace._chat_lock:
            return await asyncio.to_thread(desk.reset, request.state.remote)
