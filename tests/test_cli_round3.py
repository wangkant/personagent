"""Terminal and connector fixes from the third round of simulated users."""
from __future__ import annotations

import sys
from pathlib import Path

from persona_agent import setup_wizard as sw


def _not_checkout(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("AGENT_HOME", raising=False)
    monkeypatch.setattr(sw.homes, "is_checkout", lambda *a: False)
    monkeypatch.setattr(sw.homes, "default_home", lambda: tmp_path / "personagent")
    monkeypatch.setattr(sw.langs, "under_uvx", lambda: False)
    monkeypatch.setattr(sw.shutil, "which", lambda name: None)


def test_hints_name_the_launcher_that_started_the_process(monkeypatch, tmp_path: Path) -> None:
    _not_checkout(monkeypatch, tmp_path)
    scripts = tmp_path / "my venv" / "Scripts"
    scripts.mkdir(parents=True)
    (scripts / "personagent.exe").write_bytes(b"")
    monkeypatch.setattr(sys, "executable", str(scripts / "python.exe"))
    # Windows launchers report themselves without the extension.
    monkeypatch.setattr(sys, "argv", [str(scripts / "personagent"), "init"])
    launcher = sw.Launcher(python=sys.executable, home=tmp_path / "personagent")
    line = launcher.shown("doctor")[0]
    assert "-m persona_agent" not in line
    assert str(scripts / "personagent.exe") in line and line.endswith(" doctor")
    assert '"' in line, "a path with spaces is quoted"


def test_hints_keep_the_interpreter_form_without_a_launcher(monkeypatch, tmp_path: Path) -> None:
    _not_checkout(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "argv", ["-m", "init"])
    launcher = sw.Launcher(python="python", home=tmp_path / "personagent")
    assert launcher.shown("doctor") == ["python -m persona_agent doctor"]


def test_hints_say_the_bare_launcher_when_it_is_on_path(monkeypatch, tmp_path: Path) -> None:
    _not_checkout(monkeypatch, tmp_path)
    monkeypatch.setattr(sw.shutil, "which", lambda name: "/usr/bin/personagent")
    launcher = sw.Launcher(python="python", home=tmp_path / "personagent")
    assert launcher.shown("doctor") == ["personagent doctor"]


def test_key_env_help_says_the_value_is_saved_in_env(monkeypatch) -> None:
    monkeypatch.setenv("AGENT_LANG", "en")
    assert "save a copy of its value in .env" in " ".join(sw.init_parser("personagent init").format_help().split())


def test_a_misspelt_option_before_the_command_is_called_unknown(monkeypatch, capsys) -> None:
    import pytest

    from persona_agent import cli

    monkeypatch.setenv("AGENT_LANG", "en")
    with pytest.raises(SystemExit) as stop:
        cli.main(["--hme", "somewhere", "doctor"])
    assert stop.value.code == 2
    err = capsys.readouterr().err
    assert "unrecognized arguments: --hme" in err and "invalid choice" not in err, err
    assert cli._unknown_leading_option(["--home", "-weird-folder", "doctor"]) is None
    assert cli._unknown_leading_option(["doctor", "--jsn"]) is None


def test_help_and_version_typed_as_words_are_answered(monkeypatch, capsys) -> None:
    import pytest

    import persona_agent
    from persona_agent import cli

    monkeypatch.setenv("AGENT_LANG", "en")
    for words, starts in ((["help"], "usage: personagent [-h]"), (["help", "nonsense"], "usage: personagent [-h]"),
                          (["help", "doctor"], "usage: personagent doctor"),
                          (["version"], f"personagent {persona_agent.__version__}")):
        with pytest.raises(SystemExit) as stop:
            cli.main(words)
        out = capsys.readouterr().out
        assert stop.value.code == 0 and out.startswith(starts), (words, out)
    assert cli._plain_words(["doctor", "help"]) == ["doctor", "help"], "only as the first word"


def test_help_ends_with_where_to_read_on_and_where_to_report(monkeypatch, capsys) -> None:
    import pytest

    from persona_agent import cli

    monkeypatch.setenv("AGENT_LANG", "en")
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    out = capsys.readouterr().out
    assert "\n`personagent <command> --help` lists a command's options.\n" in out, out
    assert out.rstrip().splitlines()[-2:] == [
        "Troubleshooting: https://github.com/wangkant/personagent/blob/main/docs/guide.md#troubleshooting",
        "Problems, questions and ideas: https://github.com/wangkant/personagent/issues/new/choose"], out
    monkeypatch.setenv("AGENT_LANG", "zh")
    assert cli.pointers() == [
        "常见问题：https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md",
        f"反馈问题、提问或建议：{cli.FEEDBACK_URL}"]


def test_doctor_hints_spell_the_command_as_this_install_runs_it(monkeypatch, tmp_path: Path) -> None:
    from persona_agent import doctor

    _not_checkout(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AGENT_LANG", "en")
    monkeypatch.setattr(sw.langs, "under_uvx", lambda: True)
    page = {"remote": True, "host": "0.0.0.0", "port": 8090, "password": False, "hashed": False, "problems": []}
    assert doctor.chat_api_row({"enabled": False, "key": False}) == (
        "  -  ", "off (CHAT_API_ENABLED=false); `uvx personagent connect api` turns it on")
    assert doctor.tools_row({"servers": 0, "tools_on": 0, "running": False, "failing": []}) == (
        "  -  ", "none added; `uvx personagent tools add` adds a server")
    assert doctor.page_row(page) == (" FAIL", "listens on 0.0.0.0:8090 without a password, so it will not "
                                              "start; run `uvx personagent page password`")
    monkeypatch.setenv("AGENT_LANG", "zh")
    assert doctor.chat_api_row({"enabled": False, "key": False})[1] == (
        "未开启（CHAT_API_ENABLED=false）；`uvx personagent connect api` 可开启")
    assert doctor.tools_row({"servers": 0, "tools_on": 0, "running": False, "failing": []})[1] == (
        "尚未添加；可使用 `uvx personagent tools add` 添加服务器")
    assert doctor.page_row(page)[1] == "监听 0.0.0.0:8090 但没有密码，因此不会启动；请运行 `uvx personagent page password`"


def test_doctor_hints_write_the_home_without_the_account_name(monkeypatch, tmp_path: Path) -> None:
    """The table is pasted into public reports, and its header already writes the home with ~."""
    import os

    import pytest

    from persona_agent import cli, doctor

    _not_checkout(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AGENT_LANG", "en")
    monkeypatch.setattr(sw.langs, "under_uvx", lambda: True)
    for name in ("HOME", "USERPROFILE"):  # the account's folder, on either system
        monkeypatch.setenv(name, str(tmp_path))
    assert doctor._command("tools add") == "uvx personagent tools add", "the usual home is still not named"
    other = tmp_path / "my bot"
    other.mkdir()
    monkeypatch.setenv("AGENT_HOME", str(other))
    short = str(Path("~") / "my bot")
    page = {"remote": True, "host": "0.0.0.0", "port": 8090, "password": False, "hashed": False, "problems": []}
    rows = {"connect api": doctor.chat_api_row({"enabled": False, "key": False})[1],
            "tools add": doctor.tools_row({"servers": 0, "tools_on": 0, "running": False, "failing": []})[1],
            "page password": doctor.page_row(page)[1],
            "access": doctor.approvals_row({"platforms": ["telegram"], "waiting": {"telegram": 2}})[1],
            "init": doctor._command("init"), "doctor --fix": doctor._command("doctor --fix")}
    for sub, row in rows.items():
        assert f'`uvx personagent --home "{short}" {sub}`' in f"`{row}`" and str(tmp_path) not in row, row
    # The command as written finds the same folder: --home reads ~ itself, quoted or not.
    with pytest.raises(SystemExit):
        cli.main(["--home", short, "doctor", "--help"])
    assert os.environ["AGENT_HOME"] == str(other)


# --- connector endpoints ------------------------------------------------------

def _event(**changes) -> dict:
    import time

    event = {"platform": "mychat", "conversation_type": "dm", "sender_id": "u1",
             "message_id": "m1", "sent_at": int(time.time()), "text": "hi"}
    event.update(changes)
    return event


async def _post(path: str, *, client_host: str = "127.0.0.1", headers=None, **kw):
    import httpx

    from persona_agent import server

    transport = httpx.ASGITransport(app=server.app, client=(client_host, 1234))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8080") as client:
        if path.startswith("GET "):
            return await client.get(path[4:], headers=headers or {})
        return await client.post(path, headers=headers or {}, **kw)


async def test_a_forwarded_local_request_is_non_local_and_names_the_header(monkeypatch) -> None:
    from persona_agent import server

    monkeypatch.setattr(server, "agent", None)
    monkeypatch.setattr(server, "CONNECTOR_TOKEN", "")
    # uvicorn hands the app the X-Forwarded-For address as the peer.
    r = await _post("/v1/events", client_host="1.2.3.4", json=_event(),
                    headers={"x-forwarded-for": "1.2.3.4"})
    assert r.status_code == 403 and r.json()["code"] == "non_local_request", r.text
    assert "X-Forwarded-For" in r.json()["error"] and "1.2.3.4" not in r.json()["error"]
    r = await _post("/v1/events", json=_event(), headers={"origin": "http://evil.example"})
    assert "Origin header" in r.json()["error"] and "evil" not in r.json()["error"]
    r = await _post("/v1/events", client_host="1.2.3.4", json=_event())
    assert r.json()["code"] == "unauthenticated"


async def test_health_details_says_a_wrong_token_does_not_match(monkeypatch) -> None:
    from persona_agent import server

    monkeypatch.setattr(server, "CONNECTOR_TOKEN", "right-token")
    r = await _post("GET /health/details", headers={"x-personagent-token": "wrong"})
    assert r.status_code == 403 and r.json()["code"] == "forbidden"
    assert "does not match" in r.json()["error"]
    r = await _post("GET /health/details")
    assert "send the X-Personagent-Token header" in r.json()["error"]


async def test_event_refusals_name_their_reason(monkeypatch) -> None:
    import time

    from persona_agent import server

    monkeypatch.setattr(server, "agent", None)
    monkeypatch.setattr(server, "CONNECTOR_TOKEN", "")
    now = int(time.time())
    cases = {now * 1000: "looks like milliseconds", now - 25 * 3600: "in the past",
             "yesterday": "not a number", now + 3 * 86400: "in the future; check both clocks"}
    for sent_at, said in cases.items():
        r = await _post("/v1/events", json=_event(sent_at=sent_at))
        assert r.status_code == 403 and r.json()["code"] == "stale_event", r.text
        assert r.json()["error"].startswith("stale or invalid sent_at: ") and said in r.json()["error"], r.text
    r = await _post("/v1/events", json=_event(sent_at=now + 0.32))
    assert r.status_code == 200, "a fraction of a second is accepted, as documented"
    r = await _post("/v1/events", json=_event(platform="my:chat"))
    assert r.status_code == 400 and "platform must not contain ':'" in r.json()["error"], r.text
    r = await _post("/v1/events", content=b"")
    assert r.status_code == 400 and r.json()["error"].endswith("the body is empty"), r.text


def test_an_ack_with_an_unknown_status_is_warned_once(tmp_path, caplog) -> None:
    import logging

    from persona_agent import outbox

    box = outbox.Outbox(outbox.HandleStore(tmp_path / "handles.json"))
    caplog.set_level(logging.WARNING, logger="agent.outbox")
    for _ in range(2):
        box._handed["d1"] = type("D", (), {"connector_id": "c1", "items": [1], "delivery_id": "d1",
                                           "future": type("F", (), {"done": lambda self: False})(),
                                           "key": "k", "handle": {}})()
        box._resolve = lambda d, status, sent: None
        box.ack("c1", {"delivery_id": "d1", "status": "success"})
    said = [r.getMessage() for r in caplog.records if "unknown status" in r.getMessage()]
    assert len(said) == 1 and "sent" in said[0], said


def test_french_help_puts_a_space_before_argparse_colons(monkeypatch, capsys) -> None:
    import argparse

    import pytest

    from persona_agent import doctor, langs

    monkeypatch.setenv("AGENT_LANG", "fr")
    langs._terminal_lang.clear()
    monkeypatch.setattr(argparse, "_", langs.term)
    with pytest.raises(SystemExit):
        doctor.main(["--help"], prog="personagent doctor")
    langs._terminal_lang.clear()
    assert "\noptions :" in capsys.readouterr().out
