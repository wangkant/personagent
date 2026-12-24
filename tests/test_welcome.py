"""First-run setup, browser chat boundary, and scoped platform connections."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import signal
import sys
import time
import types

from fastapi.testclient import TestClient
import httpx
import pytest

from helpers import check, page_words
from persona_agent import astrbot_install as installer
from persona_agent import charcard
from persona_agent import connections as conn
from persona_agent.direct import base as direct_base
from persona_agent import services as svc
from persona_agent import setup_wizard as sw
from persona_agent import pagechat, welcome
from persona_agent.panels import settings


TOKEN = "test-local-capability"
REAL_ASYNC_CLIENT = httpx.AsyncClient
HEADERS = {welcome.TOKEN_HEADER: TOKEN}


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    value = welcome.Workspace(tmp_path)
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: sw.Probe("http://127.0.0.1", 200, ""))
    monkeypatch.setattr(settings, "_vision_works", lambda model, base, key: True)
    yield value
    value.close()


@pytest.fixture
def client(workspace):
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as value:
        yield value


def save(client, **parts):
    return client.post("/api/settings", headers=HEADERS, json=parts)


def apps(workspace):
    """The connected platforms of the state and how each stands."""
    return {app["id"]: app["status"] for app in workspace.summary()["apps"]}


def test_page_requires_no_key_but_every_api_requires_the_capability(client):
    assert client.get("/").status_code == 200
    assert client.get("/assets/js/app.js").status_code == 200
    assert client.get("/assets/.env").status_code == 404
    assert client.get("/api/state").status_code == 403
    response = client.get("/api/state", headers=HEADERS)
    assert response.status_code == 200 and response.json()["status"] == "setup"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_the_page_is_served_its_own_script_and_sheets_and_no_other_file(client):
    for path in welcome.ASSETS.rglob("*"):
        if path.suffix in (".js", ".css"):
            response = client.get(f"/assets/{path.relative_to(welcome.ASSETS).as_posix()}")
            assert response.status_code == 200 and response.headers["cache-control"] == "no-store", path
            assert response.headers["content-type"].startswith(("text/javascript", "text/css")), path
    for name in ("app.js", "css/base.css.bak", "..%2Fbase.css", "index.html", "signin.html", "js", "js/views/chats.py",
                 "js/..%2F..%2F..%2Fwelcome.py", "%2E%2E/welcome/css/base.css"):
        assert client.get(f"/assets/{name}").status_code == 404, name


@pytest.mark.parametrize("extra", [
    {"Origin": "https://other.example"}, {"Host": "other.example"},
    {"X-Forwarded-Host": "localhost"}, {"Forwarded": "for=127.0.0.1"},
])
def test_browser_boundary_rejects_foreign_origins_and_proxy_headers(client, extra):
    assert client.get("/api/state", headers={**HEADERS, **extra}).status_code == 403


def test_one_key_is_enough_and_state_does_not_leak_it(client, workspace):
    key = "sk-local-secret-123456789"
    response = save(client, model={"key": key}, character={"lang": "zh"})
    assert response.status_code == 200
    assert response.json()["state"]["status"] == "starting"
    assert key not in response.text
    values = workspace.config()
    assert values["LLM_BASE_URL"] == "https://openrouter.ai/api/v1"
    assert values["PERSONA_NAME"] == "小夏"
    assert values["CONNECTOR_TOKEN"]
    assert (workspace.home / "persona.txt").is_file()
    assert key not in client.get("/api/state", headers=HEADERS).text
    assert client.post("/api/key", headers=HEADERS, json={}).json() == {"apiKey": key}


def test_invalid_key_does_not_replace_a_working_configuration(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "old-key", "LLM_BASE_URL": "https://api.deepseek.com"})
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: sw.Probe("url", 401, "echoed-sensitive-key"))
    response = save(client, model={"key": "new-key"})
    assert response.status_code == 400 and response.json() == {"error": "key_rejected", "field": "model.key"}
    assert "echoed-sensitive-key" not in response.text
    assert workspace.config()["LLM_API_KEY"] == "old-key"


def test_custom_persona_and_unrelated_settings_survive_editing(client, workspace):
    sw.write_env(workspace.env, {"LLM_API_KEY": "old-key", "LLM_BASE_URL": "https://api.deepseek.com",
                                 "ADMIN_IDS": "qq:7", "PERSONA_NAME": "Mira"})
    persona = workspace.home / "persona.txt"
    persona.write_text("My own character", encoding="utf-8")
    response = save(client, character={"key": "custom", "name": "Mira"}, speaks={"joins": 7})
    assert response.status_code == 200
    assert persona.read_text(encoding="utf-8") == "My own character"
    assert workspace.config()["ADMIN_IDS"] == "qq:7"
    assert not (workspace.home / "persona.txt.bak").exists()


def test_a_chosen_personality_keeps_a_copy_of_the_persona_someone_wrote(client, workspace):
    sw.write_env(workspace.env, {"LLM_API_KEY": "old-key", "LLM_BASE_URL": "https://api.deepseek.com",
                                 "PERSONA_NAME": "Mira"})
    persona = workspace.home / "persona.txt"
    persona.write_text("My own character", encoding="utf-8")
    kept = workspace.home / "persona.txt.bak"
    # The name stays unless another one is given.
    response = save(client, character={"key": "dry-wit"})
    assert response.status_code == 200 and workspace.config()["PERSONA_NAME"] == "Mira"
    assert kept.read_text(encoding="utf-8") == "My own character"
    assert persona.read_text(encoding="utf-8") != "My own character"
    # A shipped persona is not worth a copy: the one someone wrote stays in the .bak.
    save(client, character={"key": "bookworm", "name": "Mira"})
    assert kept.read_text(encoding="utf-8") == "My own character"
    # A second persona someone wrote takes the .bak; the first keeps its dated copy.
    persona.write_text("My second character", encoding="utf-8")
    save(client, character={"key": "dry-wit", "name": "Mira"})
    assert kept.read_text(encoding="utf-8") == "My second character"
    copies = sorted(p.read_text(encoding="utf-8") for p in workspace.home.glob("persona.txt.*.bak"))
    assert copies == ["My own character", "My second character"]


@pytest.mark.parametrize("key", ["密钥 sk-abc", "sk-abc def"])
def test_a_key_pasted_with_other_words_is_turned_down_as_a_key(client, workspace, key):
    response = save(client, model={"key": key})
    # Its own message: not a key the service refused, but text around the key.
    assert response.status_code == 400 and response.json()["error"] == "key_malformed"
    assert not workspace.config().get("LLM_API_KEY")


def test_a_blank_name_is_asked_for_by_name(client, workspace):
    response = save(client, model={"key": "k"}, character={"name": "   "})
    assert response.status_code == 400 and response.json() == {"error": "name_required", "field": "character.name"}
    assert not workspace.config().get("LLM_API_KEY")


def test_one_word_says_how_the_character_stands(client, workspace, monkeypatch):
    def status():
        return client.get("/api/state", headers=HEADERS).json()["status"]
    assert status() == "setup"
    sw.write_env(workspace.env, {"LLM_API_KEY": "k"})
    assert status() == "starting"
    workspace.job = {**workspace.job, "state": "error", "error": "agent_failed"}
    assert status() == "stopped"
    up = []
    monkeypatch.setattr(workspace.services, "running", lambda name: name in up)
    up.append("agent")
    workspace.services.starting.add("agent")
    assert status() == "starting"
    workspace.services.starting.clear()
    monkeypatch.setattr(workspace, "_activity_call", _nothing)
    assert status() == "running"
    # The switch of an earlier version pauses it too.
    sw.write_env(workspace.env, {"AGENT_ENABLED": "false"})
    assert status() == "paused"


async def _nothing(*args, **kwargs):
    return None


def test_a_pause_holds_until_start_also_over_a_restart_of_the_app(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k", "AGENT_ENABLED": "false"})
    done = []
    monkeypatch.setattr(workspace.services, "close", lambda: done.append("close"))
    monkeypatch.setattr(workspace.services, "start_agent", lambda: done.append("agent"))
    monkeypatch.setattr(workspace.services, "start_direct", lambda: done.append("direct"))
    assert client.post("/api/stop", headers=HEADERS, json={}).json()["status"] == "paused"
    assert done == ["close"]
    later = welcome.Workspace(workspace.home)
    assert later.held and later.paused()
    later.close()
    # While paused nothing starts: not for a message, a saved setting or an app that goes.
    refused = client.post("/api/chat", headers=HEADERS, json={"text": "hi"})
    assert (refused.status_code, refused.json()) == (400, {"error": "paused"})
    workspace._restart_agent()
    monkeypatch.setattr(workspace, "_disconnect_direct", lambda spec: None)
    workspace.start_job("disconnect", "telegram")
    workspace._future.result(10)
    assert workspace.job["state"] == "ready" and "agent" not in done
    with pytest.raises(ValueError, match="paused"):
        workspace.start_job("start")
    answer = client.post("/api/start", headers=HEADERS, json={}).json()
    workspace._future.result(10)
    assert answer["status"] in ("starting", "running") and answer["job"]["action"] == "start"
    assert done[-2:] == ["agent", "direct"] and not workspace.paused()
    assert workspace.config()["AGENT_ENABLED"] == "true"
    assert welcome.app_settings(workspace.home / "runtime" / "desktop")["held"] is False


def test_a_refused_app_keeps_the_pause_and_a_connected_one_ends_it(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k"})
    monkeypatch.setattr(workspace.services, "close", lambda: None)
    started = []
    monkeypatch.setattr(workspace.services, "start_agent", lambda: started.append("agent"))
    monkeypatch.setattr(workspace.services, "restart_direct", lambda between=None: started.append("direct"))
    monkeypatch.setattr(workspace, "_await_direct", lambda spec: None)
    workspace.stop()

    def refuse(home, spec, values):
        raise RuntimeError("token_rejected")
    monkeypatch.setattr(welcome.direct_setup, "check", refuse)
    workspace.start_job("connect", "telegram", {"telegram_token": "1:x"})
    workspace._future.result(10)
    first = workspace.job
    assert (first["error"], first["ended"] > 0, started, workspace.paused()) == ("token_rejected", True, [], True)
    monkeypatch.setattr(welcome.direct_setup, "check", lambda home, spec, values: values)
    workspace.start_job("connect", "telegram", {"telegram_token": "1:x"})
    workspace._future.result(10)
    assert workspace.job["state"] == "ready" and workspace.job["id"] == first["id"] + 1
    assert started == ["agent", "direct"] and not workspace.paused()


def test_the_persona_is_shown_as_the_agent_reads_it_and_edits_become_its_own(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "PERSONA_NAME": "Mira", "AGENT_LANG": "en"})
    persona = workspace.home / "persona.txt"
    # No persona.txt yet: the agent fills in the bundled template, and so does the page.
    assert "Mira" in client.get("/api/persona", headers=HEADERS).json()["text"]
    assert not persona.exists()
    restarts = []
    monkeypatch.setattr(workspace, "_restart_agent", lambda: restarts.append(True))
    state = save(client, character={"persona": "  Your name is Mira. You only talk about tea.\r\n"}).json()["state"]
    assert persona.read_text(encoding="utf-8") == "Your name is Mira. You only talk about tea.\n"
    assert state["character"] == "custom" and restarts == [True]
    assert client.get("/api/persona", headers=HEADERS).json()["text"] == "Your name is Mira. You only talk about tea."
    for bad in ("   ", "x" * (charcard.PERSONA_LIMIT + 1)):
        response = save(client, character={"persona": bad})
        assert response.status_code == 400 and response.json()["error"] == "invalid_persona"
    assert "tea" in persona.read_text(encoding="utf-8") and restarts == [True]


def test_a_saved_persona_restarts_only_an_agent_that_was_running(workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key"})
    running, calls = {"agent": True}, []
    monkeypatch.setattr(workspace.services, "running", lambda name: running.get(name, False))
    monkeypatch.setattr(workspace.services, "stop", lambda name: calls.append(("stop", name)))
    monkeypatch.setattr(workspace.services, "start_agent", lambda: calls.append(("start", "agent")))
    assert workspace.settings.save({"character": {"persona": "First"}})["restarted"]
    assert calls == [("stop", "agent"), ("start", "agent")]
    running["agent"], calls[:] = False, []
    assert not workspace.settings.save({"character": {"persona": "Second"}})["restarted"]
    assert calls == [("stop", "agent")]
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "Second\n"


FAN_MADE = ("chatgpt", "deepseek", "claude")


@pytest.fixture
def figures(monkeypatch, tmp_path_factory):
    """Figures for the fan-made characters, never the package's own folder."""
    from PIL import Image

    folder = tmp_path_factory.mktemp("figures")
    for key in FAN_MADE:
        (folder / key).mkdir()
        Image.new("RGBA", (4, 6)).save(folder / key / "rest.webp")
    Image.new("RGBA", (5, 3)).save(folder / "claude" / "peek.webp")
    monkeypatch.setattr(sw, "FIGURES", folder)
    return folder


