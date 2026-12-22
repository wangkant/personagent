"""The runtime panel: running behind the window, and updating from inside the app."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from persona_agent import update_helper, updates, welcome
from persona_agent import home as homes
from persona_agent.panels import runtime

TOKEN = "test-local-capability"
HEADERS = {welcome.TOKEN_HEADER: TOKEN}


@pytest.fixture
def page(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_LANG", "en")
    workspace = welcome.Workspace(tmp_path)
    app = welcome.create_app(tmp_path, TOKEN, workspace=workspace)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        yield types.SimpleNamespace(app=app, client=client, home=tmp_path, workspace=workspace,
                                    desktop=tmp_path / "runtime" / "desktop")
    workspace.close()


def _found(home: Path, latest: str = "99.0.0") -> None:
    cache = home / "runtime" / "desktop" / "update.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"checked": time.time(), "latest": latest, "failed": False}), encoding="utf-8")


def test_the_panel_needs_the_capability(page) -> None:
    assert page.client.get("/api/runtime").status_code == 403
    for path in ("background", "hide", "check", "update", "update/seen"):
        assert page.client.post(f"/api/runtime/{path}", json={}).status_code == 403, path


def test_background_can_be_chosen_only_where_a_window_can_hide(page) -> None:
    seen = page.client.get("/api/runtime", headers=HEADERS).json()
    assert seen["background"] is False and seen["canHide"] is False
    refused = page.client.post("/api/runtime/background", json={"on": True}, headers=HEADERS)
    assert (refused.status_code, refused.json()) == (400, {"error": "background_unavailable"})
    hidden = []
    page.app.state.window = types.SimpleNamespace(can_hide=True, hide=lambda: hidden.append(1) or True)
    on = page.client.post("/api/runtime/background", json={"on": True}, headers=HEADERS).json()
    assert on["background"] is True and on["canHide"] is True
    assert welcome.app_settings(page.desktop) == {"background": True}
    assert page.client.post("/api/runtime/hide", json={}, headers=HEADERS).json() == {"ok": True}
    assert hidden == [1]
    off = page.client.post("/api/runtime/background", json={"on": False}, headers=HEADERS).json()
    assert off["background"] is False, "turning it off never needs the icon"


def test_checking_now_asks_and_shows_what_it_found(page, monkeypatch) -> None:
    asked = []

    def check(home, timeout):
        asked.append(timeout)
        _found(home)
        return "99.0.0"

    monkeypatch.setattr(updates, "check", check)
    monkeypatch.setattr(updates, "plan", lambda: ("pip", [["python", "-m", "pip", "install", "-U", "personagent"]]))
    seen = page.client.post("/api/runtime/check", json={}, headers=HEADERS).json()
    assert asked == [10.0]
    assert seen["update"]["version"] == "99.0.0" and seen["updateBlocked"] == ""
    assert seen["update"]["url"].endswith("v99.0.0") and seen["checked"]


@pytest.mark.parametrize("kind, commands, tools, refusal", [
    ("zip", [], (), "update_by_hand"),
    ("uvx", [], (), "update_by_hand"),
    ("uv-tool", [["uv", "tool", "upgrade", "personagent"]], (), "update_tool_missing"),
    ("uv-tool", [["uv", "tool", "upgrade", "personagent"]], ("uv",), ""),
    ("pip", [["python", "-m", "pip", "install", "-U", "personagent"]], (), ""),
])
def test_what_stops_the_app_from_updating_itself(monkeypatch, kind, commands, tools, refusal) -> None:
    import shutil

    monkeypatch.setattr(shutil, "which", lambda name: name if name in tools else None)
    assert updates.blocked(kind, commands) == refusal


def test_a_clone_someone_changed_is_theirs_to_update(monkeypatch) -> None:
    import shutil

    monkeypatch.setattr(shutil, "which", lambda name: name)
    answers = iter([b" M README.md\n", b""])
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=next(answers)))
    commands = [["git", "-C", "x", "pull", "--ff-only"]]
    assert updates.blocked("git", commands) == "update_clone_changed"
    assert updates.blocked("git", commands) == ""


def test_the_plan_matches_the_command_the_page_shows(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(homes, "is_checkout", lambda path=homes.CHECKOUT: False)
    monkeypatch.setattr(updates.langs, "under_uvx", lambda: False)
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    kind, commands = updates.plan()
    assert kind == "pip" and commands == [[updates._python(), "-m", "pip", "install", "-U", "personagent"]]
    (tmp_path / "uv-receipt.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(updates, "_uv", lambda: "uv")
    assert updates.plan() == ("uv-tool", [["uv", "tool", "upgrade", "personagent"]])
    monkeypatch.setattr(updates.langs, "under_uvx", lambda: True)
    assert updates.plan() == ("uvx", [])


def test_update_stops_everything_leaves_a_helper_and_quits(page, monkeypatch) -> None:
    refused = page.client.post("/api/runtime/update", json={}, headers=HEADERS)
    assert refused.json() == {"error": "update_none"}
    _found(page.home)
    monkeypatch.setattr(updates, "plan", lambda: ("zip", []))
    assert page.client.post("/api/runtime/update", json={}, headers=HEADERS).json() == {"error": "update_by_hand"}

    commands = [["python", "-m", "pip", "install", "-U", "personagent"]]
    monkeypatch.setattr(updates, "plan", lambda: ("pip", commands))
    order, spawned = [], {}
    monkeypatch.setattr(page.workspace, "close", lambda: order.append("stopped"))
    page.app.state.shutdown = lambda: order.append("quit")
    monkeypatch.setenv("LLM_API_KEY", "sk-secret")
    monkeypatch.setattr(homes, "FROM_ENV_FILE", {"LLM_API_KEY"})

    def popen(argv, **options):
        order.append("helper")
        spawned.update(argv=argv, env=options["env"])

    # runtime.subprocess is the one module everybody shares; nothing else spawns here.
    monkeypatch.setattr(runtime.subprocess, "Popen", popen)
    assert page.client.post("/api/runtime/update", json={}, headers=HEADERS).json() == {"ok": True}
    assert order == ["helper", "stopped", "quit"], "nothing stops until the helper is on its way"
    plan = json.loads((page.desktop / "update-plan.json").read_text(encoding="utf-8"))
    assert plan["commands"] == commands and plan["pid"] == os.getpid()
    assert plan["relaunch"][1:] == ["-m", "persona_agent", "start", "--home", str(page.home)]
    assert Path(spawned["argv"][1]) == page.desktop / "update_helper.py", "a copy outside the package"
    assert "LLM_API_KEY" not in spawned["env"], "the helper does not get the keys"


def test_an_update_that_cannot_start_leaves_the_app_as_it_was(page, monkeypatch) -> None:
    _found(page.home)
    monkeypatch.setattr(updates, "plan", lambda: ("pip", [["python", "-m", "pip", "install", "-U", "personagent"]]))
    stopped = []
    monkeypatch.setattr(page.workspace, "close", lambda: stopped.append(1))

    def no_helper(home, commands):
        raise OSError("python moved")

    monkeypatch.setattr(runtime, "start_update", no_helper)
    refused = page.client.post("/api/runtime/update", json={}, headers=HEADERS)
    assert (refused.status_code, refused.json()) == (400, {"error": "update_not_started"})
    assert stopped == []


def test_a_check_that_did_not_reach_the_server_is_not_called_up_to_date(page) -> None:
    cache = page.desktop / "update.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"checked": time.time(), "latest": "", "failed": True}), encoding="utf-8")
    seen = page.client.get("/api/runtime", headers=HEADERS).json()
    assert seen["update"] is None and seen["checkFailed"] is True and seen["updateKind"]


def test_the_helper_updates_reports_and_reopens(tmp_path, monkeypatch) -> None:
    started = []
    monkeypatch.setattr(update_helper, "reopen", started.append)
    plan = {"pid": 0, "from": "1.0.0", "log": str(tmp_path / "update.log"),
            "result": str(tmp_path / "result.json"), "relaunch": ["app", "start"],
            "commands": [[sys.executable, "-c", "print('installing')"]]}
    monkeypatch.setattr(update_helper, "gone", lambda pid, seconds: True)
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    assert update_helper.main([str(path)]) == 0
    assert json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))["ok"] is True
    assert "installing" in (tmp_path / "update.log").read_text(encoding="utf-8")

    plan["commands"] = [[sys.executable, "-c", "raise SystemExit(3)"], [sys.executable, "-c", "print('never')"]]
    path.write_text(json.dumps(plan), encoding="utf-8")
    assert update_helper.main([str(path)]) == 3
    assert json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))["ok"] is False
    assert "never" not in (tmp_path / "update.log").read_text(encoding="utf-8")
    assert started == [["app", "start"]] * 2, "the app reopens whether or not the update worked"


def test_the_helper_waits_for_a_real_process_to_end() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.6)"])
    assert update_helper.gone(child.pid, 0.1) is False
    assert update_helper.gone(child.pid, 10) is True
    child.wait()


def test_the_helper_names_the_folder_the_reopened_app_writes_to(tmp_path, monkeypatch) -> None:
    named = []
    monkeypatch.setattr(update_helper, "LOG_DIR", ".")
    monkeypatch.setattr(update_helper, "reopen", lambda command: named.append(update_helper.LOG_DIR))
    monkeypatch.setattr(update_helper, "gone", lambda pid, seconds: True)
    desktop = tmp_path / "runtime" / "desktop"
    desktop.mkdir(parents=True)
    path = tmp_path / "plan.json"
    path.write_text(json.dumps({"pid": 0, "log": str(desktop / "update.log"), "result": str(desktop / "result.json"),
                                "relaunch": ["app", "start"], "commands": []}), encoding="utf-8")
    assert update_helper.main([str(path)]) == 0
    assert named == [str(desktop)], "beside update.log"


@pytest.mark.skipif(os.name == "nt", reason="on Windows the app is reopened without streams and keeps its own log")
def test_the_reopened_app_writes_to_a_private_log_in_a_session_of_its_own(tmp_path, monkeypatch) -> None:
    """It used to inherit the helper's /dev/null, so a start that failed after an update left no trace."""
    monkeypatch.setattr(update_helper, "LOG_DIR", str(tmp_path))
    log = tmp_path / "app.log"
    log.write_text("an earlier start\n", encoding="utf-8")
    log.chmod(0o644)
    update_helper.reopen([sys.executable, "-c", "import os, sys; print('own session', os.getsid(0) == os.getpid(), "
                                                "flush=True); sys.stderr.write('could not start')"])
    deadline = time.time() + 20
    while "could not start" not in log.read_text(encoding="utf-8") and time.time() < deadline:
        time.sleep(0.05)
    said = log.read_text(encoding="utf-8")
    assert said.startswith("an earlier start\n"), "added to, as the app itself adds to it"
    assert "own session True" in said and "could not start" in said
    assert log.stat().st_mode & 0o777 == 0o600, "`start` prints the page's link there"


