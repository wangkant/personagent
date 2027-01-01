"""The update notice: asking PyPI, remembering the answer, and how to update."""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

import httpx
import pytest

from persona_agent import __version__, doctor, home as homes, updates, welcome


def _no_network(url, **kw):
    raise AssertionError(f"a test reached the network: {url}")


@pytest.fixture(autouse=True)
def _check_on(monkeypatch):
    monkeypatch.setenv("UPDATE_CHECK_ENABLED", "true")
    monkeypatch.setattr(httpx, "get", _no_network)
    updates._attempted.clear()


class _Answer:
    def __init__(self, version: str):
        self.version = version

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return {"info": {"version": self.version}}


def _remember(home, latest: str, checked: float | None = None, failed: bool = False) -> None:
    path = home / "runtime" / "desktop" / "update.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"checked": time.time() if checked is None else checked,
                                "latest": latest, "failed": failed}), encoding="utf-8")


def _wait_idle() -> None:
    deadline = time.time() + 5
    while updates._running and time.time() < deadline:
        time.sleep(0.01)


def test_only_a_higher_plain_release_counts():
    assert updates.newer("1.2.2", "1.2.1")
    assert updates.newer("1.10.0", "1.9.9")
    assert updates.newer("2.0.0", "1.99.0")
    assert not updates.newer("1.2.1", "1.2.1")
    assert not updates.newer("1.2.0", "1.2.1")
    assert not updates.newer("1.3.0rc1", "1.2.1")
    assert not updates.newer("", "1.2.1")
    assert not updates.newer("1.3.0", "not a version")


def test_a_check_remembers_the_answer_and_a_failure_keeps_the_last_one(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: asked.append((url, kw)) or _Answer("99.0.0"))
    assert updates.check(tmp_path) == "99.0.0"
    url, kw = asked[0]
    assert url == updates.PYPI_URL
    # Only the version travels: no key, no home, nothing from .env.
    assert kw["headers"] == {"User-Agent": f"personagent/{__version__}"}
    found = updates.notice(tmp_path)
    assert found["version"] == "99.0.0"
    assert found["url"].endswith("/releases/tag/v99.0.0")

    def offline(url, **kw):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "get", offline)
    assert updates.check(tmp_path) == "99.0.0"
    assert updates.notice(tmp_path)["version"] == "99.0.0"
    assert updates._read(tmp_path)["failed"] is True
    # A home that does not exist yet gets no cache written into it.
    assert updates.check(tmp_path / "missing") == ""
    assert not (tmp_path / "missing").exists()


def test_no_notice_when_current_or_switched_off(tmp_path, monkeypatch):
    _remember(tmp_path, __version__)
    assert updates.notice(tmp_path) is None
    assert updates.line(None) == ""
    _remember(tmp_path, "99.0.0")
    (tmp_path / ".env").write_text("UPDATE_CHECK_ENABLED=false\n", encoding="utf-8")
    monkeypatch.delenv("UPDATE_CHECK_ENABLED")
    assert not updates.enabled(tmp_path)
    assert updates.notice(tmp_path) is None
    # The shell wins over .env.
    monkeypatch.setenv("UPDATE_CHECK_ENABLED", "true")
    assert updates.notice(tmp_path)["version"] == "99.0.0"


def test_asks_in_the_background_only_when_the_answer_is_stale(tmp_path, monkeypatch):
    calls, done = [], threading.Event()
    monkeypatch.setattr(updates, "check", lambda home: calls.append(home) or done.set() or "")
    _remember(tmp_path, "", checked=time.time() - 60)
    updates.refresh_soon(tmp_path)
    assert not calls
    _remember(tmp_path, "", checked=time.time() - updates.CHECK_EVERY_S - 60)
    updates.refresh_soon(tmp_path)
    assert done.wait(5)
    assert calls == [tmp_path]
    # A failed attempt is retried after an hour, not a day.
    _wait_idle()
    updates._attempted.clear()
    done.clear()
    _remember(tmp_path, "", checked=time.time() - updates.RETRY_AFTER_S - 60, failed=True)
    updates.refresh_soon(tmp_path)
    assert done.wait(5)
    _wait_idle()
    updates._attempted.clear()
    monkeypatch.setenv("UPDATE_CHECK_ENABLED", "false")
    done.clear()
    updates.refresh_soon(tmp_path)
    assert not done.wait(0.2)


def test_an_unwritable_cache_does_not_turn_polling_into_requests(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: asked.append(url) or _Answer("99.0.0"))

    def full_disk(*args, **kw):
        raise OSError("no space left")

    monkeypatch.setattr(updates, "atomic_write_text", full_disk)
    for _ in range(5):
        updates.refresh_soon(tmp_path)
        _wait_idle()
    assert len(asked) == 1