def test_the_catalog_names_each_character_its_figure_and_its_ink(workspace, figures):
    (figures / "deepseek" / "rest.webp").unlink()
    # The figures are read as the page starts.
    client = TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace), base_url="http://127.0.0.1")
    characters = {c["id"]: c for c in client.get("/api/catalog", headers=HEADERS).json()["characters"]}
    assert list(characters) == list(sw.PERSONA_KEYS)
    assert characters["claude"]["defaultNames"]["en"] == "Claude-chan"
    assert characters["claude"]["defaultNames"]["zh"] == "Claude娘"
    assert characters["claude"]["figure"] == {"peek": [5, 3], "rest": [4, 6]}
    assert (characters["claude"]["ink"], characters["claude"]["weight"]) == ("#B93A12", 460)
    assert characters["deepseek"]["defaultNames"]["ja"] == "DeepSeekちゃん" and characters["deepseek"]["figure"] is None
    assert characters["gamer"]["defaultNames"] is None and characters["gamer"]["figure"] is None


def test_figures_are_served_and_nothing_beside_them(client):
    response = client.get("/assets/figures/claude/rest.webp")
    assert response.status_code == 200 and response.content == (sw.FIGURES / "claude" / "rest.webp").read_bytes()
    assert response.headers["content-type"] == "image/webp"
    assert response.headers["cache-control"] == "max-age=86400"
    for name in ("claude/none.webp", "claude", "LICENSE.md", "..%2Fcharacters%2Fclaude.webp", "%2E%2E%2Fwelcome.py"):
        assert client.get(f"/assets/figures/{name}").status_code == 404, name


def test_choosing_a_character_sets_its_figure_and_editing_keeps_it(client, workspace, figures, monkeypatch):
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    state = save(client, model={"key": "k"}, character={"key": "claude", "lang": "en"}).json()["state"]
    assert workspace.config()["PERSONA_AVATAR"] == "claude"
    assert (state["avatar"], state["character"], state["name"]) == ("claude", "claude", "Claude-chan")
    state = save(client, character={"persona": "Your name is Claude-chan. Tea only."}).json()["state"]
    assert (state["avatar"], state["character"]) == ("claude", "custom")
    state = save(client, character={"name": "Claude"}).json()["state"]
    assert workspace.config()["PERSONA_AVATAR"] == "claude" and state["avatar"] == "claude"
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "Your name is Claude. Tea only.\n"
    state = save(client, character={"key": "gamer", "name": "Mira"}).json()["state"]
    assert workspace.config()["PERSONA_AVATAR"] == "" and state["avatar"] == ""
    state = save(client, character={"key": "deepseek"}).json()["state"]
    assert (state["avatar"], state["name"]) == ("deepseek", "Mira")


def test_a_written_character_takes_a_figure_without_losing_its_persona(client, workspace, figures, monkeypatch):
    restarts = []
    monkeypatch.setattr(workspace, "_restart_agent", lambda: restarts.append(True))
    save(client, model={"key": "k"}, character={"key": "claude", "lang": "en"})
    save(client, character={"persona": "My own words."})
    restarts.clear()
    state = save(client, character={"key": "custom", "avatar": "deepseek"}).json()["state"]
    assert (state["avatar"], state["character"], restarts) == ("deepseek", "custom", [])
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "My own words.\n"
    assert save(client, character={"avatar": ""}).json()["state"]["avatar"] == ""
    for bad in ("../claude", "gamer", "own"):
        response = save(client, character={"avatar": bad})
        assert response.json() == {"error": "invalid_character", "field": "character.avatar"}, bad


PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\0" * 32


def test_a_picture_of_ones_own_is_kept_checked_served_and_removed(client, workspace, figures,
                                                                  monkeypatch):
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    save(client, model={"key": "k"}, character={"key": "claude", "lang": "en"})
    assert client.get("/api/avatar", headers=HEADERS).status_code == 404
    assert client.post("/api/avatar", content=PNG).status_code == 403
    state = client.post("/api/avatar", headers=HEADERS, content=PNG).json()
    assert state["avatar"] == "own" and state["ownAvatar"]
    assert workspace.config()["PERSONA_AVATAR"] == "own"
    response = client.get("/api/avatar", headers=HEADERS)
    assert response.content == PNG and response.headers["content-type"] == "image/png"
    assert client.get("/api/avatar").status_code == 403
    # A JPEG replaces it: one file, never two.
    client.post("/api/avatar", headers=HEADERS, content=JPEG)
    assert sorted(p.name for p in workspace.home.glob("avatar.*")) == ["avatar.jpg"]
    assert client.get("/api/avatar", headers=HEADERS).headers["content-type"] == "image/jpeg"
    for data, error in ((b"just text, named .png", "avatar_type"), (b"GIF89a" + b"\0" * 8, "avatar_type"),
                        (PNG + b"\0" * sw.MAX_OWN_AVATAR, "avatar_too_large")):
        response = client.post("/api/avatar", headers=HEADERS, content=data)
        assert response.status_code == 400 and response.json()["error"] == error
    assert sorted(p.name for p in workspace.home.glob("avatar.*")) == ["avatar.jpg"]
    state = save(client, character={"key": "bookworm", "name": "Claude-chan"}).json()["state"]
    assert state["avatar"] == "own"
    save(client, character={"key": "claude"})
    state = client.post("/api/avatar/remove", headers=HEADERS, json={}).json()
    assert state["avatar"] == "claude" and state["ownAvatar"] == ""
    assert not list(workspace.home.glob("avatar.*"))
    assert client.get("/api/avatar", headers=HEADERS).status_code == 404
    # A setting left pointing at a deleted picture shows the figure instead.
    sw.write_env(workspace.env, {"PERSONA_AVATAR": "own"})
    assert workspace.summary()["avatar"] == "claude"


def test_state_shows_the_figure_of_an_unedited_shipped_character(workspace, figures):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k", "AGENT_LANG": "en"})
    assert workspace.summary()["avatar"] == ""
    sw.write_persona(workspace.home, "chatgpt", name="ChatGPT", lang="en")
    assert workspace.summary()["avatar"] == "chatgpt"
    sw.write_env(workspace.env, {"PERSONA_AVATAR": "claude"})
    assert workspace.summary()["avatar"] == "claude"
    sw.write_env(workspace.env, {"PERSONA_AVATAR": "../claude"})
    assert workspace.summary()["avatar"] == "chatgpt"
    (figures / "chatgpt" / "rest.webp").unlink()
    assert workspace.summary()["avatar"] == ""
    sw.write_env(workspace.env, {"PERSONA_AVATAR": ""})
    sw.write_persona(workspace.home, "gamer", name="Mira", lang="en")
    assert workspace.summary()["avatar"] == ""


def test_unknown_provider_or_insecure_remote_url_is_rejected(client):
    for fields, error, field in (({"provider": "unknown"}, "invalid_provider", "provider"),
                                 ({"baseUrl": "http://remote.example/v1"}, "https_required", "baseUrl"),
                                 ({"baseUrl": "https://user:password@remote.example/v1"}, "invalid_url", "baseUrl")):
        response = save(client, model={"key": "test", **fields})
        assert response.status_code == 400 and response.json() == {"error": error, "field": f"model.{field}"}


