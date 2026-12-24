"""Whether a newer personagent is on PyPI. Asked at most once a day, in the
background (doctor asks itself when the answer is older), and the request
carries only the version number."""
from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from pathlib import Path

from . import __version__, home as homes, langs
from .config_env import env_bool
from .storage import atomic_write_text

PYPI_URL = "https://pypi.org/pypi/personagent/json"
# A container is updated by pulling the new image, never from inside.
CONTAINER_UPDATE = "docker compose pull && docker compose up -d"
RELEASE_URL = "https://github.com/wangkant/personagent/releases/tag/v{version}"
CHECK_EVERY_S = 24 * 3600
# Where the installers keep data of their own: the system's folders, not personagent settings.
LOCAL_DATA = "LOCALAPPDATA"
XDG_DATA = "XDG_DATA_HOME"
UV_DIR = "PERSONAGENT_UV_DIR"
RETRY_AFTER_S = 3600
# Generous: through some proxies PyPI's TLS handshake alone takes seconds.
TIMEOUT_S = 15.0

_lock = threading.Lock()
_running: set[Path] = set()
# When each home last started a check, so an unwritable cache cannot turn
# the page's polling into a request every few seconds.
_attempted: dict[Path, float] = {}
_enabled: dict[tuple, bool] = {}


def _release(version: str) -> tuple[int, ...] | None:
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", version or "")
    return tuple(int(n) for n in match.groups()) if match else None


def newer(latest: str, current: str = __version__) -> bool:
    """Only a plain X.Y.Z release counts, so a pre-release is never offered."""
    mine = _release(current)
    if mine is None or not re.fullmatch(r"\d+\.\d+\.\d+", latest or ""):
        return False
    return _release(latest) > mine


def enabled(home: Path) -> bool:
    env = home / ".env"
    try:
        stamp = env.stat().st_mtime_ns
    except OSError:
        stamp = None
    # Remembered per .env version, so a bad value warns once, not every poll.
    key = (str(home), stamp, os.environ.get("UPDATE_CHECK_ENABLED"))
    if key not in _enabled:
        from dotenv import dotenv_values

        values = ({k: v for k, v in dotenv_values(env).items() if v is not None}
                  if stamp is not None else {})
        values.update(os.environ)  # the shell wins over .env, as everywhere else
        _enabled[key] = env_bool("UPDATE_CHECK_ENABLED", True, env=values)
    return _enabled[key]


def _cache(home: Path) -> Path:
    return home / "runtime" / "desktop" / "update.json"