@pytest.mark.parametrize("marker, command", [
    ("uv-receipt.toml", "uv tool upgrade personagent"),
    ("pipx_metadata.json", "pipx upgrade personagent"),
])
def test_tool_environments_are_told_apart_by_their_marker_files(tmp_path, monkeypatch, marker, command):
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: False)
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    monkeypatch.setattr(updates, "_uv", lambda: "uv")
    (tmp_path / marker).write_text("", encoding="utf-8")
    assert updates.how_to_update() == (command, False)


def test_uv_is_found_where_the_installer_put_it_when_path_lacks_it(tmp_path, monkeypatch):
    """The installer's own first start, or a launcher whose session never read the edited shell file."""
    kept, empty = tmp_path / "kept bin", tmp_path / "empty"
    kept.mkdir()
    empty.mkdir()
    exe = kept / ("uv.exe" if sys.platform == "win32" else "uv")
    exe.write_text("", encoding="utf-8")
    exe.chmod(0o755)
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: False)
    monkeypatch.setattr(updates.langs, "under_uvx", lambda: False)
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    (tmp_path / "uv-receipt.toml").write_text("", encoding="utf-8")
    monkeypatch.setenv("PATH", str(empty))
    monkeypatch.setenv("PERSONAGENT_UV_DIR", str(kept))
    for name in ("LOCALAPPDATA", "XDG_DATA_HOME"):  # where a private copy of this computer's could be
        monkeypatch.setenv(name, str(empty))
    kind, commands = updates.plan()
    assert kind == "uv-tool" and commands[0][1:] == ["tool", "upgrade", "personagent"]
    assert Path(commands[0][0]) == exe, "the full path, which the helper can run"
    assert updates.blocked(kind, commands) == "", "so the app can update itself"
    shown, opens = updates.how_to_update()
    assert shown.endswith(" tool upgrade personagent") and str(kept) in shown and not opens
    assert shown.startswith(('"', "& ")), "quoted: the folder's name has a space"
    # On PATH, the command stays the short one.
    monkeypatch.setenv("PATH", str(kept))
    assert updates.plan() == ("uv-tool", [["uv", "tool", "upgrade", "personagent"]])
    assert updates.how_to_update() == ("uv tool upgrade personagent", False)


def test_the_installers_private_uv_goes_before_the_old_one_on_path(tmp_path, monkeypatch):
    """The installer makes that copy only when the uv it found was too old, so
    `uv` on PATH is the one it turned down."""
    name = "uv.exe" if sys.platform == "win32" else "uv"
    old, private = tmp_path / "old" / name, tmp_path / "data" / "personagent" / "uv" / name
    for exe in (old, private):
        exe.parent.mkdir(parents=True)
        exe.write_text("", encoding="utf-8")
        exe.chmod(0o755)
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: False)
    monkeypatch.setattr(updates.langs, "under_uvx", lambda: False)
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    (tmp_path / "uv-receipt.toml").write_text("", encoding="utf-8")
    monkeypatch.setenv("PATH", str(old.parent))
    for variable in ("LOCALAPPDATA", "XDG_DATA_HOME"):
        monkeypatch.setenv(variable, str(tmp_path / "data"))
    kind, commands = updates.plan()
    assert (kind, commands) == ("uv-tool", [[str(private), "tool", "upgrade", "personagent"]])
    assert updates.blocked(kind, commands) == ""
    assert str(private) in updates.how_to_update()[0]
    private.unlink()
    assert updates.plan()[1][0][0] == "uv"


def test_uvx_uv_venvs_and_pip(tmp_path, monkeypatch):
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: False)
    monkeypatch.setattr(sys, "prefix", "C:/Users/a/AppData/Local/uv/cache/archive-v0/abc")
    assert updates.how_to_update() == ("uvx personagent@latest", True)
    # A folder that merely starts with "archive-v" is not uv's cache.
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "Archive-Videos" / ".venv"))
    command, opens = updates.how_to_update()
    assert command.endswith("-m pip install -U personagent") and not opens
    (tmp_path / "pyvenv.cfg").write_text("home = /usr/bin\nuv = 0.8.3\n", encoding="utf-8")
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    monkeypatch.setattr(updates, "_uv", lambda: "uv")
    assert updates.how_to_update()[0].startswith("uv pip install -U personagent --python ")


def test_a_clone_pulls_and_reinstalls_and_a_source_zip_downloads(tmp_path, monkeypatch):
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: True)
    monkeypatch.setattr(homes, "CHECKOUT", tmp_path)
    assert updates.how_to_update() == ("", False)
    (tmp_path / ".git").mkdir()
    pull, install = updates.how_to_update()[0].splitlines()
    assert pull.startswith("git -C ") and pull.endswith(" pull")
    assert install.endswith(f"-m pip install -e {tmp_path}")


def test_the_terminal_line_ends_with_the_command():
    base = {"version": "9.9.9", "url": "https://example.invalid/v9.9.9"}
    assert updates.line({**base, "command": "", "opens": False}).endswith(base["url"])
    opens = updates.line({**base, "command": "uvx personagent@latest", "opens": True}, sub="up")
    assert opens.endswith("\n  uvx personagent@latest up")
    two = updates.line({**base, "command": "git -C x pull\npython -m pip install -e x", "opens": False})
    assert two.endswith("\n  git -C x pull\n  python -m pip install -e x")