def test_changing_the_api_endpoint_never_sends_the_saved_key(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "old-key", "LLM_BASE_URL": "https://api.deepseek.com"})
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: pytest.fail("must not send a saved key to a new endpoint"))
    response = save(client, model={"baseUrl": "https://new.example/v1"})
    # Said as such: the saved key stays with the address it was saved for.
    assert response.status_code == 400 and response.json()["error"] == "key_again"


def test_large_and_malformed_posts_are_rejected(client):
    assert client.post("/api/chat", headers=HEADERS, content="x" * (welcome.MAX_BODY + 1)).status_code == 413
    # Notes come with the settings: room for them, and no more.
    assert client.post("/api/settings", headers=HEADERS, content="x" * (settings.MAX_REQUEST + 1)).status_code == 413
    assert client.post("/api/settings", headers=HEADERS, content="[]").status_code == 400
    assert client.post("/api/settings", headers=HEADERS, content="{").status_code == 400


def _managed(workspace, monkeypatch, template=None):
    """A managed AstrBot that is already installed, with a fixed template."""
    data = welcome.AstrBotInstallation(workspace.home).root / "data"
    data.mkdir(parents=True)
    sw._write_json(data / "cmd_config.json", {"platform": []})
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "existing-token"})
    monkeypatch.setattr(welcome, "install_astrbot", lambda home, **kw: data)
    monkeypatch.setattr(conn, "astrbot_template", lambda installation, kind: dict(template or {}))
    return data


