"""The astrbot panel: an AstrBot the user already runs."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from persona_agent import setup_wizard as sw
from persona_agent import welcome
from persona_agent.panels import astrbot

TOKEN = "test-local-capability"
HEADERS = {welcome.TOKEN_HEADER: TOKEN}
KEY = "sk-agents-secret-123456789"
CONNECTOR = "connector-secret-abcdefghijkl"


@pytest.fixture
def external(tmp_path, monkeypatch):
    monkeypatch.setattr(sw, "astrbot_roots", lambda: [tmp_path / "ext"])
    return tmp_path / "ext"


@pytest.fixture
def workspace(tmp_path, external, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".env").write_text(f"LLM_API_KEY={KEY}\nPERSONA_NAME=Nova\nCONNECTOR_TOKEN={CONNECTOR}\n"
                               "SERVER_PORT=8080\n", encoding="utf-8")
    value = welcome.Workspace(home)
    value.started = []
    monkeypatch.setattr(value.services, "start_agent", lambda: value.started.append("agent"))
    monkeypatch.setattr(value, "_restart_agent", lambda: value.started.append("restart"))
    yield value
    value.close()


@pytest.fixture
def client(workspace):
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as value:
        yield value


def post(client, path, payload):
    return client.post(f"/api/astrbot/{path}", headers=HEADERS, json=payload)


def assert_no_secret(response):
    assert KEY not in response.text and CONNECTOR not in response.text


def test_overview_needs_the_token(client):
    assert client.get("/api/astrbot").status_code == 403
    response = client.get("/api/astrbot", headers=HEADERS)
    assert response.status_code == 200
    assert_no_secret(response)
    assert response.json() == {"name": "Nova", "folder": "", "connected": False, "docker": False, "url": "",
                               "groups": [], "dmUsers": []}


def test_connecting_needs_a_key_and_one_change_at_a_time(client, workspace, external):
    data = _astrbot(external)
    astrbot._busy.acquire()
    try:
        assert post(client, "connect", {"dataDir": str(data)}).json() == {"error": "busy"}
    finally:
        astrbot._busy.release()
    (workspace.home / ".env").write_text("PERSONA_NAME=Nova\n", encoding="utf-8")
    assert post(client, "connect", {"dataDir": str(data)}).json() == {"error": "key_required"}


def _astrbot(folder: Path) -> Path:
    data = folder / "data"
    data.mkdir(parents=True)
    (data / "cmd_config.json").write_text('{"platform": []}', encoding="utf-8")
    return data


def test_external_astrbot_connect_allow_and_remove(client, workspace, external):
    data = _astrbot(external)
    found = client.get("/api/astrbot", headers=HEADERS).json()
    assert found["folder"] == str(data) and found["connected"] is False
    response = post(client, "connect", {"dataDir": str(external), "url": ""})
    assert response.status_code == 200, response.text
    assert_no_secret(response)
    assert response.json()["connected"] is True and "agent" in workspace.started
    assert (data / "plugins" / sw.PLUGIN_NAME).is_dir()
    cfg = sw.read_astrbot_config(data)
    assert cfg["connector_token"] == CONNECTOR and cfg["personagent_url"] == "http://127.0.0.1:8080"
    response = post(client, "allow", {"dataDir": str(data), "groups": "123, 456",
                                              "dmUsers": ["789"]})
    assert response.json()["groups"] == ["123", "456"]
    assert sw.read_astrbot_config(data)["dm_users"] == ["789"]
    assert post(client, "allow", {"dataDir": str(data), "groups": ["a b"]}).json() == \
        {"error": "astrbot_bad_ids"}
    response = post(client, "connect", {"dataDir": str(data), "url": "https://bot.example.com"})
    assert response.json()["url"] == "https://bot.example.com"
    response = post(client, "remove", {"dataDir": str(data)})
    assert response.json()["connected"] is False
    assert not (data / "plugins" / sw.PLUGIN_NAME).exists() and not sw.astrbot_config_path(data).exists()
    assert post(client, "remove", {"dataDir": str(data)}).json() == {"error": "astrbot_not_connected"}
    assert post(client, "allow", {"dataDir": str(data), "groups": []}).json() == \
        {"error": "astrbot_not_connected"}


def test_external_astrbot_refusals(client, workspace, external, tmp_path):
    data = _astrbot(external)
    assert post(client, "connect", {"dataDir": str(tmp_path / "nothing")}).json() == {"error": "astrbot_not_found"}
    assert post(client, "connect", {"dataDir": ""}).json() == {"error": "astrbot_not_found"}
    managed = _astrbot(workspace.home / "platforms" / "astrbot")
    assert post(client, "connect", {"dataDir": str(managed)}).json() == {"error": "astrbot_managed"}
    assert post(client, "connect", {"dataDir": str(data), "url": "http://bot.example.com"}).json() == \
        {"error": "astrbot_bad_url"}

    class Running:
        def done(self):
            return False
    workspace._future = Running()
    assert post(client, "connect", {"dataDir": str(data)}).json() == {"error": "busy"}
    workspace._future = None
    workspace.services.start_agent = lambda: (_ for _ in ()).throw(RuntimeError("no"))
    assert post(client, "connect", {"dataDir": str(data)}).json() == {"error": "astrbot_service_failed"}
    assert not (data / "plugins").exists()
