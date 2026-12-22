"""First-run setup, browser chat boundary, and scoped platform connections."""
from __future__ import annotations

import ast
from html import unescape
import inspect
import json
import os
from pathlib import Path
import re
import signal
import sys
import textwrap
import time
import types

from fastapi.testclient import TestClient
import httpx
import pytest

from helpers import check
from persona_agent import astrbot_install as installer
from persona_agent import connections as conn
from persona_agent.direct import base as direct_base
from persona_agent import services as svc
from persona_agent import setup_wizard as sw
from persona_agent import welcome


TOKEN = "test-local-capability"
REAL_ASYNC_CLIENT = httpx.AsyncClient
HEADERS = {welcome.TOKEN_HEADER: TOKEN}


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    value = welcome.Workspace(tmp_path)
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: sw.Probe("http://127.0.0.1", 200, ""))
    monkeypatch.setattr(welcome, "_vision_works", lambda model, base, key: True)
    yield value
    value.close()


@pytest.fixture
def client(workspace):
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as value:
        yield value


def test_page_requires_no_key_but_every_api_requires_the_capability(client):
    assert client.get("/").status_code == 200
    assert client.get("/assets/welcome.js").status_code == 200
    assert client.get("/assets/.env").status_code == 404
    assert client.get("/api/state").status_code == 403
    response = client.get("/api/state", headers=HEADERS)
    assert response.status_code == 200 and response.json()["configured"] is False
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_the_page_is_served_its_own_script_and_sheets_and_no_other_file(client):
    for name in welcome.PAGE_ASSETS:
        assert (welcome.ASSETS / name).is_file(), name
        assert client.get(f"/assets/{name}").status_code == 200, name
    for name in ("app.js", "chat.js", "app.css.bak", "..%2Fapp.css"):
        assert client.get(f"/assets/{name}").status_code == 404, name


@pytest.mark.parametrize("extra", [
    {"Origin": "https://other.example"}, {"Host": "other.example"},
    {"X-Forwarded-Host": "localhost"}, {"Forwarded": "for=127.0.0.1"},
])
def test_browser_boundary_rejects_foreign_origins_and_proxy_headers(client, extra):
    assert client.get("/api/state", headers={**HEADERS, **extra}).status_code == 403


def test_one_key_is_enough_and_state_does_not_leak_it(client, workspace):
    key = "sk-local-secret-123456789"
    response = client.post("/api/config", headers=HEADERS, json={"apiKey": key, "lang": "zh"})
    assert response.status_code == 200
    assert response.json()["configured"]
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
    response = client.post("/api/config", headers=HEADERS, json={"apiKey": "new-key"})
    assert response.status_code == 400 and response.json()["error"] == "key_rejected"
    assert "echoed-sensitive-key" not in response.text
    assert workspace.config()["LLM_API_KEY"] == "old-key"


def test_custom_persona_and_unrelated_settings_survive_editing(client, workspace):
    sw.write_env(workspace.env, {"LLM_API_KEY": "old-key", "LLM_BASE_URL": "https://api.deepseek.com",
                                 "ADMIN_IDS": "qq:7", "PERSONA_NAME": "Mira"})
    persona = workspace.home / "persona.txt"
    persona.write_text("My own character", encoding="utf-8")
    response = client.post("/api/config", headers=HEADERS, json={"character": "custom", "name": "Mira"})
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
    # An emptied name box keeps the name rather than making a new character.
    response = client.post("/api/config", headers=HEADERS, json={"character": "dry-wit", "name": ""})
    assert response.status_code == 200 and workspace.config()["PERSONA_NAME"] == "Mira"
    assert kept.read_text(encoding="utf-8") == "My own character"
    assert persona.read_text(encoding="utf-8") != "My own character"
    # A shipped persona is not worth a copy: the one someone wrote stays in the .bak.
    client.post("/api/config", headers=HEADERS, json={"character": "bookworm", "name": "Mira"})
    assert kept.read_text(encoding="utf-8") == "My own character"
    # A second persona someone wrote takes the .bak; the first keeps its dated copy.
    persona.write_text("My second character", encoding="utf-8")
    client.post("/api/config", headers=HEADERS, json={"character": "dry-wit", "name": "Mira"})
    assert kept.read_text(encoding="utf-8") == "My second character"
    copies = sorted(p.read_text(encoding="utf-8") for p in workspace.home.glob("persona.txt.*.bak"))
    assert copies == ["My own character", "My second character"]


@pytest.mark.parametrize("key", ["密钥 sk-abc", "sk-abc def"])
def test_a_key_pasted_with_other_words_is_turned_down_as_a_key(client, workspace, key):
    response = client.post("/api/config", headers=HEADERS, json={"apiKey": key})
    # Its own message: not a key the service refused, but text around the key.
    assert response.status_code == 400 and response.json()["error"] == "key_malformed"
    assert not workspace.config().get("LLM_API_KEY")


def test_a_blank_name_is_asked_for_by_name(client, workspace):
    response = client.post("/api/config", headers=HEADERS, json={"apiKey": "k", "name": "   "})
    assert response.status_code == 400 and response.json()["error"] == "name_required"
    assert not workspace.config().get("LLM_API_KEY")


def test_the_state_says_when_replies_are_turned_off(client, workspace):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k"})
    assert client.get("/api/state", headers=HEADERS).json()["repliesOff"] is False
    sw.write_env(workspace.env, {"AGENT_ENABLED": "false"})
    assert client.get("/api/state", headers=HEADERS).json()["repliesOff"] is True


def test_the_persona_is_shown_as_the_agent_reads_it_and_edits_become_its_own(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "PERSONA_NAME": "Mira", "AGENT_LANG": "en"})
    persona = workspace.home / "persona.txt"
    # No persona.txt yet: the agent fills in the bundled template, and so does the page.
    assert "Mira" in client.get("/api/persona", headers=HEADERS).json()["text"]
    assert not persona.exists()
    restarts = []
    monkeypatch.setattr(workspace, "_restart_agent", lambda: restarts.append(True))
    state = client.post("/api/persona", headers=HEADERS,
                        json={"text": "  Your name is Mira. You only talk about tea.\r\n"}).json()
    assert persona.read_text(encoding="utf-8") == "Your name is Mira. You only talk about tea.\n"
    assert state["character"] == "custom" and restarts == [True]
    assert client.get("/api/persona", headers=HEADERS).json()["text"] == "Your name is Mira. You only talk about tea."
    for bad in ("   ", "x" * (welcome.PERSONA_LIMIT + 1)):
        response = client.post("/api/persona", headers=HEADERS, json={"text": bad})
        assert response.status_code == 400 and response.json()["error"] == "invalid_persona"
    assert "tea" in persona.read_text(encoding="utf-8") and restarts == [True]


def test_a_saved_persona_restarts_only_an_agent_that_was_running(workspace, monkeypatch):
    running, calls = {"agent": True}, []
    monkeypatch.setattr(workspace.services, "running", lambda name: running.get(name, False))
    monkeypatch.setattr(workspace.services, "stop", lambda name: calls.append(("stop", name)))
    monkeypatch.setattr(workspace.services, "start_agent", lambda: calls.append(("start", "agent")))
    workspace.save_persona("First")
    assert calls == [("stop", "agent"), ("start", "agent")]
    running["agent"], calls[:] = False, []
    workspace.save_persona("Second")
    assert calls == [("stop", "agent")]
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "Second\n"


FAN_MADE = ("chatgpt", "deepseek", "claude")
SPRITE = b"RIFF\x04\x00\x00\x00WEBP"


@pytest.fixture
def portraits(monkeypatch, tmp_path_factory):
    """Portrait sprites for the fan-made characters, never the package's own folder."""
    folder = tmp_path_factory.mktemp("portraits")
    for key in FAN_MADE:
        (folder / f"{key}.webp").write_bytes(SPRITE)
    monkeypatch.setattr(sw, "PORTRAITS", folder)
    return folder


def test_the_catalog_names_each_character_and_its_portrait(client, portraits):
    (portraits / "deepseek.webp").unlink()
    characters = {c["id"]: c for c in client.get("/api/catalog", headers=HEADERS).json()["characters"]}
    assert list(characters) == list(sw.PERSONA_KEYS)
    assert characters["claude"]["defaultNames"]["en"] == "Claude-chan"
    assert characters["claude"]["defaultNames"]["zh"] == "Claude娘"
    assert set(characters["claude"]["ownNames"]) >= {"Claude", "Claude-chan", "Claude娘", "Claudeちゃん", "Claude쨩"}
    assert characters["claude"]["avatar"] == "/assets/characters/claude.webp"
    assert characters["deepseek"]["defaultNames"]["ja"] == "DeepSeekちゃん" and characters["deepseek"]["avatar"] is None
    assert "ChatGPT" in characters["chatgpt"]["ownNames"]
    assert characters["gamer"]["defaultNames"] is None and characters["gamer"]["avatar"] is None
    assert characters["gamer"]["ownNames"] == []


def test_portraits_are_served_for_characters_and_nothing_else(client, portraits):
    response = client.get("/assets/characters/claude.webp")
    assert response.status_code == 200 and response.content == SPRITE
    assert response.headers["content-type"] == "image/webp"
    assert response.headers["cache-control"] == "max-age=86400"
    (portraits / "stray.webp").write_bytes(SPRITE)
    (portraits / "deepseek.webp").unlink()
    for name in ("deepseek.webp", "gamer.webp", "template.webp", "stray.webp", "claude", "claude.png",
                 "claude.webp.bak", "..%2Fwelcome%2Fwelcome.js", "..%2F..%2Fwelcome.py", "%2E%2E.webp"):
        assert client.get(f"/assets/characters/{name}").status_code == 404, name


def test_choosing_a_character_sets_its_portrait_and_editing_keeps_it(client, workspace, portraits,
                                                                    monkeypatch):
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    url = "/api/config"
    state = client.post(url, headers=HEADERS, json={"apiKey": "k", "character": "claude", "lang": "en"}).json()
    assert workspace.config()["PERSONA_AVATAR"] == "claude"
    assert (state["avatar"], state["character"], state["name"]) == ("claude", "claude", "Claude-chan")
    state = client.post("/api/persona", headers=HEADERS, json={"text": "Your name is Claude. Tea only."}).json()
    assert (state["avatar"], state["character"]) == ("claude", "custom")
    state = client.post(url, headers=HEADERS, json={"apiKey": "k", "character": "custom", "name": "Claude"}).json()
    assert workspace.config()["PERSONA_AVATAR"] == "claude" and state["avatar"] == "claude"
    state = client.post(url, headers=HEADERS, json={"apiKey": "k", "character": "gamer", "name": "Mira"}).json()
    assert workspace.config()["PERSONA_AVATAR"] == "" and state["avatar"] == ""
    state = client.post(url, headers=HEADERS, json={"apiKey": "k", "character": "deepseek", "name": "Mira"}).json()
    assert (state["avatar"], state["name"]) == ("deepseek", "Mira")