def test_connecting_requires_valid_fields_before_any_work(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key"})
    jobs = []
    monkeypatch.setattr(workspace, "_job", lambda *args: jobs.append(args))
    url = "/api/platforms/connect"
    telegram = {"platform": "telegram", "values": {"telegram_token": "bot:token"}}
    for payload, error in (({"platform": "nowhere"}, "invalid_platform"),
                           ({"platform": "telegram", "values": {}}, "field_required"),
                           ({"platform": "mattermost", "values": {"mattermost_url": "ftp://x",
                                                                 "mattermost_bot_token": "t"}},
                            "invalid_field")):
        response = client.post(url, headers=HEADERS, json=payload)
        assert response.status_code == 400 and response.json()["error"] == error
    assert response.json()["field"] == "mattermost_url"
    assert jobs == []
    response = client.post(url, headers=HEADERS, json=telegram)
    assert response.status_code == 200 and response.json()["job"]["platform"] == "telegram"
    workspace._future.result(timeout=5)
    assert jobs == [("connect", conn.platform("telegram"), {"telegram_token": "bot:token"})]
    assert client.post(url, headers=HEADERS, json={"platform": "weixin_oc"}).status_code == 200
    workspace._future.result(timeout=5)
    assert jobs[-1] == ("scan", conn.platform("weixin_oc"))
    # QQ scans unless the page says the values were pasted; WeChat has nothing to paste.
    assert client.post(url, headers=HEADERS, json={"platform": "qq_official"}).status_code == 200
    workspace._future.result(timeout=5)
    assert jobs[-1] == ("scan", conn.platform("qq_official"))
    pasted = {"platform": "qq_official", "mode": "paste", "values": {"appid": "102", "secret": "s"}}
    assert client.post(url, headers=HEADERS, json=pasted).status_code == 200
    workspace._future.result(timeout=5)
    assert jobs[-1] == ("connect", conn.platform("qq_official"), {"appid": "102", "secret": "s"})
    response = client.post(url, headers=HEADERS, json={"platform": "weixin_oc", "mode": "paste"})
    assert response.status_code == 400 and response.json()["error"] == "invalid_platform"


def test_setting_a_platform_up_again_shows_what_is_saved_and_keeps_a_blank_secret(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key"})
    direct_base.save_credentials(workspace.home, "zulip", {
        "zulip_site": "https://chat.example.org", "zulip_email": "bot@example.org", "zulip_api_key": "zulip-secret"})
    answer = client.get("/api/platforms/values?platform=zulip", headers=HEADERS)
    assert answer.json() == {"values": {"zulip_site": "https://chat.example.org", "zulip_email": "bot@example.org"},
                             "secrets": ["zulip_api_key"]}
    assert client.get("/api/platforms/values?platform=kook", headers=HEADERS).json() == {"values": {}, "secrets": []}
    jobs = []
    monkeypatch.setattr(workspace, "_job", lambda *args: jobs.append(args[2]))

    def again(**values):
        response = client.post("/api/platforms/connect", headers=HEADERS, json={"platform": "zulip", "values": values})
        if response.status_code == 200:
            workspace._future.result(timeout=5)
        return response
    again(zulip_site="https://chat.example.org/", zulip_email="other@example.org", zulip_api_key="")
    assert jobs[-1]["zulip_api_key"] == "zulip-secret" and jobs[-1]["zulip_email"] == "other@example.org"
    # Never to another address, and not where it was taken away.
    for values in ({"zulip_site": "https://elsewhere.example.org", "zulip_api_key": ""},
                   {"zulip_site": "https://chat.example.org", "zulip_api_key": None}):
        response = again(zulip_email="bot@example.org", **values)
        assert response.json() == {"error": "field_required", "field": "zulip_api_key"}, response.text


def test_a_wechat_scan_stores_the_token_where_the_page_never_returns_it(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    # A WeChat bot connected through AstrBot before is handed over, not polled twice.
    conn.save_entry(data, {"id": "weixin_oc", "type": "weixin_oc", "enable": True})
    from persona_agent.direct import weixin

    async def login(client, show, ask):
        show("https://scan.example/q", 300)
        assert workspace.job["stage"] == "scan"
        assert workspace.job["qrImage"].startswith("data:image/png;base64,")
        return {"weixin_oc_token": "wx-private-token", "weixin_oc_account_id": "b@im.bot"}
    monkeypatch.setattr(weixin, "login", login)
    workspace.job = {"state": "working", "stage": "prepare", "platform": "weixin_oc"}
    workspace._scan_direct(conn.platform("weixin_oc"))
    assert direct_base.load_credentials(workspace.home)["weixin_oc"]["weixin_oc_token"] == "wx-private-token"
    assert conn.connected(data) == []
    summary = workspace.summary()
    assert apps(workspace) == {"weixin_oc": "paused"}
    assert "wx-private-token" not in json.dumps(summary)


def test_a_qq_scan_keeps_the_bound_bot_and_hands_it_over_from_astrbot(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    conn.save_entry(data, {"id": "qq_official", "type": "qq_official", "enable": True})
    from persona_agent.direct import qq

    async def bind(client, show):
        show("https://q.qq.com/qqbot/openclaw/connect.html?task_id=t1&_wv=2", 300)
        assert workspace.job["stage"] == "scan" and workspace.job["qrImage"].startswith("data:image/png")
        return {"appid": "102", "secret": "qq-private-secret"}
    monkeypatch.setattr(qq, "bind", bind)
    workspace.job = {"state": "working", "stage": "prepare", "platform": "qq_official"}
    workspace._scan_direct(conn.platform("qq_official"))
    assert direct_base.load_credentials(workspace.home)["qq_official"] == {
        "appid": "102", "secret": "qq-private-secret"}
    assert conn.connected(data) == []
    assert "qq-private-secret" not in json.dumps(workspace.summary())

    async def refused(client, show):
        raise qq.BindFailed("expired")
    monkeypatch.setattr(qq, "bind", refused)
    with pytest.raises(RuntimeError, match="scan_failed"):
        workspace._scan_direct(conn.platform("qq_official"))


def test_a_failed_scan_saves_nothing(workspace, monkeypatch):
    from persona_agent.direct import weixin

    async def login(client, show, ask):
        raise weixin.LoginFailed("expired")
    monkeypatch.setattr(weixin, "login", login)
    with pytest.raises(RuntimeError, match="scan_failed"):
        workspace._scan_direct(conn.platform("weixin_oc"))
    assert direct_base.load_credentials(workspace.home) == {}


class FakeDirect:
    def __init__(self, refusal=None):
        self.refusal = refusal

    async def check(self):
        if self.refusal:
            raise self.refusal
        return "bot"

    async def close(self):
        pass


def _direct_job(workspace, monkeypatch, platform, states):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key"})
    monkeypatch.setattr(welcome.direct, "platform_for", lambda kind, values, home: platform)
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    monkeypatch.setattr(workspace.services, "restart_direct",
                        lambda between=None: between() if between else None)
    monkeypatch.setattr(workspace.services, "running", lambda name: name == "direct")
    monkeypatch.setattr(direct_base, "read_status", lambda home: next(states))
    monkeypatch.setattr(welcome.time, "sleep", lambda s: None)


def test_a_direct_platform_is_checked_then_kept_once_it_connects(workspace, monkeypatch):
    states = iter([{}, {"telegram": {"state": "connecting"}}, {"telegram": {"state": "connected"}}]
                  + [{"telegram": {"state": "connected"}}] * 5)
    _direct_job(workspace, monkeypatch, FakeDirect(), states)
    workspace.start_job("connect", "telegram", {"telegram_token": "123:abc"})
    workspace._future.result(timeout=5)
    assert workspace.job["state"] == "ready", workspace.job
    assert direct_base.load_credentials(workspace.home) == {"telegram": {"telegram_token": "123:abc"}}
    assert apps(workspace) == {"telegram": "running"}


def test_a_direct_platform_refused_up_front_is_never_stored(workspace, monkeypatch):
    _direct_job(workspace, monkeypatch, FakeDirect(direct_base.Refused("token_rejected")), iter([]))
    started = []
    monkeypatch.setattr(workspace.services, "start_agent", lambda: started.append(workspace.job["error"]))
    workspace.start_job("connect", "telegram", {"telegram_token": "123:abc"})
    workspace._future.result(timeout=5)
    assert (workspace.job["error"], workspace.job["field"]) == ("token_rejected", "telegram_token")
    assert started == ["token_rejected"]       # not by a job of its own, which would hide the reason
    assert direct_base.load_credentials(workspace.home) == {}


def test_a_direct_platform_refused_after_login_is_rolled_back_with_its_reason(workspace, monkeypatch):
    states = iter([{"discord": {"state": "refused", "detail": "message_content_intent_off"}}] * 3)
    _direct_job(workspace, monkeypatch, FakeDirect(), states)
    workspace.start_job("connect", "discord", {"discord_token": "tok"})
    workspace._future.result(timeout=5)
    assert workspace.job["error"] == "message_content_intent_off"
    assert direct_base.load_credentials(workspace.home) == {}


def test_an_unreachable_platform_is_reported_as_a_network_problem(workspace, monkeypatch):
    _direct_job(workspace, monkeypatch, FakeDirect(ConnectionError("getMe: ConnectTimeout")), iter([]))
    workspace.start_job("connect", "telegram", {"telegram_token": "123:abc"})
    workspace._future.result(timeout=5)
    assert workspace.job["error"] == "network_failed"


# The values the page sends, and one refusal each platform names.
NEW_DIRECT = {
    "matrix": ({"matrix_token": "syt_x", "matrix_owner": "@me:example.org"}, "owner_invalid"),
    "irc": ({"irc_nick": "NovaBot", "irc_channels": "#nova"}, "nick_in_use"),
    "zulip": ({"zulip_site": "https://z.example.org", "zulip_email": "bot@z.example.org",
               "zulip_api_key": "k"}, "not_a_bot"),
    "vk": ({"vk_token": "vk1.a.x"}, "long_poll_off"),
    "stoat": ({"stoat_token": "t"}, "insecure_address"),
}


@pytest.mark.parametrize("kind", sorted(NEW_DIRECT))
def test_each_new_paste_platform_is_checked_kept_and_refused_by_name(workspace, monkeypatch, kind):
    values, refusal = NEW_DIRECT[kind]
    built = []
    _direct_job(workspace, monkeypatch, FakeDirect(), iter([{kind: {"state": "connected"}}] * 5))
    monkeypatch.setattr(welcome.direct, "platform_for",
                        lambda k, v, home: built.append((k, v)) or FakeDirect())
    workspace.start_job("connect", kind, values)
    workspace._future.result(timeout=5)
    assert workspace.job["state"] == "ready", workspace.job
    stored = direct_base.load_credentials(workspace.home)[kind]
    assert built == [(kind, stored)] and values.items() <= stored.items()
    assert list(apps(workspace)) == [kind]

    workspace._disconnect_direct(conn.platform(kind))
    assert refusal in welcome.NAMED_REFUSALS
    monkeypatch.setattr(welcome.direct, "platform_for",
                        lambda k, v, home: FakeDirect(direct_base.Refused(refusal)))
    workspace.start_job("connect", kind, values)
    workspace._future.result(timeout=5)
    assert workspace.job["error"] == refusal
    assert direct_base.load_credentials(workspace.home) == {}


def test_twitch_signs_in_by_link_then_checks_the_tokens_before_keeping_them(workspace, monkeypatch):
    from persona_agent.direct import twitch

    asked = {}

    async def login(client, show, values):
        asked.update(values)
        show("https://www.twitch.tv/activate?public=true&device-code=ABCDEFGH", 300)
        assert workspace.job["stage"] == "scan" and workspace.job["qrUrl"].endswith("ABCDEFGH")
        assert 290 < workspace.job["expires"] - time.time() <= 300
        assert workspace.job["qrImage"].startswith("data:image/png;base64,")
        return {**values, "twitch_access_token": "twitch-private-access",
                "twitch_refresh_token": "twitch-private-refresh"}
    monkeypatch.setattr(twitch, "login", login)
    checked = []
    _direct_job(workspace, monkeypatch, FakeDirect(), iter([{"twitch": {"state": "connected"}}] * 5))
    monkeypatch.setattr(welcome.direct, "platform_for",
                        lambda k, v, home: checked.append(dict(v)) or FakeDirect())
    form = {"twitch_client_id": "client", "twitch_channels": "nova, friend"}
    workspace.start_job("connect", "twitch", form)
    workspace._future.result(timeout=5)
    assert workspace.job["state"] == "ready", workspace.job
    assert asked == form
    stored = direct_base.load_credentials(workspace.home)["twitch"]
    assert checked == [stored] and stored["twitch_access_token"] == "twitch-private-access"
    assert "twitch-private" not in json.dumps(workspace.summary())

    # Refused after the sign-in: nothing kept, the code named.
    workspace._disconnect_direct(conn.platform("twitch"))
    monkeypatch.setattr(welcome.direct, "platform_for",
                        lambda k, v, home: FakeDirect(direct_base.Refused("channel_not_found")))
    workspace.start_job("connect", "twitch", form)
    workspace._future.result(timeout=5)
    assert (workspace.job["error"], workspace.job["field"]) == ("channel_not_found", "twitch_channels")
    assert direct_base.load_credentials(workspace.home) == {}

    # The login itself: a refused app or a denied login is named; any other end is a failed sign-in.
    for code, error in (("app_rejected", "app_rejected"), ("login_denied", "login_denied"),
                        ("rejected", "scan_failed")):
        async def failed(client, show, values, code=code):
            raise twitch.LoginFailed(code)
        monkeypatch.setattr(twitch, "login", failed)
        workspace.start_job("connect", "twitch", form)
        workspace._future.result(timeout=5)
        assert workspace.job["error"] == error
        assert direct_base.load_credentials(workspace.home) == {}


def test_each_platform_keeps_astrbot_defaults_and_opens_only_itself(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch,
                    {"id": "telegram", "type": "telegram", "enable": True, "telegram_token": "",
                     "start_message": "Hello, I'm AstrBot!", "telegram_command_register": True,
                     "telegram_polling_restart_delay": 5.0})
    workspace._connect(conn.platform("telegram"), {"telegram_token": "bot:token"})
    monkeypatch.setattr(conn, "astrbot_template", lambda installation, kind: {})
    workspace._connect(conn.platform("discord"), {"discord_token": "discord-token"})
    entries = {p["id"]: p for p in sw._read_json(data / "cmd_config.json")["platform"]}
    assert entries["telegram"]["telegram_token"] == "bot:token"
    assert entries["telegram"]["start_message"] == ""
    assert entries["telegram"]["telegram_command_register"] is False
    assert entries["telegram"]["telegram_polling_restart_delay"] == 5.0
    assert entries["discord"]["discord_command_register"] is False
    assert sw.read_astrbot_config(data)["groups"] == ["telegram:*", "discord:*"]
    assert list(apps(workspace)) == ["telegram", "discord"]

    workspace._disconnect(conn.platform("telegram"))
    assert [p["id"] for p in sw._read_json(data / "cmd_config.json")["platform"]] == ["discord"]
    plugin = sw.read_astrbot_config(data)
    assert plugin["groups"] == ["discord:*"] and plugin["dm_users"] == ["discord:*"]


def test_onebot_is_the_one_platform_read_as_bare_qq_numbers(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    workspace._connect(conn.platform("aiocqhttp"), conn.clean_values(conn.platform("aiocqhttp"), {}))
    entry = sw._read_json(data / "cmd_config.json")["platform"][0]
    assert entry["ws_reverse_host"] == "127.0.0.1" and entry["ws_reverse_port"] == 6199
    assert "aiocqhttp" not in sw.read_astrbot_config(data)["excluded_platforms"]
    assert sw.env_get(workspace.env, "CONNECTOR_QQ_PLATFORMS") == "aiocqhttp"
    workspace._disconnect(conn.platform("aiocqhttp"))
    assert "aiocqhttp" in sw.read_astrbot_config(data)["excluded_platforms"]
    assert sw.env_get(workspace.env, "CONNECTOR_QQ_PLATFORMS") == ""


def test_a_failed_background_job_returns_to_a_retryable_state(workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "still-kept"})
    monkeypatch.setattr(workspace, "_connect", lambda *a: (_ for _ in ()).throw(RuntimeError("private")))
    workspace.start_job("connect", "kook", {"kook_bot_token": "kook-token"})
    workspace._future.result(timeout=5)
    assert workspace.job["state"] == "error" and workspace.job["error"] == "setup_failed"
    assert workspace.job["platform"] == "kook"
    assert "private" not in json.dumps(workspace.summary())
    assert workspace.config()["LLM_API_KEY"] == "still-kept"


# Stands in for pip or uv: half-makes the environment, starts a process of its
# own, and would take ten minutes.
SLOW_INSTALLER = """\
import os, subprocess, sys, time
from pathlib import Path
out, envs = sys.argv[1], Path(sys.argv[2])
(envs / "astrbot").mkdir(parents=True, exist_ok=True)
(envs / "astrbot" / "half-made").write_text("x", encoding="utf-8")
grand = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)", "fake_installer-grandchild"])
print("downloading", flush=True)
with open(out + ".tmp", "w") as started:
    started.write(f"{os.getpid()} {grand.pid}")
os.replace(out + ".tmp", out)
time.sleep(600)
"""

# Stands in for a download that fails: says why, then exits with an error.
FAILING_INSTALLER = """\
import sys
print("resolver: no route to the package index", flush=True)
sys.exit(1)
"""


def _installer(workspace, monkeypatch, tmp_path_factory, source: str) -> Path:
    """Run `source` as a real child in place of each installer step; returns
    the file a started one writes its process numbers to."""
    modules = tmp_path_factory.mktemp("installer")
    (modules / "fake_installer.py").write_text(source, encoding="utf-8")
    out = modules / "started.txt"
    envs = welcome.AstrBotInstallation(workspace.home).tools / "envs"
    sw.write_env(workspace.env, {"LLM_API_KEY": "key"})
    monkeypatch.setattr(installer.venv.EnvBuilder, "create", lambda self, path: None)
    real = workspace.services.run

    def run(name, argv, **kw):
        kw["env"] = dict(os.environ, PYTHONPATH=str(modules))
        return real(name, [sys.executable, "-m", "fake_installer", str(out), str(envs)], **kw)
    monkeypatch.setattr(workspace.services, "run", run)
    return out


def _installer_started(out: Path, seconds: float = 30) -> list[int]:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if out.is_file():
            return [int(pid) for pid in out.read_text(encoding="utf-8").split()]
        time.sleep(0.05)
    raise AssertionError("the installer never started")


def _installer_gone(pid: int, seconds: float = 5) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if "fake_installer" not in svc._command_line(pid):
            return True
        time.sleep(0.05)
    return False


def _end_installer(pids: list[int]) -> None:
    for pid in pids:
        if "fake_installer" in svc._command_line(pid):
            os.kill(pid, signal.SIGTERM if os.name == "nt" else signal.SIGKILL)


def test_cancelling_the_first_download_stops_the_installer_and_a_later_one_works(workspace, monkeypatch,
                                                                                 tmp_path_factory, capfd):
    out = _installer(workspace, monkeypatch, tmp_path_factory, SLOW_INSTALLER)
    installation = welcome.AstrBotInstallation(workspace.home)
    pids = []
    try:
        workspace.start_job("connect", "kook", {"kook_bot_token": "kook-token"})
        pids = _installer_started(out)
        check("the page shows the download", workspace.summary()["job"]["stage"] == "install")
        began = time.monotonic()
        workspace.cancel()
        workspace._future.result(timeout=15)
        took = time.monotonic() - began
        check("cancelling ends the job in about a second", took < 3, f"{took:.1f}s")
        check("the installer and what it started are gone", all(_installer_gone(pid) for pid in pids))
    finally:
        _end_installer(pids)
    check("the job is back where the page offers the platform again",
          workspace.job["state"] == "idle" and workspace.job["ended"] and not workspace.job["error"], str(workspace.job))
    check("nothing half-made is left", not (installation.tools / "envs").exists())
    check("and nothing was connected", workspace.summary()["apps"] == [])
    log = (workspace.home / "runtime" / "desktop" / "install.log").read_text(encoding="utf-8")
    shown = capfd.readouterr()
    check("the installer's output is in its log, not in the launch window",
          "downloading" in log and "downloading" not in shown.out + shown.err, shown.out + shown.err)

    def finish(name, argv, **kw):
        if "tool" in argv:
            for path in (installation.executable, installation.python):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("", encoding="utf-8")
        elif "init" in argv:
            (installation.root / ".astrbot").write_text("", encoding="utf-8")
        elif "-c" in argv:
            (installation.root / "data").mkdir()
            sw._write_json(installation.root / "data" / "cmd_config.json", {"platform": []})
    monkeypatch.setattr(workspace.services, "run", finish)
    monkeypatch.setattr(conn, "astrbot_template", lambda installation, kind: {})
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    monkeypatch.setattr(workspace.services, "restart_astrbot", lambda: 0)
    monkeypatch.setattr(workspace.services, "logged", lambda *a: False)
    workspace.start_job("connect", "kook", {"kook_bot_token": "kook-token"})
    workspace._future.result(timeout=15)
    check("a later install finishes and connects",
          workspace.job["state"] == "ready" and list(apps(workspace)) == ["kook"], str(workspace.job))


def test_quitting_during_the_first_download_stops_the_installer(workspace, monkeypatch, tmp_path_factory):
    out = _installer(workspace, monkeypatch, tmp_path_factory, SLOW_INSTALLER)
    pids = []
    try:
        workspace.start_job("connect", "kook", {"kook_bot_token": "kook-token"})
        pids = _installer_started(out)
        workspace.close()
        check("closing returns with the installer and what it started gone",
              not workspace.services.processes and all(_installer_gone(pid, 2) for pid in pids))
        workspace._future.result(timeout=15)
    finally:
        _end_installer(pids)
    check("and nothing half-made is left",
          not (welcome.AstrBotInstallation(workspace.home).tools / "envs").exists())


def test_a_failed_download_says_why_in_the_launch_window_and_only_there(workspace, monkeypatch,
                                                                         tmp_path_factory, capfd):
    _installer(workspace, monkeypatch, tmp_path_factory, FAILING_INSTALLER)
    workspace.start_job("connect", "kook", {"kook_bot_token": "kook-token"})
    workspace._future.result(timeout=30)
    check("the page says the download failed",
          workspace.job["state"] == "error" and workspace.job["error"] == "download_failed", str(workspace.job))
    shown = capfd.readouterr()
    check("the launch window shows the end of the installer's output and where the rest is",
          "no route to the package index" in shown.err and "install.log" in shown.err, shown.err)
    check("the page never does", "package index" not in json.dumps(workspace.summary()))


def test_chat_posts_to_the_real_character_connector_and_is_serialised(workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "token"})
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    events = []
    class Connector:
        def __init__(self, *args, **kwargs):
            pass
        async def send_event(self, event):
            events.append(event)
            return {"replies": [{"type": "text", "text": "hello"}]}
        async def aclose(self):
            pass
    monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
    asyncio.run(workspace.chat("hello"))
    assert [(m["role"], m["text"]) for m in workspace.thread()] == [("user", "hello"), ("assistant", "hello")]
    assert events[0]["platform"] == "browser" and events[0]["conversation_type"] == "dm"
    # The page pulls the outbox for its own chat under its own connector id.
    assert events[0]["capabilities"] == ["outbox"] and events[0]["reply_handle"] == workspace._conversation
    from persona_agent.server import _validate_event_payload
    assert _validate_event_payload(events[0], connector=True)
    restored = welcome.Workspace(workspace.home)
    try:
        assert restored._conversation == workspace._conversation
        assert restored.thread() == workspace.thread()
        restored.reset_chat()
        assert restored.thread() == []
        assert restored._conversation != workspace._conversation
    finally:
        restored.close()


def test_a_memory_answer_is_marked_and_a_forget_takes_the_words_off_the_page(workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "token",
                                 "PERSONA_NAME": "Mira", "AGENT_LANG": "en"})
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    answers = {"my sister lives in Denver": ["nice city"], "the weather is fine": ["it is"],
               "Mira, what do you remember": ["Here's what I remember:", "you said: my sister lives in Denver"],
               "Mira, forget Denver": ["forgotten"], "Mira, forget Paris": ["nothing matching to forget"],
               "Mira, remember that I keep bees": ["noted"]}
    class Connector:
        def __init__(self, *args, **kwargs):
            pass
        async def send_event(self, event):
            return {"replies": [{"type": "text", "text": t} for t in answers[event["text"]]]}
    monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
    async def activity_call(method, path, **kwargs):
        return {"ok": True}
    monkeypatch.setattr(workspace, "_activity_call", activity_call)
    for text in ("my sister lives in Denver", "the weather is fine"):
        asyncio.run(workspace.chat(text))
        assert "command" not in workspace.thread()[-1]
    asyncio.run(workspace.chat("Mira, what do you remember"))
    assert [m.get("command") for m in workspace.thread()[-2:]] == ["recall", "recall"]
    # Nothing was forgotten: nothing leaves the page.
    cut = workspace._cut
    asyncio.run(workspace.chat("Mira, forget Paris"))
    assert workspace._cut == cut
    asyncio.run(workspace.chat("Mira, forget Denver"))
    texts = [m["text"] for m in workspace.thread()]
    # The message and its reply go; the recall answer quoting it goes whole, heading and
    # question included; the command and its answer stay.
    assert texts == ["the weather is fine", "it is", "Mira, forget Paris",
                     "nothing matching to forget", "Mira, forget Denver", "forgotten"]
    assert workspace._cut != cut, "a page that holds them reads the chat anew"
    assert "Denver" not in (workspace.home / "runtime" / "desktop" / "browser-chat.json").read_text(
        encoding="utf-8").replace("forget Denver", "")
    # Forgotten in the page's own list: no record holds these, so they go with any forget.
    for text in ("Mira, remember that I keep bees", "Mira, what do you remember"):
        asyncio.run(workspace.chat(text))
    asyncio.run(workspace._memory_call("POST", "/api/dashboard/memory/forget", None))
    assert [m["text"] for m in workspace.thread()] == texts


def test_recent_lines_lose_the_forgotten_words():
    from persona_agent import decision_log
    log = decision_log.DecisionLog()
    log.record("c", "called", True, "addressed", "my sister lives in Denver", answered="nice")
    log.record("c", "called", True, "addressed", "the weather", answered="fine")
    assert log.drop_where("c", lambda text: "Denver" in text) == 1
    assert [r["excerpt"] for r in log.recent("c")] == ["the weather"]


def test_shutdown_stops_only_owned_services(client, workspace, monkeypatch):
    stopped = []
    monkeypatch.setattr(workspace.services, "shutdown", lambda: stopped.append(True))
    assert client.post("/api/exit", headers=HEADERS, json={}).status_code == 200
    assert stopped and workspace._closed


def test_credentials_the_platform_refuses_are_rolled_back(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    monkeypatch.setattr(workspace.services, "restart_astrbot", lambda: 0)
    seen = []
    def logged(name, offset, pattern, seconds):
        seen.append(pattern.pattern)
        return True
    monkeypatch.setattr(workspace.services, "logged", logged)
    workspace.start_job("connect", "kook", {"kook_bot_token": "refused-secret"})
    workspace._future.result(timeout=5)
    assert workspace.job["state"] == "error" and workspace.job["error"] == "platform_rejected"
    assert "kook" in seen[0]
    assert sw._read_json(data / "cmd_config.json")["platform"] == []
    assert "kook:*" not in sw.read_astrbot_config(data)["groups"]
    assert "refused-secret" not in json.dumps(workspace.summary())


def test_an_accepted_connection_ends_ready(workspace, monkeypatch):
    _managed(workspace, monkeypatch)
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    monkeypatch.setattr(workspace.services, "restart_astrbot", lambda: 0)
    monkeypatch.setattr(workspace.services, "logged", lambda *a: False)
    workspace.start_job("connect", "kook", {"kook_bot_token": "kook-token"})
    workspace._future.result(timeout=5)
    assert workspace.job.pop("ended") and workspace.job.pop("id")
    assert workspace.job == {"state": "ready", "stage": "ready", "error": "", "action": "connect",
                             "platform": "kook"}
    assert list(apps(workspace)) == ["kook"]


def test_a_refused_direct_platform_shows_as_failed_even_after_the_runner_exits(workspace, monkeypatch):
    direct_base.save_credentials(workspace.home, "telegram", {"telegram_token": "t"})
    direct_base.save_credentials(workspace.home, "discord", {"discord_token": "d"})
    direct_base.Status(workspace.home).set("telegram", "refused", "permission_missing", where="Board games")
    monkeypatch.setattr(workspace.services, "running", lambda name: False)
    assert apps(workspace) == {"telegram": "failed", "discord": "paused"}
    assert [(app["detail"], app["where"]) for app in workspace.summary()["apps"]] == [
        ("permission_missing", "Board games"), ("", "")]
    assert [p["id"] for p in welcome.conn.catalog() if not p["groups"]] == [
        "weixin_oc", "wecom", "weixin_official_account"]


def test_moving_a_platform_off_astrbot_restarts_it_and_disconnecting_clears_both(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    conn.save_entry(data, {"id": "telegram", "type": "telegram", "enable": True})
    conn.save_entry(data, {"id": "kook", "type": "kook", "enable": True})
    states = iter([{"telegram": {"state": "connected"}}] * 5)
    _direct_job(workspace, monkeypatch, FakeDirect(), states)
    calls = []
    monkeypatch.setattr(workspace.services, "restart_astrbot", lambda: calls.append("restart") or 0)
    monkeypatch.setattr(workspace.services, "start_astrbot", lambda: calls.append("start"))
    workspace.start_job("connect", "telegram", {"telegram_token": "123:abc"})
    workspace._future.result(timeout=5)
    assert workspace.job["state"] == "ready", workspace.job
    assert calls == ["restart"] and conn.connected(data) == ["kook"]

    # A WeChat bot connected through AstrBot before direct connections existed.
    conn.save_entry(data, {"id": "weixin_oc", "type": "weixin_oc", "enable": True})
    state = welcome.direct.state_path(workspace.home, "weixin_oc")
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text("{}", encoding="utf-8")
    workspace._disconnect_direct(conn.platform("weixin_oc"))
    assert conn.connected(data) == ["kook"] and state.exists()      # the old process may still run
    workspace._clear_stale_state()
    assert not state.exists()


def test_settings_keep_keys_out_of_every_answer_and_never_forward_one(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "chat-key", "LLM_BASE_URL": "https://api.example.com/v1"})
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    answer = save(client, search={"key": "tvly-secret-0123"}, vision={"enabled": True, "model": "vl-model", "sameAsChat": True},
                  speaks={"first": "me", "firstApps": ["qq_official"]})
    values, saved = workspace.config(), answer.json()["settings"]
    assert values["TAVILY_API_KEY"] == "tvly-secret-0123" and values["VISION_API_KEY"] == "chat-key"
    assert values["VISION_BASE_URL"] == "https://api.example.com/v1" and values["PROACTIVE_PLATFORMS"] == "qq_official"
    assert saved["vision"] == {"enabled": True, "model": "vl-model", "sameAsChat": True, "baseUrl": "", "key": ""}
    assert saved["search"]["key"] == sw.mask_secret("tvly-secret-0123") and saved["speaks"]["first"] == "me"
    assert values["PROACTIVE_ENABLED"] == "me"
    assert "tvly-secret-0123" not in answer.text and "chat-key" not in answer.text
    # Another vision address never gets the saved key: a blank key there is refused.
    response = save(client, vision={"sameAsChat": False, "baseUrl": "https://other.example.com/v1", "key": ""})
    assert response.status_code == 400 and response.json() == {"error": "key_again", "field": "vision.key"}
    other = {"sameAsChat": False, "baseUrl": "https://x.example/v1"}
    for part, bad, error in (("vision", {**other, "baseUrl": "http://remote.example.com", "key": "k"}, "https_required"),
                             ("vision", {"model": ""}, "model_required"),
                             ("speaks", {"firstApps": ["nowhere"]}, "invalid_value"),
                             ("search", {"key": "has space"}, "key_malformed"),
                             # dotenv would expand ${...} into another setting, the chat key included.
                             ("search", {"key": "${LLM_API_KEY}"}, "key_malformed"),
                             ("vision", {**other, "key": "${LLM_API_KEY}"}, "key_malformed"),
                             ("character", {"name": "${LLM_API_KEY}"}, "invalid_character")):
        response = save(client, **{part: bad})
        assert response.status_code == 400 and response.json()["error"] == error, (bad, response.text)
        assert response.json()["field"].startswith(part + ".")
    cleared = save(client, search={"key": None}, vision={"enabled": False}).json()["settings"]
    assert cleared["search"]["key"] == "" and not cleared["vision"]["enabled"]
    assert workspace.config()["VISION_API_KEY"] == "chat-key"   # off keeps the key for next time


def test_every_model_address_is_judged_in_one_place(client, workspace, monkeypatch):
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)

    def chat(base):
        return save(client, model={"key": "k", "baseUrl": base})

    def backup(base):
        return save(client, backup={"key": "bk", "baseUrl": base, "model": "m"})

    def vision(base):
        return save(client, vision={"enabled": True, "sameAsChat": False, "model": "vl", "baseUrl": base, "key": "vk"})
    saved = [chat(" https://api.example.com/v1/ "), backup("https://backup.example.com/v1"),
             vision("https://vision.example.com/v1/")]
    check("the addresses are accepted", [r.status_code for r in saved] == [200] * 3, saved[0].text + saved[2].text)
    values = workspace.config()
    check("the chat address is kept as typed", values["LLM_BASE_URL"] == "https://api.example.com/v1/",
          values["LLM_BASE_URL"])
    check("the vision address loses its last slash", values["VISION_BASE_URL"] == "https://vision.example.com/v1",
          values["VISION_BASE_URL"])
    for bad, error in (("ftp://files.example/v1", "invalid_url"), ("https://user:pw@api.example/v1", "invalid_url"),
                       ("https://api.example/${LLM_API_KEY}", "invalid_url"),
                       ("http://remote.example/v1", "https_required")):
        answers = [ask(bad).json() for ask in (chat, backup, vision)]
        check(f"all refuse {bad} the same way", answers == [
            {"error": error, "field": f"{part}.baseUrl"} for part in ("model", "backup", "vision")], str(answers))
    check("a model on this computer may use http", chat("http://localhost:11434/v1").status_code == 200
          and vision("http://127.0.0.1:11434/v1").status_code == 200)


def test_the_page_and_the_direct_connectors_load_one_sdk(monkeypatch):
    check("the page talks through the bundled connector", pagechat._connector_type().__name__ == "Connector")

    class Marker:
        pass
    monkeypatch.setattr(direct_base, "sdk", lambda: types.SimpleNamespace(Connector=Marker))
    check("which it gets from the loader the direct connectors use", pagechat._connector_type() is Marker)


def _activity_service(workspace, monkeypatch, handler):
    """The character service's dashboard API, answered by `handler`."""
    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    monkeypatch.setattr(welcome.httpx, "AsyncClient",
                        lambda **kw: REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler), **kw))
    runtime = workspace.home / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime / "dashboard.token").write_text("service-token\n", encoding="utf-8")