def test_a_command_that_starts_gets_the_remembered_notice_and_asks_nothing(tmp_path, monkeypatch):
    """httpx.get fails every test here that reaches it: start_line reads the remembered answer only."""
    assert updates.start_line(tmp_path) == "", "nothing remembered yet"
    _remember(tmp_path, "99.0.0", checked=time.time() - updates.CHECK_EVERY_S - 60)
    assert updates.start_line(tmp_path).startswith("personagent 99.0.0 is available.")
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: False)
    monkeypatch.setattr(updates.langs, "under_uvx", lambda: True)
    # In the usual home the command is the short one.
    monkeypatch.delenv("AGENT_HOME", raising=False)
    monkeypatch.setattr(homes, "default_home", lambda: tmp_path)
    assert updates.start_line(tmp_path, "chat").endswith("\n  uvx personagent@latest chat")
    # Another home is named, or the new version would open without this one's key and character.
    other = tmp_path / "my home"
    _remember(other, "99.0.0")
    assert updates.start_line(other, "chat").endswith(f'\n  uvx personagent@latest --home "{other}" chat')
    assert updates.start_line(other).endswith(f'\n  uvx personagent@latest --home "{other}"')
    monkeypatch.setenv("AGENT_LANG", "zh")
    said = updates.start_line(tmp_path, "chat")
    assert said.startswith("personagent 99.0.0 已发布") and said.endswith("\n  uvx personagent@latest chat")
    monkeypatch.setenv("AGENT_LANG", "en")
    _remember(tmp_path, __version__)
    assert updates.start_line(tmp_path) == ""
    # A remembered answer of another shape stops nothing.
    (tmp_path / "runtime" / "desktop" / "update.json").write_text("[1]", encoding="utf-8")
    assert updates.start_line(tmp_path) == ""
    _remember(tmp_path, "99.0.0")
    monkeypatch.setenv("UPDATE_CHECK_ENABLED", "false")
    assert updates.start_line(tmp_path) == "", "turned off"


def test_start_and_up_name_the_home_the_new_version_must_open(tmp_path, monkeypatch, capsys):
    import uvicorn

    from persona_agent import services
    from persona_agent.setup_wizard import _quote

    class Stopped:
        """`up` without the page, stopped by Ctrl+C as soon as it has said its lines."""
        port_moved, agent_url = None, "http://127.0.0.1:8080"

        def __init__(self, home):
            pass

        def start_agent(self):
            pass

        start_direct = finish_replies = close = start_agent

        def running(self, name):
            if name == "agent":
                raise KeyboardInterrupt
            return False

    monkeypatch.setenv("AGENT_HOME", str(tmp_path))
    monkeypatch.setenv("AGENT_LANG", "en")
    (tmp_path / ".env").write_text("LLM_API_KEY=k\nCONNECTOR_TOKEN=t\n", encoding="utf-8")
    for name in ("LLM_API_KEY", "PAGE_HOST", "PAGE_PORT", "PAGE_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    _remember(tmp_path, "99.0.0")
    monkeypatch.setattr(homes, "is_checkout", lambda path=None: False)
    monkeypatch.setattr(updates.langs, "under_uvx", lambda: True)
    monkeypatch.setattr(uvicorn.Server, "run", lambda self, sockets=None: None)
    monkeypatch.setattr(welcome.pageaccess.Settings, "port_or", lambda self, chosen=0: chosen or 0)
    monkeypatch.setattr(services, "Services", Stopped)
    monkeypatch.setattr(services, "_stop_on_sigterm", lambda: None)
    new = f"  uvx personagent@latest --home {_quote(str(tmp_path))}"
    for run, command in ((lambda: welcome.main(["--no-browser"]), new),
                         (lambda: services.main([]), f"{new} up"),
                         (lambda: services.main(["--page"]), f"{new} up")):
        assert run() == 0
        said = capsys.readouterr().out
        assert command in said.splitlines(), said


def test_doctor_asks_only_when_the_answer_is_stale(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_HOME", str(tmp_path))
    asked = []
    monkeypatch.setattr(updates, "check", lambda home, timeout=0: asked.append(timeout) or "99.0.0")
    _remember(tmp_path, "99.0.0")
    assert doctor.update_notice()["version"] == "99.0.0"
    assert not asked
    _remember(tmp_path, "", checked=time.time() - updates.CHECK_EVERY_S - 60)
    assert doctor.update_notice()["version"] == "99.0.0"
    assert asked and asked[0] <= 10


def test_the_local_page_carries_the_notice_once_set_up(tmp_path, monkeypatch):
    _remember(tmp_path, "99.0.0")
    workspace = welcome.Workspace(tmp_path)
    try:
        assert workspace.summary()["update"]["version"] == "99.0.0"
        monkeypatch.setenv("UPDATE_CHECK_ENABLED", "false")
        assert workspace.summary()["update"] is None
    finally:
        workspace.close()