def test_a_written_character_takes_a_portrait_without_losing_its_persona(client, workspace, portraits,
                                                                       monkeypatch):
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    client.post("/api/config", headers=HEADERS, json={"apiKey": "k", "character": "claude", "lang": "en"})
    client.post("/api/persona", headers=HEADERS, json={"text": "My own words."})
    state = client.post("/api/config", headers=HEADERS,
                        json={"apiKey": "k", "character": "custom", "name": "Mira", "avatar": "deepseek"}).json()
    assert (state["avatar"], state["character"]) == ("deepseek", "custom")
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "My own words.\n"
    state = client.post("/api/config", headers=HEADERS,
                        json={"apiKey": "k", "character": "custom", "name": "Mira", "avatar": ""}).json()
    assert state["avatar"] == ""
    for bad in ("../claude", "gamer", "own"):
        response = client.post("/api/config", headers=HEADERS,
                               json={"apiKey": "k", "character": "custom", "name": "Mira", "avatar": bad})
        assert response.json()["error"] == "invalid_character", bad


PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\0" * 32


def test_a_picture_of_ones_own_is_kept_checked_served_and_removed(client, workspace, portraits,
                                                                  monkeypatch):
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    client.post("/api/config", headers=HEADERS, json={"apiKey": "k", "character": "claude", "lang": "en"})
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
    state = client.post("/api/config", headers=HEADERS,
                        json={"apiKey": "k", "character": "claude", "name": "Claude-chan", "avatar": "own"}).json()
    assert state["avatar"] == "own"
    state = client.post("/api/avatar/remove", headers=HEADERS, json={}).json()
    assert state["avatar"] == "claude" and state["ownAvatar"] == ""
    assert not list(workspace.home.glob("avatar.*"))
    assert client.get("/api/avatar", headers=HEADERS).status_code == 404
    # A setting left pointing at a deleted picture shows the portrait instead.
    sw.write_env(workspace.env, {"PERSONA_AVATAR": "own"})
    assert workspace.summary()["avatar"] == "claude"


def test_state_shows_the_portrait_of_an_unedited_shipped_character(workspace, portraits):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k", "AGENT_LANG": "en"})
    assert workspace.summary()["avatar"] == ""
    sw.write_persona(workspace.home, "chatgpt", name="ChatGPT", lang="en")
    assert workspace.summary()["avatar"] == "chatgpt"
    sw.write_env(workspace.env, {"PERSONA_AVATAR": "claude"})
    assert workspace.summary()["avatar"] == "claude"
    sw.write_env(workspace.env, {"PERSONA_AVATAR": "../claude"})
    assert workspace.summary()["avatar"] == "chatgpt"
    (portraits / "chatgpt.webp").unlink()
    assert workspace.summary()["avatar"] == ""
    sw.write_env(workspace.env, {"PERSONA_AVATAR": ""})
    sw.write_persona(workspace.home, "gamer", name="Mira", lang="en")
    assert workspace.summary()["avatar"] == ""


def test_unknown_provider_or_insecure_remote_url_is_rejected(client):
    for fields in ({"provider": "unknown"}, {"baseUrl": "http://remote.example/v1"},
                   {"baseUrl": "https://user:password@remote.example/v1"}):
        response = client.post("/api/config", headers=HEADERS, json={"apiKey": "test", **fields})
        assert response.status_code == 400


def test_changing_the_api_endpoint_never_sends_the_saved_key(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "old-key", "LLM_BASE_URL": "https://api.deepseek.com"})
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: pytest.fail("must not send a saved key to a new endpoint"))
    response = client.post("/api/config", headers=HEADERS, json={"baseUrl": "https://new.example/v1"})
    # Said as such: the saved key stays with the address it was saved for.
    assert response.status_code == 400 and response.json()["error"] == "key_again"


def test_large_and_malformed_posts_are_rejected(client):
    assert client.post("/api/config", headers=HEADERS, content="x" * (welcome.MAX_BODY + 1)).status_code == 413
    assert client.post("/api/config", headers=HEADERS, content="[]").status_code == 400
    assert client.post("/api/config", headers=HEADERS, content="{").status_code == 400


def _managed(workspace, monkeypatch, template=None):
    """A managed AstrBot that is already installed, with a fixed template."""
    data = welcome.AstrBotInstallation(workspace.home).root / "data"
    data.mkdir(parents=True)
    sw._write_json(data / "cmd_config.json", {"platform": []})
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "existing-token"})
    monkeypatch.setattr(welcome, "install_astrbot", lambda home, **kw: data)
    monkeypatch.setattr(conn, "astrbot_template", lambda installation, kind: dict(template or {}))
    return data


def test_connecting_requires_the_scope_and_valid_fields_before_any_work(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key"})
    jobs = []
    monkeypatch.setattr(workspace, "_job", lambda *args: jobs.append(args))
    url = "/api/platforms/connect"
    telegram = {"platform": "telegram", "values": {"telegram_token": "bot:token"}}
    assert client.post(url, headers=HEADERS, json=telegram).json()["error"] == "permission_required"
    for payload, error in (({"platform": "nowhere"}, "invalid_platform"),
                           ({"platform": "telegram", "values": {}}, "field_required"),
                           ({"platform": "mattermost", "values": {"mattermost_url": "ftp://x",
                                                                 "mattermost_bot_token": "t"}},
                            "invalid_field")):
        response = client.post(url, headers=HEADERS, json={**payload, "allowConversations": True})
        assert response.status_code == 400 and response.json()["error"] == error
    assert jobs == []
    response = client.post(url, headers=HEADERS, json={**telegram, "allowConversations": True})
    assert response.status_code == 200
    workspace._future.result(timeout=5)
    assert jobs == [("connect", conn.platform("telegram"), {"telegram_token": "bot:token"})]
    assert client.post(url, headers=HEADERS, json={"platform": "weixin_oc", "allowConversations": True}
                       ).status_code == 200
    workspace._future.result(timeout=5)
    assert jobs[-1] == ("scan", conn.platform("weixin_oc"))
    # QQ scans unless the page says the values were pasted; WeChat has nothing to paste.
    assert client.post(url, headers=HEADERS, json={"platform": "qq_official", "allowConversations": True}
                       ).status_code == 200
    workspace._future.result(timeout=5)
    assert jobs[-1] == ("scan", conn.platform("qq_official"))
    pasted = {"platform": "qq_official", "mode": "paste", "values": {"appid": "102", "secret": "s"},
              "allowConversations": True}
    assert client.post(url, headers=HEADERS, json=pasted).status_code == 200
    workspace._future.result(timeout=5)
    assert jobs[-1] == ("connect", conn.platform("qq_official"), {"appid": "102", "secret": "s"})
    response = client.post(url, headers=HEADERS, json={"platform": "weixin_oc", "mode": "paste",
                                                        "allowConversations": True})
    assert response.status_code == 400 and response.json()["error"] == "invalid_platform"


def test_a_wechat_scan_stores_the_token_where_the_page_never_returns_it(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    # A WeChat bot connected through AstrBot before is handed over, not polled twice.
    conn.save_entry(data, {"id": "weixin_oc", "type": "weixin_oc", "enable": True})
    from persona_agent.direct import weixin

    async def login(client, show):
        show("https://scan.example/q")
        assert workspace.job["stage"] == "scan"
        assert workspace.job["qrImage"].startswith("data:image/png;base64,")
        return {"weixin_oc_token": "wx-private-token", "weixin_oc_account_id": "b@im.bot"}
    monkeypatch.setattr(weixin, "login", login)
    workspace.job = {"state": "working", "stage": "prepare", "platform": "weixin_oc"}
    workspace._scan_direct(conn.platform("weixin_oc"))
    assert direct_base.load_credentials(workspace.home)["weixin_oc"]["weixin_oc_token"] == "wx-private-token"
    assert conn.connected(data) == []
    summary = workspace.summary()
    assert summary["platforms"] == ["weixin_oc"] and summary["platformStatus"]["weixin_oc"] == "paused"
    assert "wx-private-token" not in json.dumps(summary)


def test_a_qq_scan_keeps_the_bound_bot_and_hands_it_over_from_astrbot(workspace, monkeypatch):
    data = _managed(workspace, monkeypatch)
    conn.save_entry(data, {"id": "qq_official", "type": "qq_official", "enable": True})
    from persona_agent.direct import qq

    async def bind(client, show):
        show("https://q.qq.com/qqbot/openclaw/connect.html?task_id=t1&_wv=2")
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

    async def login(client, show):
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
    summary = workspace.summary()
    assert summary["platforms"] == ["telegram"] and summary["platformStatus"] == {"telegram": "running"}


def test_a_direct_platform_refused_up_front_is_never_stored(workspace, monkeypatch):
    _direct_job(workspace, monkeypatch, FakeDirect(direct_base.Refused("token_rejected")), iter([]))
    workspace.start_job("connect", "telegram", {"telegram_token": "123:abc"})
    workspace._future.result(timeout=5)
    assert workspace.job["error"] == "token_rejected"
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
    assert workspace.summary()["platforms"] == [kind]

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
        show("https://www.twitch.tv/activate?public=true&device-code=ABCDEFGH")
        assert workspace.job["stage"] == "scan" and workspace.job["qrUrl"].endswith("ABCDEFGH")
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
    assert workspace.job["error"] == "channel_not_found"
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
    assert workspace.summary()["platforms"] == ["telegram", "discord"]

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
          workspace.job == {"state": "idle", "stage": "", "error": ""}, str(workspace.job))
    check("nothing half-made is left", not (installation.tools / "envs").exists())
    check("and nothing was connected", workspace.summary()["platforms"] == [])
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
          workspace.job["state"] == "ready" and workspace.summary()["platforms"] == ["kook"], str(workspace.job))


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
    monkeypatch.setattr(welcome, "_connector_type", lambda: Connector)
    import asyncio
    answer = asyncio.run(workspace.chat("hello"))
    assert answer["reply"] == "hello"
    assert [(m["role"], m["text"]) for m in answer["messages"]] == [("user", "hello"), ("assistant", "hello")]
    assert events[0]["platform"] == "browser" and events[0]["conversation_type"] == "dm"
    # The page pulls the outbox for its own chat under its own connector id.
    assert events[0]["capabilities"] == ["outbox"] and events[0]["reply_handle"] == workspace._conversation
    from persona_agent.server import _validate_event_payload
    assert _validate_event_payload(events[0], connector=True)
    assert workspace.history()["messages"][-1] == {"role": "assistant", "text": "hello", "seq": 2}
    restored = welcome.Workspace(workspace.home)
    try:
        assert restored._conversation == workspace._conversation
        assert restored.history() == workspace.history()
        restored.reset_chat()
        assert restored.history()["messages"] == []
        assert restored.history()["chat"] != workspace.history()["chat"]
        assert restored._conversation != workspace._conversation
    finally:
        restored.close()