def test_the_lines_an_item_rests_on(client, workspace, monkeypatch):
    seen = []
    def handler(request):
        seen.append(request)
        if request.url.params["id"] == "gone":
            return httpx.Response(409, json={"error": "gone", "code": "already_forgotten"})
        return httpx.Response(200, json={"refs": 3, "on": True, "lines": [
            {"seq": 4, "t": 10.0, "name": "you", "self": False, "person": "", "text": "I moved to Lyon"},
            {"seq": 5, "t": 11.0, "name": "Nova", "self": True, "person": None, "text": "Lyon, nice"}]})
    _activity_service(workspace, monkeypatch, handler)
    shown = client.get("/api/memory/source", headers=HEADERS, params={
        "conv": "private:browser:x", "kind": "note", "id": "n1"}).json()
    assert dict(seen[-1].url.params) == {"conv": "private:browser:x", "kind": "note", "id": "n1"}
    assert seen[-1].headers["x-personagent-dashboard-token"] == "service-token"
    # The page names its own person itself.
    assert shown == {"refs": 3, "on": True, "lines": [
        {"at": 10.0, "self": False, "person": "", "text": "I moved to Lyon", "name": ""},
        {"at": 11.0, "self": True, "person": None, "text": "Lyon, nice", "name": "Nova"}]}
    gone = client.get("/api/memory/source", headers=HEADERS, params={
        "conv": "private:browser:x", "kind": "note", "id": "gone"})
    assert gone.status_code == 400 and gone.json()["error"] == "activity_changed"
    for bad in ({"conv": "", "kind": "note", "id": "n1"}, {"conv": "x", "kind": "core", "id": "n1"},
                {"conv": "x", "kind": "note", "id": ""}, {"conv": "x", "kind": "note", "id": "n" * 129}):
        before = len(seen)
        response = client.get("/api/memory/source", headers=HEADERS, params=bad)
        assert response.status_code == 400 and len(seen) == before, bad
    assert client.get("/api/memory/source", params={"conv": "x", "kind": "note", "id": "n1"}).status_code == 403


