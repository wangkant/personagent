"""An optional AstrBot installation under the agent home, using its own Python.

personagent's own page sets this AstrBot up, so it runs without its web
dashboard: there is no second login or password to manage."""
from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
import time
import venv
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from . import mirrors

# A download step that writes nothing for this long is stopped.
STALL_S = 300


class DownloadStalled(RuntimeError):
    """A download step made no progress for STALL_S seconds and was stopped."""


@dataclass(frozen=True)
class AstrBotInstallation:
    home: Path

    @property
    def root(self) -> Path:
        return self.home / "platforms" / "astrbot"

    @property
    def tools(self) -> Path:
        return self.home / "platforms" / "tools"

    @property
    def executable(self) -> Path:
        return self.tools / "bin" / ("astrbot.exe" if os.name == "nt" else "astrbot")

    @property
    def python(self) -> Path:
        base = self.tools / "envs" / "astrbot"
        return base / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

    def environment(self) -> dict[str, str]:
        env = os.environ.copy()
        env.update({
            "UV_TOOL_DIR": str(self.tools / "envs"),
            "UV_TOOL_BIN_DIR": str(self.tools / "bin"),
            "UV_PYTHON_INSTALL_DIR": str(self.tools / "python"),
            "ASTRBOT_ROOT": str(self.root),
        })
        # A caller's Python environment must not leak into the separate tool.
        for key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
            env.pop(key, None)
        return env


def _discard(installation: AstrBotInstallation) -> None:
    """Remove a half-made environment, so the next attempt starts clean. The
    Python that uv downloaded stays: uv puts it in place whole."""
    tools = installation.tools
    for path in (tools / "installer", tools / "envs", tools / "bin", tools / "tmp"):
        # On Windows a process that just ended can hold its files a moment longer.
        for _ in range(30):
            shutil.rmtree(path, ignore_errors=True)
            if not path.exists():
                break
            time.sleep(0.1)


def progress_marker(installation: AstrBotInstallation) -> int:
    """Bytes written under the tools folder, where the download steps put
    their files: a download that makes progress changes it."""
    total = 0
    for folder, _, files in os.walk(installation.tools):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(folder, name))
            except OSError:
                pass
    return total


def install_astrbot(home: Path, *, run: Optional[Callable[..., object]] = None,
                    probe: Optional[Callable[[str], bool]] = None,
                    step: Callable[[str], None] = lambda name: None, mirror: str = "") -> Path:
    """Install once, initialise with AstrBot's own config class, and return data/.

    `run(argv, env=..., cwd=...)` runs one step to its end and raises when
    the step fails or is stopped; left out, each step runs in this terminal.
    `probe(url)` tells whether PyPI and GitHub answer (mirrors.reachable);
    `step(name)` hears which step is running: network, tools, astrbot,
    mirror (the second attempt, through mirrors) or prepare. `mirror` is
    PERSONAGENT_MIRROR as .env sets it."""
    if run is None:
        run = functools.partial(subprocess.run, check=True)
    installation = AstrBotInstallation(home.resolve())
    installation.root.mkdir(parents=True, exist_ok=True)
    env = installation.environment()
    if not (installation.executable.is_file() and installation.python.is_file()):
        bootstrap = installation.tools / "installer"
        python = bootstrap / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        # A killed app can leave its installer running: end it before its files go.
        from .services import stop_leftovers   # imported here: services imports this module
        stop_leftovers(installation.home, under=installation.tools)
        step("network")
        routes = mirrors.attempts(mirrors.choose(probe, mirror), mirror)
        # Downloads land under tools/, where the progress of a step can be seen.
        scratch = installation.tools / "tmp"
        downloads = {**env, "UV_CACHE_DIR": str(installation.tools / "cache"),
                     "TMP": str(scratch), "TEMP": str(scratch), "TMPDIR": str(scratch)}
        for attempt, route in enumerate(routes):
            # An attempt that never got to clean up, such as a closed window.
            _discard(installation)
            try:
                step("mirror" if attempt else "tools")
                # pip is a step of its own: the builder's own pip setup cannot be stopped.
                venv.EnvBuilder(with_pip=False).create(bootstrap)
                scratch.mkdir(parents=True, exist_ok=True)
                run([str(python), "-m", "ensurepip", "--upgrade", "--default-pip"], env=downloads)
                run([str(python), "-m", "pip", "install", *mirrors.pip_args(route), "uv>=0.8,<1"],
                    env=downloads)
                if not attempt:
                    step("astrbot")
                run([str(python), "-m", "uv", "--no-config", "tool", "install", *mirrors.uv_args(route),
                     "--python", "3.12", "astrbot>=4.29,<5"], env=mirrors.uv_env(route, downloads))
                break
            except (subprocess.CalledProcessError, DownloadStalled):
                _discard(installation)
                if attempt == len(routes) - 1:
                    raise
            except BaseException:
                _discard(installation)
                raise
        shutil.rmtree(scratch, ignore_errors=True)
    step("prepare")
    data = installation.root / "data"
    if not (installation.root / ".astrbot").is_file():
        run([str(installation.executable), "init", "--yes"], cwd=installation.root, env=env)
    if not (data / "cmd_config.json").is_file():
        # `astrbot init` only creates directories; write AstrBot's default config.
        run([str(installation.python), "-c",
             "from astrbot.core.config.astrbot_config import AstrBotConfig; "
             "AstrBotConfig(config_path='data/cmd_config.json')"],
            cwd=installation.root, env=env)
    hide_dashboard(data)
    return data


# Only the character talks here: AstrBot's own model stays off, and AstrBot does
# not hold a chat back after 30 messages in a minute. The dashboard stays on
# loopback should it be turned back on.
_MANAGED = {
    "dashboard": {"enable": False, "host": "127.0.0.1"},
    "provider_settings": {"enable": False},
    "platform_settings": {"rate_limit": {"count": 0}},
}


def _merge(cfg: dict, wanted: dict) -> None:
    for key, value in wanted.items():
        if isinstance(value, dict):
            _merge(cfg.setdefault(key, {}), value)
        else:
            cfg[key] = value


def hide_dashboard(data: Path) -> dict:
    """Set the managed AstrBot up to carry the character's chats and nothing
    else. Returns the main config as written."""
    from .storage import atomic_write_text

    path = data / "cmd_config.json"
    before = path.read_text(encoding="utf-8-sig")  # AstrBot writes a BOM
    cfg = json.loads(before)
    _merge(cfg, _MANAGED)
    if cfg != json.loads(before):
        atomic_write_text(path, json.dumps(cfg, ensure_ascii=False, indent=4) + "\n")
    # Installs before 1.1 printed a dashboard password on their first start.
    (data.parent / ".initial-dashboard-login").unlink(missing_ok=True)
    return cfg


def start_astrbot(home: Path) -> int:
    installation = AstrBotInstallation(home.resolve())
    if not installation.executable.is_file():
        from . import langs
        from .setup_wizard import command

        raise FileNotFoundError(langs.term(f"AstrBot is not installed. Install it with: "
                                           f"{command('connect astrbot --install', home)}"))
    hide_dashboard(installation.root / "data")
    return subprocess.call([str(installation.executable), "run"],
                           cwd=installation.root, env=installation.environment())