def test_a_memory_answer_is_marked_and_a_forget_takes_the_words_off_the_page(workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "token",
                                 "PERSONA_NAME": "Mira", "AGENT_LANG": "en"})
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    answers = {"my sister lives in Denver": ["nice city"], "the weather is fine": ["it is"],
               "Mira, what do you remember": ["Here's what I remember:", "you said: my sister lives in Denver"],
               "Mira, forget Denver": ["forgotten"], "Mira, forget Paris": ["nothing matching to forget"]}
    class Connector:
        def __init__(self, *args, **kwargs):
            pass
        async def send_event(self, event):
            return {"replies": [{"type": "text", "text": t} for t in answers[event["text"]]]}
    monkeypatch.setattr(welcome, "_connector_type", lambda: Connector)
    calls = []
    async def activity_call(method, path, **kwargs):
        calls.append((path, kwargs.get("json")))
        return {"ok": True}
    monkeypatch.setattr(workspace, "_activity_call", activity_call)
    import asyncio
    for text in ("my sister lives in Denver", "the weather is fine"):
        assert "command" not in asyncio.run(workspace.chat(text))["messages"][-1]
    recall = asyncio.run(workspace.chat("Mira, what do you remember"))
    assert [m.get("command") for m in recall["messages"] if m["role"] == "assistant"] == ["recall", "recall"]
    # Nothing was forgotten: nothing leaves the page.
    kept = asyncio.run(workspace.chat("Mira, forget Paris"))
    assert "forgotLines" not in kept and not calls
    gone = asyncio.run(workspace.chat("Mira, forget Denver"))
    texts = [m["text"] for m in workspace.history()["messages"]]
    # The message and its reply go; the recall answer quoting it goes whole, heading and
    # question included; the command and its answer stay.
    assert texts == ["the weather is fine", "it is", "Mira, forget Paris",
                     "nothing matching to forget", "Mira, forget Denver", "forgotten"]
    assert gone["forgotLines"] == 5 and gone["messages"] == workspace.history()["messages"]
    assert calls == [("/api/dashboard/memory/forget_recent", {"conv": workspace._page_key(), "query": "Denver"})]
    assert "Denver" not in (workspace.home / "runtime" / "desktop" / "browser-chat.json").read_text(
        encoding="utf-8").replace("forget Denver", "")


def test_recent_lines_lose_the_forgotten_words():
    from persona_agent import dashboard, decision_log
    log = decision_log.DecisionLog()
    log.record("c", "called", True, "addressed", "my sister lives in Denver", answered="nice")
    log.record("c", "called", True, "addressed", "the weather", answered="fine")
    assert log.drop_where("c", dashboard.forget_hit("denver")) == 1
    assert [r["excerpt"] for r in log.recent("c")] == ["the weather"]
    # Whole words in a spaced script, a substring in CJK.
    assert not dashboard.forget_hit("tea")("a steak") and dashboard.forget_hit("雾蓝")("颜色是雾蓝色")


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
    assert workspace.job == {"state": "ready", "stage": "ready", "error": "", "action": "connect",
                             "platform": "kook"}
    assert workspace.summary()["platforms"] == ["kook"]


def test_a_refused_direct_platform_shows_as_failed_even_after_the_runner_exits(workspace, monkeypatch):
    direct_base.save_credentials(workspace.home, "telegram", {"telegram_token": "t"})
    direct_base.save_credentials(workspace.home, "discord", {"discord_token": "d"})
    direct_base.Status(workspace.home).set("telegram", "refused", "token_rejected")
    monkeypatch.setattr(workspace.services, "running", lambda name: False)
    assert workspace.summary()["platformStatus"] == {"telegram": "failed", "discord": "paused"}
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


def test_features_keep_keys_out_of_state_and_never_forward_one(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "chat-key", "LLM_BASE_URL": "https://api.example.com/v1"})
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)
    url = "/api/features"
    state = client.post(url, headers=HEADERS, json={
        "search": {"tavilyKey": "tvly-secret"},
        "vision": {"enabled": True, "model": "vl-model", "sameAsChat": True},
        "proactive": {"enabled": True, "platforms": ["qq_official"]}}).json()
    values = workspace.config()
    assert values["TAVILY_API_KEY"] == "tvly-secret" and values["VISION_API_KEY"] == "chat-key"
    assert values["VISION_BASE_URL"] == "https://api.example.com/v1" and values["PROACTIVE_PLATFORMS"] == "qq_official"
    assert state["features"]["vision"] == {"enabled": True, "model": "vl-model", "sameAsChat": True,
                                           "baseUrl": "", "keyHint": ""}
    assert state["features"]["search"] == "tavily" and state["features"]["proactive"]["enabled"]
    assert "tvly-secret" not in json.dumps(state) and "chat-key" not in json.dumps(state)
    # Another vision address never gets the saved key: a blank key there is refused.
    response = client.post(url, headers=HEADERS, json={
        "vision": {"enabled": True, "model": "vl", "baseUrl": "https://other.example.com/v1", "apiKey": ""}})
    assert response.status_code == 400 and response.json()["error"] == "key_required"
    for bad, error in (({"vision": {"enabled": True, "model": "vl", "baseUrl": "http://remote.example.com",
                                    "apiKey": "k"}}, "https_required"),
                       ({"vision": {"enabled": True, "model": ""}}, "model_required"),
                       ({"proactive": {"platforms": ["nowhere"]}}, "invalid_feature"),
                       ({"search": {"tavilyKey": "has space"}}, "invalid_feature")):
        response = client.post(url, headers=HEADERS, json=bad)
        assert response.status_code == 400 and response.json()["error"] == error, bad
    # dotenv would expand ${...} into another setting, the chat key included.
    for bad, error in (({"search": {"tavilyKey": "${LLM_API_KEY}"}}, "invalid_feature"),
                       ({"vision": {"enabled": True, "model": "vl", "baseUrl": "https://x.example/v1",
                                    "apiKey": "${LLM_API_KEY}"}}, "invalid_feature")):
        response = client.post(url, headers=HEADERS, json=bad)
        assert response.status_code == 400 and response.json()["error"] == error, bad
    response = client.post("/api/config", headers=HEADERS, json={"apiKey": "k", "name": "${LLM_API_KEY}"})
    assert response.status_code == 400 and response.json()["error"] == "invalid_character"
    cleared = client.post(url, headers=HEADERS, json={"search": {"clear": True}}).json()
    assert cleared["features"]["search"] == "free" and not cleared["features"]["vision"]["enabled"]
    assert workspace.config()["VISION_API_KEY"] == "chat-key"   # off keeps the key for next time


def test_both_saves_judge_a_base_url_in_one_place(client, workspace, monkeypatch):
    judged = []
    real = welcome._endpoint
    monkeypatch.setattr(welcome, "_endpoint", lambda value: judged.append(value) or real(value))
    monkeypatch.setattr(workspace, "_restart_agent", lambda: None)

    def chat(base):
        return client.post("/api/config", headers=HEADERS, json={"apiKey": "k", "baseUrl": base})

    def vision(base):
        return client.post("/api/features", headers=HEADERS, json={
            "vision": {"enabled": True, "model": "vl", "baseUrl": base, "apiKey": "vk"}})
    saved = [chat(" https://api.example.com/v1/ "), vision("https://vision.example.com/v1/")]
    check("both addresses are accepted", [r.status_code for r in saved] == [200, 200], saved[0].text + saved[1].text)
    check("and each save asked the one judge",
          judged == ["https://api.example.com/v1/", "https://vision.example.com/v1/"], str(judged))
    values = workspace.config()
    check("the chat address is kept as typed", values["LLM_BASE_URL"] == "https://api.example.com/v1/",
          values["LLM_BASE_URL"])
    check("the vision address loses its last slash", values["VISION_BASE_URL"] == "https://vision.example.com/v1",
          values["VISION_BASE_URL"])
    for bad, error in (("ftp://files.example/v1", "invalid_url"), ("https://user:pw@api.example/v1", "invalid_url"),
                       ("https://api.example/${LLM_API_KEY}", "invalid_url"),
                       ("http://remote.example/v1", "https_required")):
        answers = [save(bad).json().get("error") for save in (chat, vision)]
        check(f"both saves refuse {bad} the same way", answers == [error, error], str(answers))
    check("a model on this computer may use http", chat("http://localhost:11434/v1").status_code == 200
          and vision("http://127.0.0.1:11434/v1").status_code == 200)


def test_the_page_and_the_direct_connectors_load_one_sdk(monkeypatch):
    check("the page talks through the bundled connector", welcome._connector_type().__name__ == "Connector")

    class Marker:
        pass
    monkeypatch.setattr(direct_base, "sdk", lambda: types.SimpleNamespace(Connector=Marker))
    check("which it gets from the loader the direct connectors use", welcome._connector_type() is Marker)


def _activity_service(workspace, monkeypatch, handler):
    """The character service's Activity API, answered by `handler`."""
    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    monkeypatch.setattr(welcome.httpx, "AsyncClient",
                        lambda **kw: REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler), **kw))
    runtime = workspace.home / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime / "dashboard.token").write_text("service-token\n", encoding="utf-8")


CONVERSATION = {
    "id": "telegram:-100", "platform": "telegram", "kind": "group",
    "observing": [{"id": "abc123", "type": "preference_pair", "reply": "dune again", "better": "paddington 2",
                   "lesson": "Priya hates rewatching Dune.", "created": 5.0, "actions": ["promote", "reject"],
                   "checklist": {"rules": []}, "evidence": [{"speaker": "Priya"}, {"speaker": "Priya"}, {"speaker": ""}],
                   "standing": {"stage": "observing", "reason": "Priya alone asked for it.", "expires": 9.0,
                                "secret": "x"}, "by": None}],
    "learned": [{"id": "def456", "type": "positive_example", "reply": "fair", "better": "",
                 "created": 4.0, "actions": ["rollback"], "evidence": [], "history": [{"state": "x"}],
                 "standing": None, "by": {"by": "character", "why": "It fits.", "judge": "j"}}],
    "past": [{"id": "old", "type": "preference_pair"}],
    "memories": [{"text": "match night at Sam's", "by": "Sam", "time": 3.0, "auto": False}],
    "decisions": [{"ts": 2.0, "mode": "called", "spoke": True, "reason": "addressed", "excerpt": "sure",
                   "answered": "Nova?", "sender": "Alex", "count": 1},
                  {"ts": 1.0, "mode": "", "spoke": False, "reason": "below the trigger count",
                   "excerpt": "lol", "answered": "", "sender": "Sam", "count": 3}],
}