def test_the_state_says_when_the_running_character_cannot_reach_its_model(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k"})
    monkeypatch.setattr(welcome, "NOW_S", 0.0)
    monkeypatch.setattr(workspace.services, "running", lambda name: False)
    assert client.get("/api/state", headers=HEADERS).json()["modelUnreachable"] is False
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(200, json={"model_unreachable": True,
                                         "answering": ["telegram:-100", "private:browser:x"]})
    _activity_service(workspace, monkeypatch, handler)
    assert client.get("/api/state", headers=HEADERS).json()["modelUnreachable"] is True
    assert seen == ["/api/dashboard/now"]
    # Asked once a second at most, whoever looks; the page's own chat is known by its lock.
    monkeypatch.setattr(welcome, "NOW_S", 60.0)

    async def looks():
        first = await workspace.now()
        async with workspace._chat_lock:
            return first, await workspace.now()
    first, second = asyncio.run(looks())
    assert first["answering"] == ["telegram:-100"] and second["answering"] == ["telegram:-100", "page"]
    assert len(seen) == 1
    # Activity switched off: nothing to say, so no warning.
    monkeypatch.setattr(welcome, "NOW_S", 0.0)
    _activity_service(workspace, monkeypatch, lambda request: httpx.Response(404, json={"detail": "Not Found"}))
    assert client.get("/api/state", headers=HEADERS).json()["modelUnreachable"] is False


def test_activity_reads_the_token_where_the_service_keeps_it(workspace, monkeypatch):
    def token_in(folder, text):
        path = workspace.home / folder
        path.mkdir(parents=True, exist_ok=True)
        (path / "dashboard.token").write_text(text + "\n", encoding="utf-8")
    token_in("runtime", "default-token")
    token_in("state-a", "shell-token")
    token_in("state-b", "env-token")
    monkeypatch.delenv("AGENT_RUNTIME_DIR", raising=False)
    assert workspace._activity_token() == "default-token"
    monkeypatch.setenv("AGENT_RUNTIME_DIR", "state-a")
    assert workspace._activity_token() == "shell-token"
    # The service's process takes .env over the shell, an empty value included.
    sw.write_env(workspace.env, {"AGENT_RUNTIME_DIR": "state-b"})
    assert workspace._activity_token() == "env-token"
    sw.write_env(workspace.env, {"AGENT_RUNTIME_DIR": ""})
    assert workspace._activity_token() == "default-token"


def test_the_chats_and_their_lines_are_read_from_the_files_of_a_stopped_character(client, workspace):
    from persona_agent.chatlog import ChatLog
    runtime, now = workspace.home / "runtime", time.time()
    assert [c["id"] for c in client.get("/api/chats", headers=HEADERS).json()["chats"]] == ["page"]
    log = ChatLog(runtime / "log")
    room, private = "telegram:-1", "private:telegram:7"

    def line(seq, text, uid="telegram:7", name="Ann"):
        return {"seq": seq, "t": now + seq, "text": text, "user_id": uid, "name": name} if uid else {
            "seq": seq, "t": now + seq, "text": text, "self": True, "name": "Nova"}

    (runtime / "people.json").write_text(json.dumps({room: {"telegram:7": {"name": "Ann", "last": now}}}))
    log.take(room, [line(1, "hi all"), line(2, "tea?"), line(3, "green", ""), line(4, "nice"), line(5, "bye")])
    log.note(room, "", False, "below the trigger count", 1, now=now + 1)
    log.note(room, "judge", True, "trigger count", 3, why="Ann asks for tea", now=now + 3)
    log.note(room, "judge", False, "passed", 5, first=4, count=2, own=3, now=now + 5)
    log.take(room, [])
    # Named by nobody: the speaker of its log tells which private chat it is.
    log.take(private, [line(1, "psst"), line(2, "yes?", "")])

    answer = client.get("/api/chats", headers=HEADERS).json()
    page, first, second = answer["chats"]
    assert (page["id"], first["id"], second["id"]) == ("page", room, private)
    assert first["last"] == {"self": False, "name": "Ann", "text": "bye"} and first["new"] == 5
    assert first["quiet"] == {"reason": "passed", "count": 2} and first["members"] == 1
    assert (second["kind"], second["person"], second["name"]) == ("dm", "telegram:7", "Ann")
    assert client.get(f"/api/chats?stamp={answer['stamp']}", headers=HEADERS).json() == {
        "stamp": answer["stamp"], "same": True}

    chat = client.get(f"/api/chats/messages?id={room}", headers=HEADERS).json()
    assert [(r["kind"], r["seq"], r.get("reason")) for r in chat["rows"]] == [
        ("said", 1, None), ("quiet", 1, "below the trigger count"), ("said", 2, None), ("self", 3, "trigger count"),
        ("said", 4, None), ("said", 5, None), ("quiet", 5, "passed")]
    assert chat["rows"][-1]["until"] == chat["rows"][-1]["at"] == now + 5
    assert chat["rows"][3]["why"] == "Ann asks for tea" and chat["last"] == 5 and not chat["more"]
    older = client.get(f"/api/chats/messages?id={room}&before=4&limit=1", headers=HEADERS).json()
    assert [r["seq"] for r in older["rows"]] == [3] and older["more"]
    newer = client.get(f"/api/chats/messages?id={room}&after=5", headers=HEADERS).json()
    assert [(r["kind"], r["seq"]) for r in newer["rows"]] == [("said", 5), ("quiet", 5)]

    seen = {"id": room, "seq": 99}
    assert client.post("/api/chats/seen", headers=HEADERS, json=seen).json() == {"ok": True}
    assert client.get("/api/chats", headers=HEADERS).json()["chats"][1]["new"] == 0
    log.take(room, [line(6, "one more")])
    assert client.get("/api/chats", headers=HEADERS).json()["chats"][1]["new"] == 1

    muted = client.post("/api/chats/mute", headers=HEADERS, json={"id": room, "muted": True}).json()
    assert muted["id"] == room and muted["muted"] and workspace.config()["ACCESS_PAUSED_GROUPS"] == room
    assert not client.post("/api/chats/mute", headers=HEADERS, json={"id": room, "muted": False}).json()["muted"]
    for bad in ({"id": private, "muted": True}, {"id": "telegram:-2", "muted": True}, {"id": room}):
        assert client.post("/api/chats/mute", headers=HEADERS, json=bad).json() == {"error": "invalid_chat"}

    assert client.post("/api/chats/forget", headers=HEADERS, json={"id": room}).json()["ok"] is True
    assert [c["id"] for c in client.get("/api/chats", headers=HEADERS).json()["chats"]] == ["page", private]
    for path in (f"messages?id={room}", "messages?id=nobody"):
        assert client.get(f"/api/chats/{path}", headers=HEADERS).json() == {"error": "invalid_chat"}
    assert client.post("/api/chats/forget", headers=HEADERS, json={"id": room}).status_code == 400


def test_without_a_log_the_chats_are_listed_without_their_words(client, workspace):
    runtime = workspace.home / "runtime"
    sw.write_env(workspace.env, {"MEMORY_LOG_DAYS": "0"})
    runtime.mkdir(exist_ok=True)
    (runtime / "people.json").write_text(json.dumps({"telegram:-1": {"telegram:7": {"name": "Ann", "last": 1000.0}}}))
    answer = client.get("/api/chats", headers=HEADERS).json()
    assert (answer["kept"], answer["days"]) == (False, 0)
    row = answer["chats"][1]
    assert (row["last"], row["quiet"], row["new"], row["at"]) == (None, None, 0, 1000.0)


def test_forgetting_and_restoring_go_to_the_service(client, workspace, monkeypatch):
    writes = []
    def handler(request):
        body = json.loads(request.content)
        writes.append((request.url.path, body))
        if body.get("tid") == "r00000000aa":
            return httpx.Response(409, json={"code": "already_exists"})
        if body.get("tid") == "r00000000bb":
            return httpx.Response(404, json={"code": "restore_gone"})
        if request.url.path.endswith("/forget_person"):
            return httpx.Response(200, json={"ok": True, "forgotten": 4}) if body["id"] == "telegram:11" \
                else httpx.Response(400, json={"code": "invalid_person"})
        return httpx.Response(200, json={"ok": True, "tid": "r1234567890"})
    _activity_service(workspace, monkeypatch, handler)
    done = client.post("/api/memory/forget", headers=HEADERS,
                       json={"conv": "telegram:-100", "kind": "episode", "id": "e0123456789"}).json()
    assert done == {"tid": "r1234567890"}
    assert writes[-1] == ("/api/dashboard/memory/forget",
                          {"conv": "telegram:-100", "kind": "episode", "id": "e0123456789"})
    back = client.post("/api/memory/restore", headers=HEADERS, json={"tid": "r1234567890"})
    assert back.json() == {"ok": True}
    assert writes[-1] == ("/api/dashboard/memory/restore", {"tid": "r1234567890"})
    for tid, code in (("r00000000aa", "activity_restore_exists"), ("r00000000bb", "activity_restore_gone")):
        r = client.post("/api/memory/restore", headers=HEADERS, json={"tid": tid})
        assert r.status_code == 400 and r.json()["error"] == code
    gone = client.post("/api/people/forget", headers=HEADERS, json={"id": "telegram:11"})
    assert gone.json() == {"ok": True, "forgotten": 4}
    assert writes[-1] == ("/api/dashboard/memory/forget_person", {"id": "telegram:11"})
    unknown = client.post("/api/people/forget", headers=HEADERS, json={"id": "telegram:12"})
    assert unknown.status_code == 400 and unknown.json()["error"] == "invalid_person"
    count = len(writes)
    for path, bad, code in (("memory/forget", {"conv": "telegram:-100", "kind": "everything", "id": "x"}, "memory_invalid"),
                            ("memory/restore", {"tid": "../r1"}, "activity_restore_gone"),
                            ("people/forget", {"id": ""}, "invalid_person"), ("people/forget", {"id": 7}, "invalid_person")):
        r = client.post(f"/api/{path}", headers=HEADERS, json=bad)
        assert r.status_code == 400 and r.json()["error"] == code, bad
    assert len(writes) == count   # nothing invalid is ever written


def _scripts():
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted((welcome.ASSETS / "js").rglob("*.js")))


