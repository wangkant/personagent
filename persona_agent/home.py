"""Where a deployment lives, decided before any setting is read."""
from __future__ import annotations

import os
import sys
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
CHECKOUT = PACKAGE_DIR.parent


def is_checkout(path: Path = CHECKOUT) -> bool:
    """A source checkout carries pyproject.toml and the seed data beside the package."""
    return ((path / "pyproject.toml").is_file() and (path / "data").is_dir()
            and (path / "persona_agent").is_dir())


def resource(*parts: str) -> Path:
    """A file shipped with personagent: the tracked file in a checkout, else
    its copy under persona_agent/_bundled."""
    if is_checkout():
        return CHECKOUT.joinpath(*parts)
    return PACKAGE_DIR.joinpath("_bundled", *parts)


def default_home() -> Path:
    return Path.home() / "personagent"


def looks_like_home(path: Path) -> bool:
    # A stray data/ folder is not enough: that would claim most project folders.
    return is_checkout(path) or (
        (path / ".env").is_file() and (path / "persona.txt").is_file())


def find_home() -> Path:
    """AGENT_HOME, else this checkout, else a home in the cwd, else ~/personagent."""
    configured = os.getenv("AGENT_HOME", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    if is_checkout():
        return CHECKOUT
    cwd = Path.cwd().resolve()
    if looks_like_home(cwd):
        return cwd
    return default_home()


#: In a restore's folder: the files it moves aside, as [path, copy], and the paths it fills after that.
MOVES = "moves.json"


def undo_cut_restore(home: Path) -> None:
    """Put back what a restore cut off by the end of the process or a power cut had moved aside."""
    left = list((home / "backups").glob(f"restoring-*/{MOVES}"))
    if not left:
        return
    import json
    import shutil

    from .storage import LockUnavailable, RuntimeInstanceLock
    try:
        with RuntimeInstanceLock(home):  # held by a restore still at work
            for record in left:
                old, new = json.loads(record.read_text(encoding="utf-8"))
                if all(os.path.exists(kept) for _, kept in old):  # else no new file is there yet
                    for path in new:
                        Path(path).unlink(missing_ok=True)
                for path, kept in old:
                    if os.path.exists(kept):
                        shutil.move(kept, path)
                record.unlink()
                shutil.rmtree(record.parent, ignore_errors=True)
    except (LockUnavailable, OSError):
        pass  # tried again at the next start


#: Settings this process took from <home>/.env rather than from the shell.
FROM_ENV_FILE: set[str] = set()


def env_problem(home: Path) -> str:
    """Which of the two files people edit, .env and persona.txt, cannot be read as text, or ''.

    Windows PowerShell's `>` and Notepad's "Unicode" write UTF-16. In plain
    English: the language to say it in is a setting in .env."""
    for path in (home / ".env", home / "persona.txt"):
        try:
            path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return (f"personagent: {path} is not saved as UTF-8, so it cannot be read. "
                    "Save it as UTF-8 and run again.")
        except OSError:
            pass
    return ""


def load_env() -> Path:
    """Load <home>/.env without overriding the shell, and return the home."""
    from dotenv import dotenv_values

    home = find_home()
    problem = env_problem(home)
    if problem:
        print(problem, file=sys.stderr)
        raise SystemExit(2)
    values = dotenv_values(home / ".env")
    for key, value in values.items():
        if value is not None and key not in os.environ:
            os.environ[key] = value
            FROM_ENV_FILE.add(key)
    return home