def test_activity_reads_the_service_with_its_token_and_keeps_only_what_the_view_shows(client, workspace,
                                                                                      monkeypatch):
    seen = []
    def handler(request):
        seen.append(request)
        if request.url.path == "/api/dashboard/conversations":
            return httpx.Response(200, json={"conversations": [
                {"id": "telegram:-100", "platform": "telegram", "kind": "group", "last_activity": 9.0,
                 "memories": 1, "learned": 1, "observing": 1, "latest": 7.0},
                {"id": "private:browser:x", "platform": "browser", "kind": "dm", "last_activity": 8.0,
                 "memories": 0, "learned": 0, "observing": 0, "latest": 0}]})
        return httpx.Response(200, json=CONVERSATION)
    _activity_service(workspace, monkeypatch, handler)
    listed = client.get("/api/activity", headers=HEADERS).json()
    assert listed["running"] and not listed["off"]
    assert [c["id"] for c in listed["chats"]] == ["telegram:-100", "private:browser:x"]
    assert listed["chats"][0] == {"id": "telegram:-100", "platform": "telegram", "kind": "group",
                                  "last": 9.0, "observing": 1, "learned": 1, "latest": 7.0, "notes": 1,
                                  "current": False}
    # A page chat "New chat" left behind is told from the one in the Chat view.
    assert listed["chats"][1]["current"] is False
    workspace._conversation = "x"
    assert [c["current"] for c in client.get("/api/activity", headers=HEADERS).json()["chats"]] == [False, True]
    chat = client.get("/api/activity/chat", params={"id": "telegram:-100"}, headers=HEADERS).json()
    assert seen[-1].url.params["id"] == "telegram:-100"
    assert all(r.headers["x-personagent-dashboard-token"] == "service-token" for r in seen)
    # Observed items are only read: no decision reaches the view, and nothing is "review".
    assert "review" not in chat
    assert chat["observing"] == [{"id": "abc123", "kind": "wording", "said": "dune again", "better": "paddington 2",
                                  "lesson": "Priya hates rewatching Dune.", "when": 5.0, "from": ["Priya"], "actions": [],
                                  "standing": {"stage": "observing", "reason": "Priya alone asked for it.",
                                               "expires": 9.0}}]
    assert chat["learned"][0]["kind"] == "repeat" and chat["learned"][0]["actions"] == ["rollback"]
    assert chat["learned"][0]["by"] == {"by": "character", "why": "It fits."}
    assert chat["notes"] == [{"text": "match night at Sam's", "by": "Sam", "about": "", "when": 3.0,
                              "id": "", "conv": "", "born": 0, "used": 0, "saidBy": "",
                              "checked": 0, "refs": 0}]
    assert chat["thread"] is None and chat["events"] == chat["removed"] == [] and chat["status"] is None
    assert chat["log"] is None
    # Oldest first, like a chat; the service lists newest first.
    assert [r["text"] for r in chat["recent"]] == ["lol", "sure"] and chat["recent"][0]["count"] == 3
    assert "checklist" not in json.dumps(chat) and "past" not in chat and "history" not in json.dumps(chat)


def test_activity_shows_the_chat_record_and_each_items_evidence(client, workspace, monkeypatch):
    seen = []
    def handler(request):
        seen.append(request)
        if request.url.path == "/api/dashboard/memory/evidence":
            if request.url.params["id"] == "gone":
                return httpx.Response(409, json={"error": "gone", "code": "already_forgotten"})
            return httpx.Response(200, json={"refs": 3, "on": True, "lines": [
                {"seq": 4, "t": 10.0, "name": "you", "self": False, "text": "I moved to Lyon"},
                {"seq": 5, "t": 11.0, "name": "Nova", "self": True, "text": "Lyon, nice"}]})
        return httpx.Response(200, json={
            **CONVERSATION, "id": "private:browser:x", "platform": "browser", "kind": "dm",
            "memories": [{"text": "lives in Lyon", "about": "you", "refs": [4, 5], "checked": 12.0}],
            "episodes": [{"id": "e1", "text": "moved", "t0": 1.0, "t1": 2.0, "refs": [4]}],
            "log": {"on": True, "days": 30, "lines": 9, "first_at": 1.0}})
    _activity_service(workspace, monkeypatch, handler)
    chat = client.get("/api/activity/chat", params={"id": "private:browser:x"}, headers=HEADERS).json()
    assert (chat["notes"][0]["checked"], chat["notes"][0]["refs"], chat["events"][0]["refs"]) == (12.0, 2, 1)
    assert chat["log"] == {"on": True, "days": 30, "lines": 9, "first": 1.0}
    shown = client.get("/api/activity/evidence", headers=HEADERS, params={
        "chat": "private:browser:x", "conv": "private:browser:x", "kind": "note", "id": "n1"}).json()
    assert dict(seen[-1].url.params) == {"conv": "private:browser:x", "kind": "note", "id": "n1"}
    # The page's own person is "you" on the page, the character's lines are marked as its own.
    assert shown == {"refs": 3, "on": True, "lines": [
        {"when": 10.0, "text": "I moved to Lyon", "name": "", "you": True},
        {"when": 11.0, "text": "Lyon, nice", "name": "Nova", "character": True}]}
    gone = client.get("/api/activity/evidence", headers=HEADERS, params={
        "chat": "private:browser:x", "kind": "note", "id": "gone"})
    assert gone.status_code == 400 and gone.json()["error"] == "activity_changed"
    for bad in ({"chat": "", "kind": "note", "id": "n1"}, {"chat": "x", "kind": "core", "id": "n1"},
                {"chat": "x", "kind": "note", "id": ""}, {"chat": "x", "kind": "note", "id": "n" * 129}):
        before = len(seen)
        response = client.get("/api/activity/evidence", headers=HEADERS, params=bad)
        assert response.status_code == 400 and len(seen) == before, bad
    assert client.get("/api/activity/evidence", params={"chat": "x", "kind": "note", "id": "n1"}).status_code == 403


def test_activity_decisions_go_to_the_service_as_writes_and_come_back_as_the_chat(client, workspace,
                                                                                monkeypatch):
    writes = []
    def handler(request):
        if request.method == "POST":
            writes.append(request)
            if "/stale/" in request.url.path:
                return httpx.Response(409, json={"error": "cannot", "code": "illegal_transition"})
            return httpx.Response(200, json={"ok": True})
        return httpx.Response(200, json=CONVERSATION)
    _activity_service(workspace, monkeypatch, handler)
    url = "/api/activity/decide"
    chat = client.post(url, headers=HEADERS, json={"id": "abc123", "action": "rollback",
                                                   "chat": "telegram:-100"}).json()
    assert chat["id"] == "telegram:-100"
    request = writes[-1]
    assert request.url.path == "/api/dashboard/candidates/abc123/rollback"
    assert request.headers["x-personagent-dashboard"] == "1"
    assert request.headers["content-type"] == "application/json"
    assert json.loads(request.content) == {"reason": "local page"}
    response = client.post(url, headers=HEADERS, json={"id": "stale", "action": "rollback", "chat": "telegram:-100"})
    assert response.status_code == 400 and response.json()["error"] == "activity_changed"
    # Nobody confirms what the character learns: the view keeps only Undo.
    for bad in ({"id": "abc123", "action": "promote", "chat": "x"}, {"id": "abc123", "action": "replace", "chat": "x"},
                {"id": "abc123", "action": "reject", "chat": "x"}, {"id": "abc123", "action": "delete", "chat": "x"},
                {"id": "../x", "action": "rollback", "chat": "x"}, {"id": "abc123", "action": "rollback", "chat": ""}):
        response = client.post(url, headers=HEADERS, json=bad)
        assert response.status_code == 400 and response.json()["error"] == "invalid_chat", bad
    assert len(writes) == 2   # nothing invalid is ever written


def test_activity_says_when_the_service_is_not_running_or_turned_off(client, workspace, monkeypatch):
    monkeypatch.setattr(workspace.services, "running", lambda name: False)
    assert client.get("/api/activity", headers=HEADERS).json() == {"running": False, "off": False, "chats": []}
    _activity_service(workspace, monkeypatch, lambda request: httpx.Response(404, json={"detail": "Not Found"}))
    assert client.get("/api/activity", headers=HEADERS).json() == {"running": True, "off": True, "chats": []}
    _activity_service(workspace, monkeypatch, lambda request: httpx.Response(403, json={"code": "wrong_token"}))
    response = client.get("/api/activity", headers=HEADERS)
    assert response.status_code == 400 and response.json()["error"] == "activity_unavailable"
    assert client.get("/api/activity").status_code == 403


def test_the_state_says_when_the_running_character_cannot_reach_its_model(client, workspace, monkeypatch):
    monkeypatch.setattr(workspace.services, "running", lambda name: False)
    assert client.get("/api/state", headers=HEADERS).json()["modelUnreachable"] is False
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(200, json={"model_unreachable": True})
    _activity_service(workspace, monkeypatch, handler)
    assert client.get("/api/state", headers=HEADERS).json()["modelUnreachable"] is True
    assert seen == ["/api/dashboard/model"]
    # Activity switched off: nothing to say, so no warning.
    _activity_service(workspace, monkeypatch, lambda request: httpx.Response(404, json={"detail": "Not Found"}))
    assert client.get("/api/state", headers=HEADERS).json()["modelUnreachable"] is False


def test_activity_can_start_the_character_without_a_message(client, workspace, monkeypatch):
    sw.write_env(workspace.env, {"LLM_API_KEY": "k"})
    started = []
    monkeypatch.setattr(workspace.services, "start_agent", lambda: started.append(1))
    assert client.post("/api/activity/start", headers=HEADERS, json={}).json() == {"ok": True}
    assert started == [1]

    def broken():
        raise RuntimeError("agent exited")
    monkeypatch.setattr(workspace.services, "start_agent", broken)
    response = client.post("/api/activity/start", headers=HEADERS, json={})
    assert (response.status_code, response.json()) == (502, {"error": "agent_failed"})
    assert client.post("/api/activity/start", json={}).status_code == 403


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