def test_every_panel_module_mounts_and_its_errors_have_a_sentence():
    import importlib

    # Above a field of its own the settings say theirs. A refused note names its field, and how to update by hand
    # depends on the installation.
    said = {key.split(".")[1] for key in page_words() if key.startswith(("error.", "settings."))}
    said |= {"lore_invalid", "update_by_hand"}
    for name in welcome.PANELS:
        module = importlib.import_module(f"persona_agent.panels.{name}")
        assert callable(module.mount) and isinstance(module.ERRORS, frozenset), name
        assert {code.split(":")[0] for code in module.ERRORS} <= said, name


def _catalog_english(client):
    english = set()

    def walk(value):
        if isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            if len(value) == 2 and all(isinstance(item, str) for item in value):
                english.add(value[0])
            else:
                for item in value:
                    walk(item)
    walk(client.get("/api/catalog", headers=HEADERS).json())
    return english


def _fields(texts):
    # The character's name is there for every text.
    return {field for text in texts for field in re.findall(r"\{(\w+)\}", text)} - {"name"}


def test_page_languages_are_listed_once_everywhere():
    table = re.search(r"const LANGUAGES = \{(.*?)\};", _scripts(), re.S).group(1)
    assert re.findall(r'"?([\w-]+)"?: "', table) == ["en", "zh", *welcome.PAGE_LANGUAGES]
    assert page_words("en").keys() == page_words("zh").keys()