@pytest.mark.skipif(os.name == "nt", reason="Windows has no terminal session to leave")
def test_the_helper_leaves_the_terminal_session_of_the_app_it_updates(tmp_path) -> None:
    """Closing the terminal the old app ran in must not end the update halfway."""
    ended = subprocess.Popen([sys.executable, "-c", "pass"])
    ended.wait()
    # A copy outside the package, as the app makes one: run from inside, the package's modules would shadow Python's.
    helper = tmp_path / "update_helper.py"
    helper.write_bytes(Path(update_helper.__file__).read_bytes())
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({
        "pid": ended.pid, "log": str(tmp_path / "update.log"), "result": str(tmp_path / "result.json"),
        "commands": [[sys.executable, "-c", "import os; print('session', os.getsid(0))"]],
        "relaunch": [sys.executable, "-c", "pass"]}), encoding="utf-8")
    running = subprocess.Popen([sys.executable, str(helper), str(plan)], stdin=subprocess.DEVNULL)
    assert running.wait(timeout=60) == 0
    said = (tmp_path / "update.log").read_text(encoding="utf-8").splitlines()
    assert f"session {running.pid}" in said, "a session of its own, which it leads"


def test_someone_who_asks_is_told_even_with_the_daily_check_off(page, monkeypatch) -> None:
    monkeypatch.setenv("UPDATE_CHECK_ENABLED", "false")
    _found(page.home)
    assert updates.notice(page.home) is None
    assert page.client.get("/api/runtime", headers=HEADERS).json()["update"]["version"] == "99.0.0"