def test_memory_forget_restore_and_forget_chat_go_to_the_service(client, workspace, monkeypatch):
    writes = []
    def handler(request):
        if request.method == "POST":
            body = json.loads(request.content)
            writes.append((request.url.path, body))
            if body.get("tid") == "r00000000aa":
                return httpx.Response(409, json={"code": "already_exists"})
            if body.get("tid") == "r00000000bb":
                return httpx.Response(404, json={"code": "restore_gone"})
            if request.url.path.endswith("/forget_chat"):
                return httpx.Response(200, json={"ok": True, "forgotten": 4})
            return httpx.Response(200, json={"ok": True, "tid": "r1234567890"})
        return httpx.Response(200, json=CONVERSATION)
    _activity_service(workspace, monkeypatch, handler)
    done = client.post("/api/activity/forget", headers=HEADERS,
                       json={"chat": "telegram:-100", "kind": "episode", "id": "e0123456789"}).json()
    assert done["tid"] == "r1234567890" and done["chat"]["id"] == "telegram:-100"
    assert writes[-1] == ("/api/dashboard/memory/forget",
                          {"conv": "telegram:-100", "kind": "episode", "id": "e0123456789"})
    back = client.post("/api/activity/restore", headers=HEADERS, json={"chat": "telegram:-100", "tid": "r1234567890"})
    assert back.json()["id"] == "telegram:-100" and writes[-1] == ("/api/dashboard/memory/restore",
                                                                  {"tid": "r1234567890"})
    for tid, code in (("r00000000aa", "activity_restore_exists"), ("r00000000bb", "activity_restore_gone")):
        r = client.post("/api/activity/restore", headers=HEADERS, json={"chat": "telegram:-100", "tid": tid})
        assert r.status_code == 400 and r.json()["error"] == code
    count = len(writes)
    for path, bad in (("forget", {"chat": "telegram:-100", "kind": "everything", "id": "x"}),
                      ("restore", {"chat": "telegram:-100", "tid": "../r1"}),
                      ("restore", {"chat": "", "tid": "r1234567890"}),
                      ("forget_chat", {"chat": ""})):
        r = client.post(f"/api/activity/{path}", headers=HEADERS, json=bad)
        assert r.status_code == 400 and r.json()["error"] == "invalid_chat", bad
    assert len(writes) == count   # nothing invalid is ever written
    other = client.post("/api/activity/forget_chat", headers=HEADERS, json={"chat": "telegram:-100"}).json()
    assert other == {"ok": True, "forgotten": 4}
    assert writes[-1] == ("/api/dashboard/memory/forget_chat", {"conv": "telegram:-100"})
    # This page's own chat is forgotten whole, then starts anew.
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    before = workspace._page_key()
    own = client.post("/api/activity/forget_chat", headers=HEADERS, json={"chat": before}).json()
    assert own == {"ok": True, "forgotten": 4} and workspace._page_key() != before
    # With the chats "New chat" left behind, which are still recalled here.
    assert writes[-1] == ("/api/dashboard/memory/forget_chat", {"conv": before, "earlier_page": True})


def _table(js, code, name):
    """One `  <code>: {` table of `key: "sentence",` lines in a script, or {}."""
    start = js.find(f"\n  {code}: {{\n")
    if start < 0:
        return {}
    block = js[start:js.index("\n  },\n", start)]
    found = re.findall(r'^ {4}(\w+):\s*("(?:[^"\\]|\\.)*"),?$', block, re.M)
    assert len(found) == len(re.findall(r"^ {4}\w+:", block, re.M)), f"{name}: a {code} line the page test cannot read"
    return {key: json.loads(value) for key, value in found}


def _page_strings(code):
    """The page's sentences in en or zh: welcome.js, the password page and every
    panel carry theirs inline, and the page OpenRouter sends a browser back to has its own."""
    from persona_agent.panels import signin

    scripts = [welcome.ASSETS / "welcome.js", welcome.ASSETS / "signin.js",
               *(welcome.ASSETS / "panels" / f"{name}.js" for name in welcome.PANELS)]
    strings = {f"signin_page_{key}": pair[code == "zh"] for key, pair in signin.PAGE_TEXT.items()}
    for script in scripts:
        table = _table(script.read_text(encoding="utf-8"), code, script.name)
        again = strings.keys() & table.keys()
        assert not again, f"{script.name} repeats {sorted(again)}"
        strings.update(table)
    return strings


def test_every_panel_has_its_module_its_script_and_its_stylesheet(client):
    import importlib

    for name in welcome.PANELS:
        module = importlib.import_module(f"persona_agent.panels.{name}")
        assert callable(module.mount) and isinstance(module.ERRORS, frozenset), name
        for kind in ("js", "css"):
            assert client.get(f"/assets/panels/{name}.{kind}").status_code == 200, (name, kind)
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    assert re.findall(r'/assets/panels/(\w+)\.js', html) == list(welcome.PANELS)
    for name in ("unknown.js", "health.py", "..%2Fwelcome.js", "health.js.bak"):
        assert client.get(f"/assets/panels/{name}").status_code == 404, name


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


def _fields(text):
    return set(re.findall(r"\{(\w+)\}", text))


def test_page_languages_are_listed_once_everywhere():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    menu = re.search(r'<select id="language".*?</select', html, re.S).group(0)
    assert re.findall(r'<option value="([^"]+)"', menu) == ["en", "zh", *welcome.PAGE_LANGUAGES]
    js = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    table = re.search(r"const LANGS = \{(.*?)\};", js, re.S).group(1)
    assert re.findall(r'^\s+"?([\w-]+)"?:', table, re.M) == ["en", "zh", *welcome.PAGE_LANGUAGES]
    assert _page_strings("en").keys() == _page_strings("zh").keys()


@pytest.mark.parametrize("code", welcome.PAGE_LANGUAGES)
def test_each_page_language_translates_known_strings_with_their_fields(client, code):
    data = json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
    english = _page_strings("en")
    assert set(data) == {"strings", "catalog"}
    # A string a translation lacks shows in English, so a subset is enough;
    # an unknown key or a lost {field} is a mistake.
    assert set(data["strings"]) <= set(english)
    for key, text in data["strings"].items():
        assert isinstance(text, str) and text.strip(), key
        assert _fields(text) == _fields(english[key]), key
    catalog = _catalog_english(client)
    assert set(data["catalog"]) <= catalog
    for source, text in data["catalog"].items():
        assert isinstance(text, str) and text.strip(), source


@pytest.mark.parametrize("code", welcome.PAGE_LANGUAGES)
def test_every_learning_sentence_is_translated(code):
    """What says where a learned item stands never falls back to English."""
    data = json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))["strings"]
    english = _page_strings("en")
    wanted = {k for k in english if k.startswith(("activity", "learned_", "practice_held"))
              or k.startswith(("tuning_f_promote", "tuning_h_promote"))}
    assert sorted(wanted - set(data)) == []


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
    if code in ("en", "zh"):
        strings = _page_strings(code)
    else:
        strings = json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))["strings"]
    # A new chat on a platform that asks for approval does wait for the admin: those sentences say so.
    about_chats = ("approval", "reach_approval", "reach_dm_approval", "reach_channels_approval",
                   "tuning_h_access_approval_platforms")
    found = [(key, text) for key, text in strings.items()
             if not key.startswith(about_chats)
             and any(phrase in text.lower() for phrase in WAITS_FOR_THE_READER[code])]
    assert found == []


def _recorded_reasons() -> set[str]:
    """Every reason the code can hand decision_log, read from the source."""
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
                if (getattr(func, "attr", "") == "record" and len(node.args) >= 4
                        and getattr(getattr(func, "value", None), "id", "") == "decision_log"):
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


def _reason_map() -> dict[str, str]:
    js = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    block = re.search(r"const REASONS = \{(.*?)\};", js, re.S).group(1)
    return dict(re.findall(r'^\s+"?([\w ]+?)"?: "(r_\w+)",', block, re.M))


def test_every_reason_the_service_records_reads_as_a_sentence_in_every_language():
    recorded = _recorded_reasons()
    assert {"model failed", "blocked", "delivery failed", "proactive", "passed",
            "below the trigger count", "sleep window", "sticky call"} <= recorded, recorded
    mapped = _reason_map()
    assert recorded <= set(mapped), sorted(recorded - set(mapped))
    assert "answered together" in mapped
    keys = set(mapped.values()) | {"r_other", "chatViaCoding", "vision_unsupported"}
    for code in ("en", "zh"):
        assert not keys - set(_page_strings(code)), (code, keys - set(_page_strings(code)))
    for code in welcome.PAGE_LANGUAGES:
        strings = json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))["strings"]
        missing = {k for k in keys if not strings.get(k, "").strip()}
        assert not missing, (code, missing)


def test_page_language_files_are_served_and_nothing_else(client):
    for code in welcome.PAGE_LANGUAGES:
        response = client.get(f"/assets/i18n/{code}.json")
        assert response.status_code == 200 and response.json()["strings"]
    for name in ("en.json", "zh.json", "xx.json", "ja", "ja.json.bak", "..%2Fwelcome.js", "..%2F..%2Fwelcome.py"):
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
    monkeypatch.setattr(welcome, "_vision_works", probe)
    url = "/api/features"
    refused = client.post(url, headers=HEADERS, json={"vision": {"enabled": True, "model": "text-only",
                                                                  "baseUrl": "https://v.example.com/v1",
                                                                  "apiKey": "vk"}})
    check("refused by name", refused.status_code == 400 and refused.json()["error"] == "vision_unsupported",
          refused.text)
    check("asked once with what was being saved",
          asked == [("text-only", "https://v.example.com/v1", "vk")], repr(asked))
    check("and nothing was saved", not workspace.config().get("VISION_MODEL"), repr(workspace.config()))
    saved = client.post(url, headers=HEADERS, json={"vision": {"enabled": True, "model": "vl-model",
                                                                "sameAsChat": True}})
    check("a model that can see is saved", saved.status_code == 200
          and workspace.config()["VISION_MODEL"] == "vl-model", saved.text)
    check("against the chat endpoint", asked[-1] == ("vl-model", "https://api.example.com/v1", "chat-key"))
    asked.clear()
    client.post(url, headers=HEADERS, json={"vision": {"enabled": False}})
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
    check("a passing check", welcome._vision_works("vl", "https://v.example/v1", "vk") is True)
    check("it saw the values given", seen == [("vl", "https://v.example/v1", "vk")], repr(seen))
    check("and the environment is as it was", os.environ.get("VISION_MODEL") == "before"
          and "VISION_API_KEY" not in os.environ)

    def failing():
        raise OSError("HTTP Error 400: model does not support image input")
    monkeypatch.setattr(health, "check_vision", failing)
    check("a refusal is a no", welcome._vision_works("vl", "https://v.example/v1", "vk") is False)


@pytest.mark.parametrize("answer, sees", [
    ("Red", True), ("red.", True), ("The square is red.", True), ("红色", True), ("赤", True),
    ("Rot", True), ("rouge", True), ("빨간색", True), ("красный", True),
    ("fake-model", False), ("hello there", False), ("Blue", False), ("", False),
    ("I cannot see images.", False)])
def test_the_vision_probe_passes_only_an_answer_that_names_the_colour(monkeypatch, answer, sees):
    """Any answer used to pass, so a gateway that drops the picture was saved as working."""
    from persona_agent import health

    monkeypatch.setattr(health, "check_vision", lambda: (True, f"redline-vl -> {answer!r}"))
    check(repr(answer), welcome._vision_works("redline-vl", "https://v.example/v1", "vk") is sees)


def _language_strings(code):
    if code in ("en", "zh"):
        return _page_strings(code)
    return json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))["strings"]


ADDED_SENTENCES = ("ariaNav", "ariaLanguage", "ariaSend", "ariaChats", "activityAdmin", "activityLearnedRetired",
                   "activityForgetOldChatAsk", "characterLang", "characterLangNote")