def test_every_text_the_page_asks_for_is_there_and_none_is_left_over():
    scripts, texts = _scripts(), page_words().keys()
    assert set(re.findall(r'\bt\("([\w.]+)"', scripts)) <= texts
    named = set(re.findall(r'"(\w+\.\w+)"', scripts))
    begun = tuple(re.findall(r"`(\w+\.\w*)\$\{", scripts)) + ("signin.page_",)
    assert [key for key in texts if key not in named and not key.startswith(begun)] == []


@pytest.mark.parametrize("code", ["zh", *welcome.PAGE_LANGUAGES])
def test_each_page_language_translates_known_strings_with_their_fields(client, code):
    english, texts = page_words(), page_words(code)
    # A string a translation lacks shows in English, so a subset is enough;
    # an unknown key or a lost {field} is a mistake.
    assert texts.keys() <= english.keys()
    for key, forms in texts.items():
        assert all(text.strip() for text in forms), key
        assert _fields(forms) == _fields(english[key]), key
    catalog = client.get(f"/assets/i18n/{code}.json").json()["catalog"]
    assert catalog.keys() <= _catalog_english(client)
    assert all(text.strip() for text in catalog.values())


# Phrases that tell the reader a learned item waits for them, in every page language.
WAITS_FOR_THE_READER = {
    "en": ("waiting for you", "await your decision", "awaits your decision", "left to you",
           "only an admin", "waits for your decision", "until you keep"),
    "zh": ("待你确认", "等待你", "由你决定", "管理员批准", "待确认"),
    "zh-TW": ("待你確認", "等待你", "由你決定", "管理員核准", "待確認"),
    "ja": ("確認待ち", "あなたの判断を待", "管理者のみ"),
    "ko": ("확인 대기", "결정을 기다리", "관리자만"),
    "es": ("pendiente de su decisión", "espera su decisión", "solo un administrador"),
    "fr": ("en attente de votre décision", "attend votre décision", "seul un administrateur"),
    "de": ("wartet auf sie", "warten auf ihre entscheidung", "nur ein administrator"),
    "pt-BR": ("aguardando sua decisão", "aguarda sua decisão", "aguarda a sua decisão", "apenas um administrador"),
    "ru": ("требует вашего решения", "ожидает вашего решения", "только администратор"),
}


@pytest.mark.parametrize("code", ["en", "zh", *welcome.PAGE_LANGUAGES])
def test_no_page_sentence_says_a_learned_item_waits_for_the_reader(code):
    # A new chat where approval is asked for does wait: the sentences about chats and apps say so.
    assert [key for key, forms in page_words(code).items() if key.startswith(("people.", "character.", "more."))
            and any(phrase in text.lower() for text in forms for phrase in WAITS_FOR_THE_READER[code])] == []


def _recorded_reasons() -> set[str]:
    """Every reason the code can hand `_decided`, read from the source."""
    import ast

    found: set[str] = set()

    def words(node) -> set[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return {node.value}
        if isinstance(node, ast.IfExp):
            return words(node.body) | words(node.orelse)
        return set()

    for path in Path(welcome.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                func = node.func
                if getattr(func, "attr", "") == "_decided" and len(node.args) >= 4:
                    found |= words(node.args[3])
                elif getattr(func, "id", "") == "silent" and node.args:
                    found |= words(node.args[0])
            # `mode, why = "", "below the trigger count"` and `return "judge", "trigger count"`.
            elif (isinstance(node, (ast.Assign, ast.Return)) and isinstance(node.value, ast.Tuple)
                  and len(node.value.elts) == 2 and path.name in ("decision.py", "turns.py")):
                found |= words(node.value.elts[1])
            elif (path.name == "decision.py" and isinstance(node, ast.Assign)
                  and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper()):
                found |= words(node.value)
    # A reason is a few lower-case words; prompt notes among the constants are not.
    return {text for text in found if re.fullmatch(r"[a-z]+(?: [a-z]+)*", text)}


def test_every_reason_the_service_records_reads_as_a_sentence():
    recorded = _recorded_reasons()
    assert {"model failed", "blocked", "delivery failed", "proactive", "passed",
            "below the trigger count", "sleep window", "spontaneous skip", "sticky call",
            "came late"} <= recorded, recorded
    texts = page_words()
    for reason in recorded:
        word = reason.replace(" ", "_")
        assert f"chats.why_{word}" in texts or {f"quiet.{word}", f"quiet.{word}_long"} <= texts.keys(), reason


def test_page_language_files_are_served_and_nothing_else(client):
    for code in ("en", "zh", *welcome.PAGE_LANGUAGES):
        response = client.get(f"/assets/i18n/{code}.json")
        assert response.status_code == 200 and response.json()["strings"]
    for name in ("xx.json", "ja", "ja.json.bak", "..%2Findex.html", "..%2F..%2Fwelcome.py"):
        assert client.get(f"/assets/i18n/{name}").status_code == 404, name


def test_vision_is_saved_only_when_the_model_can_read_an_image(client, workspace, monkeypatch):
    """A model that cannot read images used to be saved as on, then refused
    every picture three times. The save now asks it once, with the values
    being saved."""
    sw.write_env(workspace.env, {"LLM_API_KEY": "chat-key", "LLM_BASE_URL": "https://api.example.com/v1"})
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    asked = []

    def probe(model, base, key):
        asked.append((model, base, key))
        return model == "vl-model"
    monkeypatch.setattr(settings, "_vision_works", probe)
    refused = save(client, vision={"enabled": True, "sameAsChat": False, "model": "text-only",
                                   "baseUrl": "https://v.example.com/v1", "key": "vk"})
    check("refused by name", refused.status_code == 400 and refused.json()["error"] == "vision_unsupported",
          refused.text)
    check("asked once with what was being saved",
          asked == [("text-only", "https://v.example.com/v1", "vk")], repr(asked))
    check("and nothing was saved", not workspace.config().get("VISION_MODEL"), repr(workspace.config()))
    saved = save(client, vision={"enabled": True, "model": "vl-model"})
    check("a model that can see is saved", saved.status_code == 200
          and workspace.config()["VISION_MODEL"] == "vl-model", saved.text)
    check("against the chat endpoint", asked[-1] == ("vl-model", "https://api.example.com/v1", "chat-key"))
    asked.clear()
    save(client, vision={"enabled": False})
    check("turning it off asks nothing", asked == [], repr(asked))


def test_the_vision_probe_runs_the_health_check_on_the_values_given(monkeypatch):
    from persona_agent import health

    seen = []

    def check_vision():
        seen.append((os.environ.get("VISION_MODEL"), os.environ.get("VISION_BASE_URL"),
                     os.environ.get("VISION_API_KEY")))
        return True, "vl -> 'Red.'"
    monkeypatch.setattr(health, "check_vision", check_vision)
    monkeypatch.setenv("VISION_MODEL", "before")
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    check("a passing check", settings._vision_works("vl", "https://v.example/v1", "vk") is True)
    check("it saw the values given", seen == [("vl", "https://v.example/v1", "vk")], repr(seen))
    check("and the environment is as it was", os.environ.get("VISION_MODEL") == "before"
          and "VISION_API_KEY" not in os.environ)

    def failing():
        raise OSError("HTTP Error 400: model does not support image input")
    monkeypatch.setattr(health, "check_vision", failing)
    check("a refusal is a no", settings._vision_works("vl", "https://v.example/v1", "vk") is False)


@pytest.mark.parametrize("answer, sees", [
    ("Red", True), ("red.", True), ("The square is red.", True), ("红色", True), ("赤", True),
    ("Rot", True), ("rouge", True), ("빨간색", True), ("красный", True),
    ("fake-model", False), ("hello there", False), ("Blue", False), ("", False),
    ("I cannot see images.", False)])
def test_the_vision_probe_passes_only_an_answer_that_names_the_colour(monkeypatch, answer, sees):
    """Any answer used to pass, so a gateway that drops the picture was saved as working."""
    from persona_agent import health

    monkeypatch.setattr(health, "check_vision", lambda: (True, f"redline-vl -> {answer!r}"))
    check(repr(answer), settings._vision_works("redline-vl", "https://v.example/v1", "vk") is sees)


def test_korean_sentences_quote_in_one_way():
    assert not [key for key, forms in page_words("ko").items() if any("「" in text for text in forms)]


def test_every_accessible_name_follows_the_page_language():
    pages = "".join(path.read_text(encoding="utf-8") for path in welcome.ASSETS.glob("*.html"))
    assert not re.search(r"""\b(?:aria-label|title|alt|placeholder)=\"""", pages)
    # In a script a name written out would be in quotes; the pattern of an address is in no language.
    assert re.findall(r"""\b(?:"aria-label"|title|alt|placeholder): "([^"]+)\"""", _scripts()) == ["https://"]


def test_a_language_in_the_copied_example_is_no_setup(client, workspace):
    (workspace.home / ".env").write_text("AGENT_LANG=en\n", encoding="utf-8")
    state = client.get("/api/state", headers=HEADERS).json()
    assert (state["status"], state["lang"]) == ("setup", "en")


def test_the_state_carries_the_admins_name(client, workspace):
    sw.write_env(workspace.env, {"ADMIN_NAME": "Kai"})
    assert client.get("/api/state", headers=HEADERS).json()["adminName"] == "Kai"


def test_the_guide_the_page_links_to_is_there_in_every_language():
    root = Path(welcome.__file__).parents[1]
    repository = re.search(r'const REPOSITORY = "([^"]+)"', _scripts()).group(1)
    assert f"{repository}/issues" in (root / "pyproject.toml").read_text(encoding="utf-8")
    for code in ("", ".zh-CN", *(f".{code}" for code in welcome.PAGE_LANGUAGES)):
        assert (root / "docs" / f"guide{code}.md").is_file(), code