def test_the_result_of_the_last_update_shows_once(page) -> None:
    page.desktop.mkdir(parents=True, exist_ok=True)
    (page.desktop / "update-result.json").write_text(json.dumps({"ok": False, "from": "1.0.0", "failed": "pip"}), encoding="utf-8")
    (page.desktop / "update.log").write_text("\n".join(f"line {n}" for n in range(100)), encoding="utf-8")
    assert page.client.get("/api/runtime", headers=HEADERS).json()["lastUpdate"] == {"ok": False, "from": "1.0.0"}
    lines = page.client.get("/api/runtime/update/log", headers=HEADERS).json()["lines"]
    assert len(lines) == runtime.LOG_TAIL and lines[-1] == "line 99"
    assert page.client.post("/api/runtime/update/seen", json={}, headers=HEADERS).json() == {"ok": True}
    assert page.client.get("/api/runtime", headers=HEADERS).json()["lastUpdate"] is None


def test_the_panel_shows_what_the_models_used_today_and_this_week(page) -> None:
    from persona_agent import usage

    assert page.client.get("/api/runtime", headers=HEADERS).json()["usage"]["week"]["calls"] == 0
    now = time.time()
    book = usage.UsageBook(page.home / "runtime" / usage.USAGE_FILE)
    book.add("main", {"prompt_tokens": 900, "completion_tokens": 100, "cost": 0.01}, now)
    book.add("judge", {"prompt_tokens": 50}, now)
    book.add("main", {"prompt_tokens": 10}, now - 3 * 86400)
    book.add("main", {"prompt_tokens": 10}, now - 9 * 86400)
    book.flush(now)
    seen = page.client.get("/api/runtime", headers=HEADERS).json()["usage"]
    assert (seen["today"]["calls"], seen["today"]["tokens"], seen["today"]["cost"]) == (2, 1050, 0.01)
    assert (seen["week"]["calls"], seen["week"]["tokens"]) == (3, 1060)
    assert [m["model"] for m in seen["models"]] == ["main", "judge"]
    assert seen["todayPurposes"] == {"other": 2}