@pytest.mark.parametrize("code", ["en", "zh", *welcome.PAGE_LANGUAGES])
def test_what_the_page_says_about_learned_items_and_its_person_is_in_every_language(code):
    strings = _language_strings(code)
    english = _page_strings("en")
    for key in ADDED_SENTENCES:
        assert strings.get(key, "").strip(), (code, key)
    if code != "en":
        # Each a translation, except words that are the same in that language.
        same = {k for k in ("ariaNav", "ariaChats") if strings[k] == english[k]}
        assert {k for k in ADDED_SENTENCES if strings[k] == english[k]} <= same, code
    # One label per item: the panel reads the Activity view's, so its own copies are gone.
    for key in ("learned_wording", "learned_repeat", "learned_said", "learned_instead", "learned_lesson"):
        assert key not in strings, (code, key)
    # Forgetting this page's chat says what becomes of what was learned there; another chat's keeps it.
    assert strings["forgetChatAsk"] != _language_strings(code).get("activityForgetOldChatAsk")
    assert len(strings["forgetChatAsk"]) > len(strings["activityForgetOldChatAsk"])
    assert len(strings["activityForgetChatAsk"]) > len(strings["activityForgetOldChatAsk"])
    # The judge's help says an unusable answer is asked for once more.
    for key in ("tuning_h_promote_judge_enabled", "tuning_h_promote_judge_batch"):
        assert strings[key] != english[key] or code == "en"
    if code == "en":
        assert "requested once more" in strings["tuning_h_promote_judge_enabled"]
        assert "Set aside" in strings["learned_sum_idle"] and "Set aside" in strings["forgetChatAsk"]


#: What each language calls the sidebar, as in sideOpen, in the form activityNotRunning needs.
SIDEBAR = {"en": "sidebar", "zh": "侧边栏", "zh-TW": "側邊欄", "de": "Seitenleiste", "es": "barra lateral",
           "fr": "barre latérale", "ja": "サイドバー", "ko": "사이드바", "pt-BR": "barra lateral", "ru": "боковой панели"}


@pytest.mark.parametrize("code", ["en", "zh", *welcome.PAGE_LANGUAGES])
def test_a_sentence_that_sends_someone_elsewhere_names_the_place(code):
    """Settings are shown one section at a time, and the first run shows none of their names."""
    strings = _language_strings(code)
    for key in ("settings", "partCharacter", "personaTitle"):
        assert strings[key] in strings["templateNote"], (code, key)
    # The sections' names come from the page's own tables.
    assert "{features}" in strings["tuning_preset_hint"] and "{feature}" in strings["tuning_preset_hint"]
    tuning = (welcome.ASSETS / "panels" / "tuning.js").read_text(encoding="utf-8")
    assert 'features: t("featuresTitle"),' in tuning
    # No entry of the sidebar is called Chat: the character's own card opens it.
    assert SIDEBAR[code] in strings["activityNotRunning"]


def test_the_words_the_page_starts_with_are_those_of_its_english_table():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    english = _page_strings("en")
    for key in ("localReady", "trioLabel", "templateNote"):
        text = re.search(rf'data-t="{key}"[^>]*>([^<]*)<', html).group(1)
        assert unescape(text) == english[key], key
    # The portraits are offered first, the personalities under them.
    assert english["trioLabel"].startswith("Pick ") and english["trioLabel"].endswith("a personality below")
    assert html.index('data-t="trioLabel"') < html.index('id="character-details"')
    # One sentence for sending, sending again, a new chat and forgetting one: there may be nothing to send.
    assert "send" not in english["chatWait"].lower()


def test_korean_sentences_quote_in_one_way():
    assert not [key for key, text in _language_strings("ko").items() if "「" in text]


def test_every_accessible_name_follows_the_page_language():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    labelled = re.findall(r"<[a-z]+\b[^>]*\baria-label=\"[^\"]*\"[^>]*>", html)
    for tag in labelled:
        # Only a product name stays as written.
        if "Tavily" in tag:
            continue
        key = re.search(r'data-t-aria="(\w+)"', tag)
        assert key and key.group(1) in _page_strings("en"), tag
    js = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    assert 'node.setAttribute("aria-label", t(node.dataset.tAria))' in js


def _page_source():
    return (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")


def _js_block(js, start, end="\n}"):
    """The piece of the page's script from `start`, which it has once, to the next `end`."""
    assert js.count(start) == 1, start
    at = js.index(start)
    return js[at:js.index(end, at)]


def test_the_first_words_of_the_page_need_nothing_but_its_own_script():
    """Before the state and the panels' sentences are in, the page is already in its reader's language."""
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    js = _page_source()
    own = _table(js, "en", "welcome.js")
    keys = set(re.findall(r'data-t(?:-aria|-title)?="(\w+)"', html))
    # Two sections of the settings go by their panels' own titles. They show once the model is set up.
    assert keys - own.keys() == {"tools_title", "tuning_title"} <= _page_strings("en").keys()
    start = js[js.rindex("(async () => {"):]
    assert start.index("loadLang(lang)") < start.index("renderText();") < start.index('api("state")')
    # Until then the frame, the settings and the chat are not in one language's words for everyone.
    assert '<html lang="en"' in html
    # The language menu names each language in itself.
    seen = re.sub(r"<option.*?</option>", "", html[:html.index('id="activity-view"')], flags=re.S)
    assert not re.search("[\u4e00-\u9fff]", seen)


def test_the_settings_are_five_sections_and_one_form():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    js = _page_source()
    view = html[html.index('id="setup-view"'):html.index('id="chat-view"')]
    parts = ["model", "character", "features", "tools", "advanced"]
    assert re.findall(r'class="setup-nav-item" data-part="(\w+)"', view) == parts
    # The first run has one more, for the page's language, which is no part of the settings' own list.
    language, *sections = re.split(r'<section class="setup-section" ', view)[1:]
    assert language.startswith('data-part="language"') and "hidden" in language[:language.index(">")].split()
    assert [re.match(r'data-part="(\w+)"', section)[1] for section in sections] == parts
    # None shows before the script says which.
    assert all("hidden" in section[:section.index(">")].split() for section in sections)
    held = dict(zip(parts, sections))
    for part, ids in {"model": ("settings-form", "provider", "api-key", "model", "base-url", "form-error", "save"),
                      "character": ("preview-avatar", "trio-row", "own-avatar", "character-name", "character",
                                    "character-lang", "character-error", "save-character", "persona-card",
                                    "cards-root", "lore-root"),
                      "features": ("features-card",), "tools": ("tools-root",),
                      "advanced": ("tuning-root",)}.items():
        for name in ids:
            assert html.count(f'id="{name}"') == 1 and f'id="{name}"' in held[part], name
    # The character's fields and its button belong to the one form under the model.
    for name in ("character-name", "character", "character-lang", "save-character"):
        tag = next(tag for tag in re.findall(r"<[^>]*>", held["character"]) if f'id="{name}"' in tag)
        assert 'form="settings-form"' in tag, name
    # What the panels put themselves beside, in this order.
    form = held["model"]
    assert form.index('class="card-heading"') < form.index('class="label-line"') < form.index('id="model"')
    sheets = re.findall(r'href="/assets/([\w/]+\.css)"', html)
    assert sheets.index("onboard.css") == sheets.index("setup.css") + 1 == sheets.index("chat.css") + 2
    assert "  showPart,\n" in js[js.index("window.PA = {"):]


def _js_object(js, name):
    block = _js_block(js, f"const {name} = {{", "\n};")
    return dict(re.findall(r"^  (\w+): (.+),$", block, re.M))


def test_a_refused_save_opens_the_section_of_the_field_it_names():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    js = _page_source()
    fields = {code: json.loads(field) for code, field in _js_object(js, "SAVE_FIELDS").items()}
    # Every code Workspace.save() refuses a value with; the rest are about no field.
    source = textwrap.dedent(inspect.getsource(welcome.Workspace.save)) + inspect.getsource(welcome._endpoint)
    refused = {part.value for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Raise)
               for part in ast.walk(node) if isinstance(part, ast.Constant) and isinstance(part.value, str)}
    assert refused - fields.keys() == {"busy", "model_unreachable", "model_limited"}
    assert fields.keys() <= refused
    for name in fields.values():
        assert html.count(f'id="{name}"') == 1, name
    failed = _js_block(js, "function saveFailed(")
    assert failed.index("showPart(part)") < failed.index("fold.open = true") < failed.index(
        "box.hidden = false") < failed.index("field.focus()")
    submit = _js_block(js, '$("settings-form").addEventListener("submit"', "\n});")
    # The buttons can be used again before one of them may take the focus.
    assert submit.rindex("labelSaves()") < submit.index("saveFailed(failure)")


def test_a_section_chosen_before_a_setup_or_a_reset_is_not_opened_after_it():
    js = _page_source()
    forget = _js_block(js, "function forgetPart(")
    assert 'if (setupPartReady !== ready) setupPart = "";' in forget
    # The one that opens in its place starts at its top.
    parts = _js_block(js, "function renderParts(")
    assert parts.index('if (open && section.hidden) $("setup-view").scrollTop = 0;') < parts.index(
        "section.hidden = !open;")
    # In the first-run card the section scrolls by itself, which it can do only once it shows.
    assert parts.index("const opened = open && section.hidden;") < parts.index(
        "section.hidden = !open;") < parts.index("if (opened) section.scrollTop = 0;")
    # The settings may stay closed from a setup to the next reset, so the state's own drawing looks too.
    for place in ("function renderParts(", "function showPart(", "function renderStatus("):
        assert "forgetPart();" in _js_block(js, place), place


def test_the_first_run_is_the_settings_form_one_step_at_a_time():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    js = _page_source()
    pane = html[html.index('class="setup-pane"'):html.index('id="chat-view"')]
    assert json.loads(re.search(r"const ONBOARD_STEPS = (\[.*?\]);", js)[1]) == ["language", "character", "model"]
    assert re.findall(r'id="onboard-step-(\w+)"', pane) == ["language", "character", "model"]
    # Outside the first run the settings show none of it.
    for kind, name in (("header", "onboard-top"), ("div", "onboard-talk"), ("footer", "onboard-foot")):
        assert pane.count(f'<{kind} class="{name}" hidden>') == 1, name
    # It is the settings' own form: no field and no save of its own.
    assert html.count('id="settings-form"') == html.count('id="save"') == 1
    assert "api/config" not in js and js.count('api("config"') == 1
    says = {part: json.loads(key) for part, key in _js_object(js, "ONBOARD_SAYS").items()}
    assert list(says) == ["language", "character", "model"]
    assert f'data-t="{says["language"]}"' in pane
    for code in ("en", "zh", *welcome.PAGE_LANGUAGES):
        assert all(_language_strings(code).get(key, "").strip() for key in says.values()), code
    # Only the page's own first view brings the card; asking for the settings leaves it for this tab.
    view = _js_block(js, "function showView(")
    assert 'next === "chat" && !state.configured && !sessionStorage.getItem(ONBOARD_SKIPPED)' in view
    assert 'else if (next === "settings") sessionStorage.setItem(ONBOARD_SKIPPED, "1");' in view
    assert view.index("setOnboarding(") < view.index("renderParts();") < view.index("focusStep();")
    leave = _js_block(js, '$("onboard-all").addEventListener("click"', "\n});")
    assert 'showView("settings")' in leave
    # Everything was reset: the first run comes up again, not the whole of the settings.
    desk = (welcome.ASSETS / "panels" / "desk.js").read_text(encoding="utf-8")
    assert re.findall(r"PA\.showView\(.*?\);", desk) == ['PA.showView("chat");']
    # A start that fails half-way does not leave the page without its sidebar.
    assert 'classList.remove("starting", "onboarding")' in js[js.rindex("(async () => {"):]