def _read(home: Path) -> dict:
    try:
        data = json.loads(_cache(home).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data


def stale(home: Path) -> bool:
    """The last answer is a day old, or an hour old after a failed attempt."""
    last = _read(home)
    checked, wait = last.get("checked"), RETRY_AFTER_S if last.get("failed") else CHECK_EVERY_S
    return checked is None or not 0 <= time.time() - checked < wait


def check(home: Path, timeout: float = TIMEOUT_S) -> str:
    """Ask PyPI now and remember the answer; a failure keeps the last one."""
    import httpx

    latest = ""
    try:
        response = httpx.get(PYPI_URL, timeout=timeout, follow_redirects=True,
                             headers={"User-Agent": f"personagent/{__version__}"})
        response.raise_for_status()
        latest = str(response.json()["info"]["version"])
    except Exception:  # offline, blocked, or an answer of another shape
        pass
    failed = not latest
    latest = latest or str(_read(home).get("latest") or "")
    if home.is_dir():  # doctor may name a home that does not exist yet
        try:
            atomic_write_text(_cache(home), json.dumps(
                {"checked": time.time(), "latest": latest, "failed": failed}), fsync=False)
        except OSError:
            pass
    return latest


def refresh_soon(home: Path) -> None:
    """Ask in the background when the last answer is stale."""
    if not enabled(home) or not stale(home):
        return
    key = home.resolve()
    with _lock:
        now = time.time()
        if key in _running or 0 <= now - _attempted.get(key, 0) < RETRY_AFTER_S:
            return
        _running.add(key)
        _attempted[key] = now

    def run() -> None:
        try:
            check(home)
        finally:
            with _lock:
                _running.discard(key)

    threading.Thread(target=run, name="personagent-update-check", daemon=True).start()


def how_to_update() -> tuple[str, bool]:
    """The command that updates this installation ('' for an unpacked source
    ZIP; a clone's has two lines), and whether it also starts personagent."""
    from .pageaccess import in_container
    from .setup_wizard import _program, _quote

    if in_container():
        return CONTAINER_UPDATE, False
    if homes.is_checkout():
        if not (homes.CHECKOUT / ".git").exists():
            return "", False
        root = _quote(str(homes.CHECKOUT))
        # A pull can bring new dependencies.
        return f"git -C {root} pull\n{_program(_python())} -m pip install -e {root}", False
    prefix = Path(sys.prefix)
    if langs.under_uvx():
        return "uvx personagent@latest", True
    if (prefix / "uv-receipt.toml").is_file():
        return f"{_program(_uv())} tool upgrade personagent", False
    if (prefix / "pipx_metadata.json").is_file():
        return "pipx upgrade personagent", False
    try:
        config = (prefix / "pyvenv.cfg").read_text(encoding="utf-8")
    except OSError:
        config = ""
    if re.search(r"^uv\s*=", config, re.MULTILINE):  # uv's venvs have no pip
        return f"{_program(_uv())} pip install -U personagent --python {_quote(_python())}", False
    return f"{_program(_python())} -m pip install -U personagent", False


def plan() -> tuple[str, list[list[str]]]:
    """How this installation came to be, and the commands that update it for
    the app to run after it quits. A source ZIP and uvx have none: the first
    is replaced by hand, the second fetches the new version when started."""
    from .pageaccess import in_container

    python = _python()
    if in_container():
        return "container", []
    if homes.is_checkout():
        if not (homes.CHECKOUT / ".git").exists():
            return "zip", []
        root = str(homes.CHECKOUT)
        # Fast-forward only: a clone someone changed is theirs to merge.
        return "git", [["git", "-C", root, "pull", "--ff-only"],
                       [python, "-m", "pip", "install", "-e", root]]
    prefix = Path(sys.prefix)
    if langs.under_uvx():
        return "uvx", []
    if (prefix / "uv-receipt.toml").is_file():
        return "uv-tool", [[_uv(), "tool", "upgrade", "personagent"]]
    if (prefix / "pipx_metadata.json").is_file():
        return "pipx", [["pipx", "upgrade", "personagent"]]
    try:
        config = (prefix / "pyvenv.cfg").read_text(encoding="utf-8")
    except OSError:
        config = ""
    if re.search(r"^uv\s*=", config, re.MULTILINE):
        return "uv-pip", [[_uv(), "pip", "install", "-U", "personagent", "--python", python]]
    return "pip", [[python, "-m", "pip", "install", "-U", "personagent"]]


def blocked(kind: str, commands: list[list[str]]) -> str:
    """Why the app cannot run this update itself, as a code, or ''."""
    import shutil
    import subprocess

    if not commands:
        return "update_by_hand"
    tool = commands[0][0]
    if tool in ("git", "uv", "pipx") and not shutil.which(tool):
        return "update_tool_missing"
    if kind == "git":
        try:
            changed = subprocess.run(
                ["git", "-C", str(homes.CHECKOUT), "status", "--porcelain", "--untracked-files=no"],
                capture_output=True, timeout=20, stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired):
            return "update_tool_missing"
        if changed.returncode or changed.stdout.strip():
            return "update_clone_changed"
    return ""


def _python() -> str:
    """This interpreter as someone would type it. The desktop icon starts
    pythonw.exe, which prints nothing in a terminal."""
    here = Path(sys.executable)
    console = here.with_name("python.exe")
    return str(console if here.name.lower() == "pythonw.exe" and console.is_file() else here)


def _private_uv() -> Path:
    """Where install.sh and install.ps1 keep a uv of their own, which they do
    only when the one they found was too old to use."""
    if os.name == "nt":
        base = os.environ.get(LOCAL_DATA) or Path.home() / "AppData" / "Local"
        return Path(base) / "personagent" / "uv" / "uv.exe"
    base = os.environ.get(XDG_DATA) or Path.home() / ".local" / "share"
    return Path(base) / "personagent" / "uv" / "uv"


def _uv() -> str:
    """`uv` as this session can run it: the installers' private copy when there
    is one, else the plain name when PATH has it, else the copy where the
    installers put it, which a PATH read before the installer ran lacks."""
    import shutil

    kept = _private_uv()
    if kept.is_file() and os.access(kept, os.X_OK):
        return str(kept)
    if shutil.which("uv"):
        return "uv"
    # Where the installers put it.
    folders = [os.environ.get(UV_DIR), Path.home() / ".local" / "bin", Path.home() / ".cargo" / "bin"]
    return next(filter(None, (shutil.which("uv", path=str(f)) for f in folders if f)), "uv")


def notice(home: Path, latest: str | None = None, *, always: bool = False) -> dict | None:
    """The newer release the last check found, and how to install it.
    `always`: also with the daily check turned off, for someone who asked."""
    if not (always or enabled(home)):
        return None
    latest = str(_read(home).get("latest") or "") if latest is None else latest
    if not newer(latest):
        return None
    from .pageaccess import in_container

    command, opens = how_to_update()
    return {"version": latest, "command": command, "opens": opens,
            "url": RELEASE_URL.format(version=latest), "container": in_container()}


def line(found: dict | None, sub: str = "") -> str:
    """The notice for a terminal, the command last so it copies cleanly;
    `sub` follows a command that starts personagent, such as `up`."""
    if not found:
        return ""
    head = f"personagent {found['version']} is available."
    if found.get("container"):
        return (f"{head} This copy runs in a container: where it was started, pull the new image and "
                f"start the container again:\n  {found['command']}")
    if not found["command"]:
        return f"{head} Download the new source from {found['url']}"
    if found["opens"]:
        return f"{head} Quit personagent, then start the new version with:\n  {found['command']} {sub}".rstrip()
    commands = "\n  ".join(found["command"].splitlines())
    return f"{head} Quit personagent, run this, then start it again:\n  {commands}"


def start_line(home: Path, sub: str = "") -> str:
    """The notice for a command to print as it starts, in the language of this
    install, or ''. A command that starts personagent names this home when a
    bare one would open another. It reads what the last check remembered and
    asks nothing (refresh_soon asks, in the background); whatever is wrong
    with the remembered answer, the command still starts."""
    from .setup_wizard import Launcher, _quote

    try:
        where = Launcher(python=sys.executable, home=home)._home_args()
        found = line(notice(home), " ".join([*map(_quote, where), sub]))
        return langs.term(found) if found else ""
    except Exception:
        return ""