def test_the_panel_splits_todays_requests_by_purpose(page) -> None:
    from persona_agent import usage

    now = time.time()
    book = usage.UsageBook(page.home / "runtime" / usage.USAGE_FILE)
    for label in ("reply", "reply", "gate", "check"):
        book.add("main", {}, now, label)
    book.flush(now)
    seen = page.client.get("/api/runtime", headers=HEADERS).json()["usage"]
    assert seen["todayPurposes"] == {"reply": 2, "gate": 1, "check": 1}
    source = (welcome.ASSETS / "panels" / "runtime.js").read_text(encoding="utf-8")
    for label in usage.PURPOSES:
        assert source.count(f"    runtime_use_{label}: ") == 2, label


def test_the_use_line_is_in_every_page_language() -> None:
    import re

    source = (welcome.ASSETS / "panels" / "runtime.js").read_text(encoding="utf-8")
    keys = ("runtime_useTitle", "runtime_useToday", "runtime_useWeek", "runtime_useNoCost",
            "runtime_useNone")
    for key in keys:
        assert source.count(f"    {key}: ") == 2, key
    assert 'id = "runtime-use"' in source
    for code in welcome.PAGE_LANGUAGES:
        strings = json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))["strings"]
        missing = [k for k in keys if not strings.get(k, "").strip()]
        assert not missing, (code, missing)
        for key in ("runtime_useToday", "runtime_useWeek"):
            assert sorted(re.findall(r"\{\w+\}", strings[key])) == ["{calls}", "{cost}", "{tokens}"], (code, key)