def test_the_first_run_goes_on_with_the_keyboard_and_says_where_it_is():
    js = _page_source()
    # Another step is another section, named by its number and name, and the focus goes into it.
    assert _js_block(js, "function goStep(").count("focusStep();") == 1
    assert '"aria-labelledby", `${on ? "onboard-step" : "setup-title"}-${part}`' in js
    assert 'dot.setAttribute("aria-current", "step")' in _js_block(js, "function renderStep(")
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    assert 'id="onboard-say" aria-live="polite"' in html
    # Enter in the name's box is the form's own submit: on that step it goes on and saves nothing.
    submit = _js_block(js, '$("settings-form").addEventListener("submit"', "\n});")
    onward = submit.index('if (onboarding && setupPart !== "model") return goStep(1);')
    assert submit.index("event.preventDefault();") < onward < submit.index('api("config"')
    # With no portrait on, Enter must not land on one and choose it: the name's box has the focus.
    assert '(on || (setupPart === "character" ? $("character-name") : controls[0])).focus();' in _js_block(
        js, "function focusStep(")
    # A key held down goes one step, not on through whatever the next step focuses.
    held = _js_block(js, 'document.querySelector(".setup-pane").addEventListener("keydown"', "\n});")
    assert held.index("if (event.repeat) return event.preventDefault();") < held.index("aria-pressed")


def test_the_first_run_opens_in_the_readers_language_and_keeps_it(client, workspace):
    # A copied .env.example names a language before anyone chose one.
    (workspace.home / ".env").write_text("AGENT_LANG=en\n", encoding="utf-8")
    state = client.get("/api/state", headers=HEADERS).json()
    assert (state["configured"], state["lang"]) == (False, "en")
    js = _page_source()
    start = js[js.rindex("(async () => {"):]
    assert "if (!storedLang() && state.configured && state.lang)" in start
    # Going on from the first step keeps the language, also one that was only guessed.
    step = _js_block(js, "function goStep(")
    assert step.index('if (by > 0 && setupPart === "language") keepLang();') < step.index("showPart(")
    assert "localStorage.setItem(LANG_KEY, lang)" in _js_block(js, "function keepLang(")
    change = _js_block(js, '$("language").addEventListener("change"', "\n});")
    assert change.index("lang = next;") < change.index("keepLang();")


def test_in_a_low_window_the_first_run_card_scrolls_as_a_whole():
    css = (welcome.ASSETS / "onboard.css").read_text(encoding="utf-8")
    low = css[css.rindex("@media (max-height: 520px) {"):]
    assert re.search(r"\.setup-section \{\s+flex: 1 0 auto;\s+overflow: visible;", low)
    assert re.search(r"\.setup-pane \{\s+flex: 1 0 auto;", low)
    # Centred by the settings' own rule, the top of a card higher than the window is out of every scroll's reach.
    assert re.search(r"\.onboard-root \.settings-page \{[^}]*justify-content: flex-start;", css)
    # The button stuck to the foot of the section would cover the key field where the card is small.
    sticky = css.index("position: sticky;")
    assert css.count("position: sticky;") == 1
    assert css.rindex("@media", 0, sticky) == css.index("@media (min-width: 780px) and (min-height: 740px) {")


def test_a_language_picked_in_the_first_run_keeps_what_was_filled_in():
    change = _js_block(_page_source(), '$("language").addEventListener("change"', "\n});")
    # A character's language chosen by hand stays; one that only followed the page follows it again.
    assert change.index('const followed = $("character-lang").value === lang;') < change.index("lang = next;")
    assert "if (!state.configured && followed) {" in change and "characterLangChanged();" in change


def test_what_sends_the_reader_to_the_model_opens_its_section():
    panels = welcome.ASSETS / "panels"
    health = (panels / "health.js").read_text(encoding="utf-8")
    opened = _js_block(health, "function openModel(", "\n  }")
    assert opened.index('PA.showView("settings")') < opened.index('PA.showPart("model")')
    assert health.count('PA.showView("settings")') == 1
    assert health.count('addEventListener("click", openModel)') == 2
    practice = (panels / "practice.js").read_text(encoding="utf-8")
    opened = _js_block(practice, 'groupSettings.addEventListener("click"', "\n  });")
    assert opened.index('PA.showView("settings")') < opened.index('PA.showPart("model")')


def test_the_folded_sidebar_still_says_its_names_and_the_status():
    """A label on a row would hide what is in it: the character's name, its status and the marks for something
    new. The words leave the screen only."""
    side = _js_block(_page_source(), "function renderSideState(")
    assert "row.title =" in side and "row.setAttribute(" not in side
    css = (welcome.ASSETS / "app.css").read_text(encoding="utf-8")
    words = _js_block(css, "body.side-rail:not(.side-open) :is(.who-text, .side-item > span[data-t]) {")
    assert "clip-path: inset(50%);" in words and "display" not in words
    # The tip beside a row with the focus or the pointer on it does not add the same words to its name.
    tip = _js_block(css, "body.side-rail:not(.side-open) [data-tip]:focus-visible::after {")
    assert tip.index("content: attr(data-tip);") < tip.index('content: attr(data-tip) / "";')
    # A window too low for the strip's rows scrolls it to the last one.
    low = _js_block(css, "@media (max-height: 375.98px) {")
    assert "body.side-rail:not(.side-open) .side {" in low and "overflow: hidden auto;" in low


def test_what_lies_under_the_open_sidebar_or_the_closing_words_takes_no_key():
    js = _page_source()
    side = _js_block(js, "function renderSideState(")
    assert 'document.querySelector(".stage").inert = rail && shown;' in side
    # A window made wider after Quit does not bring the strip back to life.
    assert '$("titlebar").inert = (rail && shown) || !$("closed").hidden;' in side
    assert "renderSideState();" in _js_block(js, "function closeDrawer(")
    # The views move the focus into the page: the sidebar over it is closed before that.
    view = _js_block(js, "function showView(")
    assert view.index("closeDrawer();") < view.index("focus();")
    quits = _js_block(js, '$("exit").addEventListener("click"', "\n});")
    shown = quits.index('$("closed").hidden = false;')
    assert shown < quits.index('$("frame").inert = $("titlebar").inert = true;') < quits.index('querySelector("h2").focus();')
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    assert '<h2 tabindex="-1" data-t="closed">' in html


def test_the_menu_item_with_the_focus_is_outlined():
    css = (welcome.ASSETS / "app.css").read_text(encoding="utf-8")
    rules = re.findall(r"([^{}]*\.side-menu-[^{}]*)\{([^{}]*)\}", css)
    assert rules and not any("outline: none" in body for _, body in rules)
    # Inside the row: the menu's edge is close.
    assert any(":focus-visible" in name and "outline-offset: -2px;" in body for name, body in rules)


def test_the_chat_is_headed_by_the_characters_name():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    # Inside what the empty chat, with a heading of its own, puts away.
    thread = html[html.index('<div class="chat-scroll">'):html.index('id="chat-empty"')]
    assert thread.index('<h1 class="sr-only" id="chat-title">') < thread.index('id="messages"')
    assert re.search(r'id="messages"[^>]*aria-labelledby="chat-title"', thread)
    assert '$("chat-title").textContent = shownName();' in _js_block(_page_source(), "function updateNames(")


def test_the_first_run_takes_the_colour_of_the_picked_figure():
    names = _js_block(_page_source(), "function updateNames(")
    assert "const figure = state.configured ? state.avatar : avatarChoice;" in names
    assert "if (FIGURES.has(figure)) document.documentElement.dataset.figure = figure;" in names


def test_a_form_inside_the_setup_form_does_not_save_it():
    """The box for the code from OpenRouter is a form of its own, put inside the setup form."""
    panel = (welcome.ASSETS / "panels" / "signin.js").read_text(encoding="utf-8")
    assert 'document.createElement("form")' in panel and '$("settings-form")' in panel
    submit = _js_block(_page_source(), '$("settings-form").addEventListener("submit"', "\n});")
    assert submit.index("event.preventDefault();") < submit.index(
        "if (event.target !== event.currentTarget) return;") < submit.index("saving")


def test_image_understanding_says_what_its_own_fields_miss():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    js = _page_source()
    errors = {code: json.loads(pair) for code, pair in _js_object(js, "VISION_ERRORS").items()}
    assert errors["model_required"] == ["vision_model_required", "vision-model"]
    assert errors["key_required"] == ["vision_key_required", "vision-key"]
    for words, field in errors.values():
        assert f'id="{field}"' in html
        for code in ("en", "zh", *welcome.PAGE_LANGUAGES):
            assert _language_strings(code).get(words, "").strip(), (code, words)
    # In the words of the switch and the box they send the reader to.
    for code in ("en", "zh", *welcome.PAGE_LANGUAGES):
        strings = _language_strings(code)
        assert strings["visionTitle"] in strings["vision_model_required"], code
        assert strings["visionSame"] in strings["vision_key_required"], code
    # Bailian's model is no example for another service.
    assert js.count("qwen-vl-max") == 1 and 'state.provider === "bailian" ? "qwen-vl-max" : ""' in js


def test_a_server_that_does_not_answer_is_said_to_be_gone():
    js = _page_source()
    assert 'throw new Error("offline")' in _js_block(js, "async function request(")
    assert "await request(`/api/${path}`" in _js_block(js, "async function api(")
    assert "await request(`/api/${path}`" in _js_block(js, "async upload(path, blob)", "\n  },")
    assert 'await request("/api/avatar"' in js
    for code in ("en", "zh"):
        assert _table(js, code, "welcome.js")["offline"]


def test_a_reply_on_its_way_holds_back_only_what_would_break_it():
    js = _page_source()
    assert "chatting" not in _js_block(js, "function showView(")
    # New chat, Forget and Send again say why they wait.
    wait = 'if (chatting) return toast(t("chatWait"));'
    for control in ('$("reset-chat").addEventListener("click"', '$("forget-chat").addEventListener("click"'):
        assert wait in _js_block(js, control, "\n});"), control
    assert wait in _js_block(js, "function failedNotice(")
    assert 'if (page && chatting) return toast(t("chatWait"));' in js
    # Its end moves the focus and the thread only when the chat is what is on screen.
    end = _js_block(js, "async function send(")
    end = end[end.rindex("finally {"):]
    assert end.index('if (view === "chat") {') < end.index('$("message").focus()') < end.index("toEnd()")
    # A panel that has the chat drawn again meanwhile leaves the sign that an answer is awaited.
    # So does New chat or a Forget that was still at work: every one of them goes through showHistory().
    assert "showHistory(history)" in _js_block(js, "  async reload() {", "\n  },")
    drawn = _js_block(js, "function showHistory(")
    assert drawn.index("showMessage(item)") < drawn.index("if (waitSign) {") < drawn.index(
        "waitSign = typingBubble()")
    # Also where the panel emptied the chat: neither the sign nor a failure's notice lands in a hidden thread.
    assert "showEmpty(false);" in drawn[drawn.index("if (waitSign) {"):drawn.index("waitSign = typingBubble()")]
    failed = _js_block(js, "async function send(")
    failed = failed[failed.index("} catch (error) {"):failed.rindex("finally {")]
    assert failed.index("showEmpty(false);") < failed.index('$("messages").append(mine)') < failed.index("failedNotice(")


def test_an_unanswered_message_offers_the_way_on_and_a_draft_stays():
    js = _page_source()
    notice = _js_block(js, "function failedNotice(")
    # The way forward looks like a button.
    assert 'el("button", "secondary", t("retryChat"))' in notice
    # A refused key fails again however often it is sent: only then the way to the key is offered.
    way = notice[notice.index('if (code === "key_rejected") {'):]
    assert way.index('showView("settings")') < way.index('showPart("model")') < way.index("actions.append(open)")
    # Sending again leaves alone what is being written meanwhile.
    send = _js_block(js, "async function send(")
    assert send.count('$("message").value = ""') == 1
    assert 'if ($("message").value === text) $("message").value = "";' in send


def test_the_open_chat_hears_of_a_failure_and_of_a_new_setup_made_elsewhere():
    loop = _js_block(_page_source(), "async function chatLoop(")
    # Not set up, it looks again later instead of stopping for good.
    waits = loop[loop.index("if (!state?.configured) {"):]
    assert waits.index("chatTimer = setTimeout(chatLoop, CHAT_POLL_MS)") < waits.index("return;")
    # A failure marked on a message that stands here already has the chat drawn again, once.
    late = loop[loop.index("value.unanswered"):]
    assert late.index('(drawn.dataset.failed || "") !== late.code') < late.index(
        "if (!chatting) showHistory(history)")


def test_a_choice_of_language_keeps_the_menu_and_a_refused_save_is_heard_on_another_view():
    js = _page_source()
    change = _js_block(js, '$("language").addEventListener("change"', "\n});")
    assert change.index("const held = document.activeElement") < change.index("showView(view)") < change.index(
        'if (held === $("language")) held.focus()')
    for place, end, words in (("function saveFailed(", "\n}", "code"),
                              ('$("persona-save").addEventListener("click"', "\n});", "error.message"),
                              ('$("features-save").addEventListener("click"', "\n});", "words")):
        assert f'if ($("setup-view").hidden) toast(t({words}));' in _js_block(js, place, end), place


def test_the_chat_is_one_log_with_one_message_box():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    chat = html[html.index('id="chat-view"'):html.index('id="activity-view"')]
    log = re.search(r'<div id="messages"[^>]*></div>', chat)
    assert log and 'role="log"' in log[0] and 'aria-live="polite"' in log[0]
    assert chat.index('id="messages"') < chat.index('id="chat-empty"') < chat.index('id="chat-dock"')
    assert chat.count("<textarea") == chat.count("<form") == 1
    sheets = re.findall(r'href="/assets/([\w/]+\.css)"', html)
    assert sheets.index("chat.css") == sheets.index("welcome.css") + 1
    # The box moves between the empty chat and the dock; nothing else decides what the empty chat hides.
    js = _page_source()
    assert js.count('$("chat-empty").hidden = ') == 1
    # Quiet while a chat is drawn whole, not when the very first message fails.
    assert "if (!same || (!known && history.messages.length > 1)) quietLog();" in _js_block(
        js, "function showHistory(")


def test_the_page_chat_names_its_person_and_an_earlier_page_chat_says_its_learning_is_out_of_use(
        client, workspace, monkeypatch):
    current = workspace._page_key()
    page = {"platform": "browser", "kind": "dm",
            "observing": [], "past": [],
            "learned": [{"id": "def456", "type": "preference_pair", "reply": "hello", "better": "hi",
                         "created": 4.0, "actions": ["rollback"], "evidence": [{"speaker": "you"}],
                         "standing": None, "by": {"by": "reactions", "why": ""}}],
            "memories": [{"text": "likes tea", "about": "you", "said_by_name": "you", "conv": "x"},
                         {"text": "Sam is tall", "about": "Sam", "said_by_name": "you"}],
            "episodes": [{"id": "e1", "text": "went out", "t0": 1.0, "names": ["you", "Sam"]}],
            "decisions": [{"ts": 2.0, "mode": "owner", "spoke": True, "reason": "addressed", "excerpt": "hi",
                           "answered": "hello", "sender": "you", "count": 1},
                          {"ts": 1.0, "mode": "owner", "spoke": True, "reason": "addressed", "excerpt": "hey",
                           "answered": "hi there", "sender": "", "count": 1},
                          {"ts": 0.5, "mode": "proactive", "spoke": True, "reason": "proactive", "excerpt": "Hi!",
                           "answered": "", "sender": "", "count": 1}]}

    def handler(request):
        return httpx.Response(200, json={**page, "id": request.url.params["id"]})
    _activity_service(workspace, monkeypatch, handler)
    chat = client.get("/api/activity/chat", params={"id": current}, headers=HEADERS).json()
    # Oldest first: a message the character started names no one; every quoted message is the person's.
    assert [r.get("self", False) for r in chat["recent"]] == [False, True, True]
    assert all(r["sender"] == "" for r in chat["recent"])
    assert chat["learned"][0]["from"] == [] and chat["learned"][0]["self"] is True
    assert chat["notes"][0]["about"] == chat["notes"][0]["saidBy"] == ""
    assert chat["notes"][0]["aboutSelf"] and chat["notes"][0]["saidBySelf"]
    assert chat["notes"][1]["about"] == "Sam" and "aboutSelf" not in chat["notes"][1]
    assert chat["events"][0]["names"] == ["Sam"] and chat["events"][0]["self"] is True
    assert "you" not in json.dumps(chat)
    assert "retired" not in chat
    earlier = client.get("/api/activity/chat", params={"id": "private:browser:0123456789abcdef01234567"},
                         headers=HEADERS).json()
    assert earlier["retired"] is True
    # Another platform's names are shown as they are.
    other = {**page, "platform": "telegram"}

    def other_handler(request):
        return httpx.Response(200, json={**other, "id": request.url.params["id"]})
    _activity_service(workspace, monkeypatch, other_handler)
    chat = client.get("/api/activity/chat", params={"id": "telegram:1"}, headers=HEADERS).json()
    assert chat["recent"][-1]["sender"] == "you" and "self" not in chat["recent"][-1] and "retired" not in chat
    js = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    assert "state?.adminName || t(\"activityAdmin\")" in js
    assert "row.self ? pagePerson() : row.sender" in js


def test_the_state_carries_the_admins_name(client, workspace):
    sw.write_env(workspace.env, {"ADMIN_NAME": "Kai"})
    assert client.get("/api/state", headers=HEADERS).json()["adminName"] == "Kai"


REPOSITORY = "https://github.com/wangkant/personagent"


def test_the_app_page_links_to_the_guide_the_report_form_and_the_discussions():
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    line = html[html.index('data-t="appLead"'):html.index('id="health-root"')]
    links = dict(re.findall(r'id="(help-\w+)"\s+href="([^"]+)"', line))
    assert links == {"help-guide": f"{REPOSITORY}/blob/main/docs/guide.md",
                     "help-report": f"{REPOSITORY}/issues/new/choose",
                     "help-discussions": f"{REPOSITORY}/discussions"}
    # As every other link out: the app window hands a new window to the person's own browser.
    assert line.count('target="_blank"') == line.count('rel="noopener noreferrer"') == 3
    project = (Path(welcome.__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert f"{REPOSITORY}/issues" in project
    js = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    assert f"`{REPOSITORY}/blob/main/docs/guide" + '${lang === "en" ? "" : `.${LANGS[lang]}`}.md`' in js
    langs = dict(re.findall(r'^  "?([\w-]+)"?: "([\w-]+)",$',
                            re.search(r"const LANGS = \{\n(.*?)\};", js, re.S).group(1), re.M))
    assert len(langs) == 10
    docs = Path(welcome.__file__).parents[1] / "docs"
    for lang, code in langs.items():
        assert (docs / f"guide{'' if lang == 'en' else '.' + code}.md").is_file(), code


@pytest.mark.parametrize("code", ["en", "zh", *welcome.PAGE_LANGUAGES])
def test_the_page_says_where_terminal_chats_are_and_that_a_reset_clears_them(code):
    """`personagent chat` and the practice group share runtime/trial, apart from the real chats."""
    strings = dict(_language_strings(code))
    if code in ("en", "zh"):
        js = (welcome.ASSETS / "panels" / "practice.js").read_text(encoding="utf-8")
        strings.update(_table(js, code, "practice.js"))
    for key in ("activityNone", "activityNotRunning", "practice_reset_ask"):
        assert "personagent chat" in strings[key], (code, key)
    for key in ("helpGuide", "helpReport", "helpDiscussions"):
        assert strings[key].endswith(" ↗"), (code, key)


def test_the_tab_lists_answer_the_keys_their_role_promises():
    js = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    keys = js[js.index("function tabKeys(list) {"):js.index("window.PA = {")]
    assert re.findall(r"\b(ArrowLeft|ArrowRight|Home|End):", keys) == ["ArrowLeft", "ArrowRight", "Home", "End"]
    assert "next.focus();" in keys and "next.click();" in keys and "event.preventDefault();" in keys
    lists = [path for path in (welcome.ASSETS / "panels").glob("*.js")
             if '"tablist"' in path.read_text(encoding="utf-8")]
    assert {path.stem for path in lists} == {"learned", "practice"}
    for path in lists:
        text = path.read_text(encoding="utf-8")
        assert "PA.tabKeys(tabs);" in text, path.stem
        # Tab stops at the open tab alone; the arrows reach the others.
        assert re.search(r"\.tabIndex = [^;]+ \? 0 : -1;", text), path.stem


def test_no_word_is_written_before_every_panel_brought_its_sentences():
    """The first words were written while the last panels' scripts were still
    loading: the Tools section was then named "The operation did not complete"."""
    script = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    start = script[script.index("  loadFrame();\n"):]
    assert start.index('addEventListener("DOMContentLoaded"') < start.index("renderText()")