# ---------------------------------------------------------------- the window's own bar

def test_a_browser_tab_and_a_framed_window_are_told_to_draw_no_bar(page) -> None:
    assert page.client.get("/api/window").status_code == 403
    assert page.client.post("/api/window", json={"action": "minimize"}).status_code == 403
    assert page.client.get("/api/window", headers=HEADERS).json() == {"frameless": False, "maximized": False}
    refused = page.client.post("/api/window", json={"action": "minimize"}, headers=HEADERS)
    assert (refused.status_code, refused.json()) == (400, {"error": "window_unavailable"})
    # A window that kept its title bar: the page's buttons are not shown and do nothing.
    own = {**HEADERS, runtime.WINDOW_HEADER: "its-key"}
    page.app.state.window = types.SimpleNamespace(
        can_hide=True, frameless=False, maximized=False, frame_seen=lambda: None,
        control=lambda action: True, is_own_page=lambda key: key == "its-key")
    assert page.client.get("/api/window", headers=own).json()["frameless"] is False
    assert page.client.post("/api/window", json={"action": "minimize"}, headers=own).status_code == 400


def test_the_bar_s_buttons_reach_the_window(page) -> None:
    asked, seen = [], []

    def control(action: str) -> bool:
        asked.append(action)
        if action == "maximize":
            shown.maximized = True
        return action != "close"

    shown = types.SimpleNamespace(frameless=True, maximized=False, frame_seen=lambda: seen.append(1),
                                  control=control, is_own_page=lambda key: key == "its-key")
    page.app.state.window = shown
    own = {**HEADERS, runtime.WINDOW_HEADER: "its-key"}
    # A browser tab on the same address has the token and not the window's key:
    # it draws no window bar, presses no button, and does not count as the page having asked.
    for tab in (HEADERS, {**HEADERS, runtime.WINDOW_HEADER: "guess"}):
        assert page.client.get("/api/window", headers=tab).json() == {"frameless": False, "maximized": False}
        refused = page.client.post("/api/window", json={"action": "close"}, headers=tab)
        assert (refused.status_code, refused.json()) == (400, {"error": "window_unavailable"})
    assert seen == [] and asked == []
    assert page.client.get("/api/window", headers=own).json() == {"frameless": True, "maximized": False}
    assert seen == [1], "the window is told the page draws the bar"
    done = page.client.post("/api/window", json={"action": "maximize"}, headers=own)
    assert done.json() == {"frameless": True, "maximized": True}
    assert page.client.post("/api/window", json={"action": "minimize"}, headers=own).status_code == 200
    # Not one of the four, and one the window could not do.
    for action in ("resize-top", "", "close"):
        refused = page.client.post("/api/window", json={"action": action}, headers=own)
        assert (refused.status_code, refused.json()) == (400, {"error": "window_unavailable"}), action
    assert asked == ["maximize", "minimize", "close"]


def test_the_background_switch_stays_in_place_while_the_panel_is_drawn_again():
    """A switch that is replaced as it is turned jumps, and the keyboard loses it."""
    js = (welcome.ASSETS / "panels" / "runtime.js").read_text(encoding="utf-8")
    assert js.count('.id = "runtime-background"') == 1
    made, draw = js.index('bgBox.id = "runtime-background"'), js.index("function background() {")
    assert made < draw, "made once, not at every draw"
    render = js[js.index("function render() {"):js.index("async function load() {")]
    assert "replaceChildren" not in render and "if (!bgCard.isConnected) root.append(bgCard);" in render
    # Disabled, it would let the focus go while it saves.
    assert "bgBox.disabled" not in js
