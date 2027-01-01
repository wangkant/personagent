"""The settings of the page: one view, one save, all of it or nothing."""
from __future__ import annotations

import json
import os

from fastapi.testclient import TestClient
import pytest

from persona_agent import setup_wizard as sw
from persona_agent import welcome
from persona_agent.panels import settings

TOKEN = "test-local-capability"
HEADERS = {welcome.TOKEN_HEADER: TOKEN}
SECRET = "sk-backup-secret-0123456789"


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    value = welcome.Workspace(tmp_path)
    sw.copy_env_template(tmp_path)
    sw.write_env(value.env, {"LLM_API_KEY": "sk-main-key-0123456789", "LLM_BASE_URL": "https://api.deepseek.com",
                             "LLM_MODEL": "deepseek-chat", "PERSONA_NAME": "Mira", "AGENT_LANG": "en"})
    probes = []
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: probes.append(a) or sw.Probe("u", 200, ""))
    value.probes = probes
    restarts = []
    monkeypatch.setattr(value, "_restart_agent", lambda: restarts.append(True))
    value.restarts = restarts
    yield value
    value.close()


@pytest.fixture
def client(workspace):
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as value:
        yield value


def save(client, **parts):
    return client.post("/api/settings", headers=HEADERS, json=parts)


def view(client):
    return client.get("/api/settings", headers=HEADERS).json()


def refusal(response):
    assert response.status_code == 400, response.text
    return response.json()["error"], response.json()["field"]


def test_routes_need_the_page_token(client):
    assert client.get("/api/settings").status_code == 403
    assert client.post("/api/settings", json={}).status_code == 403


def test_view_names_every_field_and_never_a_key(client, workspace):
    sw.write_env(workspace.env, {"LLM_FALLBACK_API_KEY": SECRET})
    response = client.get("/api/settings", headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert SECRET not in response.text and "sk-main-key" not in response.text
    assert body["backup"]["key"] == sw.mask_secret(SECRET)
    for part, fields in settings.FIELDS.items():
        # What only a save names: a key found in the environment, a text of one's own, the newer text, the notes.
        assert set(fields) - set(body.get(part, {})) <= {"keyFrom", "persona", "renew", "stamp", "entries"}, part
    assert body["memory"] == {"days": 30, "learn": True, "learnOnlyMe": False, "shareRooms": False}
    assert body["style"] == {"emoji": False, "charsets": [], "maxChars": None, "min": 50, "max": 800, "broken": ""}


def test_before_the_first_save_the_view_shows_what_that_save_begins_with(client, workspace):
    workspace.env.unlink()
    shown = view(client)
    assert (shown["speaks"]["first"], shown["speaks"]["joins"], shown["model"]["provider"]) == ("me", 30, "openrouter")
    # A choice that differs from the template is not lost to it.
    saved = save(client, model={"key": "sk-new"}, speaks={"first": "never"})
    assert saved.status_code == 200 and workspace.config()["PROACTIVE_ENABLED"] == "false"
    assert workspace.config()["LLM_MODEL"] == "openrouter/free"


def test_saving_writes_only_what_changed_and_restarts_once(client, workspace):
    save(client, you={"name": "Lee"})
    workspace.restarts.clear()
    before = workspace.env.read_text(encoding="utf-8")
    body = save(client, memory={"days": 12, "learn": False, "learnOnlyMe": False}, you={"name": "Kai"},
                speaks={"tz": "-5"}, style={"emoji": True}).json()
    assert workspace.restarts == [True]
    values = workspace.config()
    assert values["MEMORY_LOG_DAYS"] == "12" and values["ADMIN_NAME"] == "Kai"
    assert values["PERSONA_TZ_OFFSET_HOURS"] == "-5" and values["REACT_LEARN_ENABLED"] == "false"
    after = workspace.env.read_text(encoding="utf-8")
    changed = [(a, b) for a, b in zip(before.splitlines(), after.splitlines()) if a != b]
    assert {b.split("=")[0] for _, b in changed} == {"MEMORY_LOG_DAYS", "ADMIN_NAME",
                                                     "PERSONA_TZ_OFFSET_HOURS", "REACT_LEARN_ENABLED"}
    assert len(before.splitlines()) == len(after.splitlines())
    assert body["settings"]["memory"]["days"] == 12 and body["state"]["adminName"] == "Kai"


def test_the_people_settings_save_and_read_back_as_the_character_reads_them(client, workspace):
    from persona_agent.settings import AgentSettings

    save(client, memory={"learnOnlyMe": True, "days": 0}, access={"groups": ["qq:555", "telegram:-1001"]})
    assert workspace.restarts == [True]
    values = workspace.config()
    assert (values["REACT_LEARN_ADMIN_ONLY"], values["ACCESS_GROUPS"]) == ("true", "555,telegram:-1001")
    read = AgentSettings.from_env(env=values)
    assert read.promotion_policy.admin_only and read.memory_log_days == 0
    assert refusal(save(client, access={"groups": ["telegram:"]})) == ("invalid_value", "access.groups")


def test_days_of_text_turn_the_older_switch_on(client, workspace):
    sw.write_env(workspace.env, {"MEMORY_KEEP_RECENT": "false"})
    assert view(client)["memory"]["days"] == 0
    # The number kept from before is the one chosen now.
    assert save(client, memory={"days": 30}).json()["settings"]["memory"]["days"] == 30
    assert workspace.config()["MEMORY_KEEP_RECENT"] == "true"


def test_what_is_sent_back_as_shown_changes_nothing(client, workspace):
    sw.write_env(workspace.env, {"TAVILY_API_KEY": "tvly-0123456789", "LLM_FALLBACK_MODEL": "cheap",
                                 "CONNECTOR_TOKEN": "t"})
    (workspace.home / "persona.txt").write_text("My own words", encoding="utf-8")
    before = workspace.env.read_bytes()
    body = save(client, **view(client)).json()
    assert body["restarted"] is False and workspace.restarts == [] and workspace.probes == []
    assert workspace.env.read_bytes() == before
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "My own words"


def test_the_update_check_and_the_picture_need_no_restart(client, workspace):
    sw.write_env(workspace.env, {"CONNECTOR_TOKEN": "t"})
    body = save(client, app={"updates": False}, character={"avatar": "claude"}).json()
    assert body["restarted"] is False and workspace.restarts == []
    assert workspace.config()["UPDATE_CHECK_ENABLED"] == "false" and body["state"]["avatar"] == "claude"


def test_restarted_is_true_only_for_a_running_agent(client, workspace, monkeypatch):
    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    assert save(client, memory={"learn": False}).json()["restarted"] is True


@pytest.mark.parametrize("part, field, value, code", [
    ("memory", "days", -1, "invalid_value"), ("memory", "days", "many", "invalid_value"),
    ("memory", "days", 4000, "invalid_value"), ("speaks", "tz", "15", "invalid_value"),
    ("speaks", "joins", 0, "invalid_value"), ("speaks", "first", "always", "invalid_value"),
    ("memory", "learn", "maybe", "invalid_value"), ("you", "ids", ["telegram:"], "invalid_value"),
    ("you", "ids", ["a b"], "invalid_value"), ("you", "ids", "42", "invalid_value"),
    ("you", "name", "${LLM_API_KEY}", "invalid_your_name"), ("you", "name", "x" * 65, "invalid_your_name"),
    ("you", "relationship", "x" * 65, "invalid_value"), ("character", "lang", "xx", "invalid_value"),
    ("backup", "model", "two words", "model_required"), ("backup", "baseUrl", "ftp://x", "invalid_url"),
    ("backup", "baseUrl", "http://example.com", "https_required"), ("style", "maxChars", 10, "invalid_value"),
    ("style", "charsets", ["stars"], "invalid_value"), ("speaks", "nothing", 1, "invalid_value"),
])
def test_a_bad_value_is_refused_naming_its_field(client, workspace, part, field, value, code):
    before = workspace.env.read_bytes()
    # What is right in the same save is not kept either.
    assert refusal(save(client, search={"key": "tvly-right"}, **{part: {field: value}})) == (code, f"{part}.{field}")
    assert workspace.env.read_bytes() == before and workspace.restarts == []


def test_a_part_nobody_knows_is_refused(client, workspace):
    assert refusal(save(client, SERVER_HOST="0.0.0.0")) == ("invalid_value", "SERVER_HOST")
    assert refusal(save(client, server={"host": "0.0.0.0"})) == ("invalid_value", "server")
    assert "SERVER_HOST=127.0.0.1" in workspace.env.read_text(encoding="utf-8")


def test_refused_while_a_job_runs_and_before_a_model(client, workspace):
    class Running:
        def done(self):
            return False
    workspace._future = Running()
    assert save(client, memory={"days": 5}).json()["error"] == "busy"
    workspace._future = None
    sw.write_env(workspace.env, {"LLM_API_KEY": ""})
    assert refusal(save(client, memory={"days": 5})) == ("key_required", "model.key")


def test_a_save_overtaken_by_another_is_refused_whole(client, workspace, monkeypatch):
    def probe(*args, **kwargs):
        # Another device saves while the model is asked.
        sw.write_env(workspace.env, {"CHAT_TRIGGER_COUNT": "12"})
        return sw.Probe("u", 200, "")
    monkeypatch.setattr(sw, "probe_key", probe)
    assert save(client, model={"model": "other"}, memory={"days": 5}).json()["error"] == "busy"
    values = workspace.config()
    assert (values["CHAT_TRIGGER_COUNT"], values["LLM_MODEL"], values["MEMORY_LOG_DAYS"]) == ("12", "deepseek-chat", "30")


def test_a_save_that_cannot_be_written_leaves_everything_as_it_was(client, workspace, monkeypatch):
    (workspace.home / "persona.txt").write_text("My own words", encoding="utf-8")
    before = workspace.env.read_bytes()

    def full(*args, **kwargs):
        raise OSError("no space left")
    monkeypatch.setattr(sw, "write_env", full)
    answer = save(client, character={"persona": "Other words"}, style={"emoji": True},
                  notes={"stamp": client.get("/api/lore", headers=HEADERS).json()["stamp"],
                         "entries": [{"keywords": ["a"], "content": "b"}]}, speaks={"joins": 5})
    assert answer.status_code == 400 and answer.json() == {"error": "save_failed"}
    assert (workspace.home / "persona.txt").read_text(encoding="utf-8") == "My own words"
    assert not (workspace.home / "persona.card.json").exists() and not list(workspace.home.glob("data/*.json"))
    assert workspace.env.read_bytes() == before and workspace.restarts == []
    assert not list(workspace.home.rglob(".*.before"))


def test_owner_ids_are_written_canonical(client, workspace):
    save(client, you={"ids": ["qq:42", " telegram:7", "telegram:7"]}, access={"groups": ["discord:9"]})
    assert workspace.config()["ADMIN_IDS"] == "42,telegram:7"
    assert workspace.config()["ACCESS_GROUPS"] == "discord:9"


@pytest.mark.parametrize("part, field, setting", [("you", "ids", "ADMIN_IDS"), ("access", "groups", "ACCESS_GROUPS"),
                                                  ("access", "people", "ACCESS_DM_USERS")])
@pytest.mark.parametrize("entry", ["我的QQ", "qq群:abc", "telegram-100", "qq:abc", "42,my group"])
def test_an_entry_that_names_no_account_is_refused_not_saved_as_a_qq_id(client, workspace, part, field, setting, entry):
    """A bare entry is a QQ number: saved, "telegram-100" would close every QQ group."""
    before = workspace.config().get(setting, "")
    assert refusal(save(client, **{part: {field: [entry]}})) == ("invalid_value", f"{part}.{field}")
    assert workspace.config().get(setting, "") == before


def test_ids_of_any_platform_and_bare_qq_numbers_are_kept(client, workspace):
    save(client, access={"groups": ["123456", "telegram:-1001234567890", "qq_official:AbC-9_x", "matrix:!room:example.org"]})
    assert workspace.config()["ACCESS_GROUPS"] == (
        "123456,telegram:-1001234567890,qq_official:AbC-9_x,matrix:!room:example.org")


def test_an_app_the_page_cannot_show_stays_among_those_it_speaks_first_on(client, workspace):
    from persona_agent.direct import base as direct_base

    direct_base.save_credentials(workspace.home, "telegram", {"telegram_token": "t"})
    sw.write_env(workspace.env, {"PROACTIVE_PLATFORMS": "qq,telegram"})
    save(client, speaks={"firstApps": []})
    assert workspace.config()["PROACTIVE_PLATFORMS"] == "qq"


def test_two_changes_at_the_same_moment_are_both_read(workspace):
    sw.write_env(workspace.env, {"PERSONA_NAME": "Lea"})
    assert workspace.config()["PERSONA_NAME"] == "Lea"
    moment = workspace.env.stat().st_mtime_ns
    sw.write_env(workspace.env, {"PERSONA_NAME": "Zoe"})
    os.utime(workspace.env, ns=(moment, moment))
    assert workspace.config()["PERSONA_NAME"] == "Zoe"


def test_a_new_name_or_language_reaches_a_shipped_persona_and_one_line_of_a_custom_one(client, workspace):
    persona = workspace.home / "persona.txt"
    sw.write_persona(workspace.home, "bookworm", name="Mira", lang="en")
    body = save(client, character={"name": "Ivy", "lang": "de"}).json()
    assert body["personaUpdated"] and body["state"]["character"] == "bookworm"
    assert sw.shipped_persona(persona.read_text(encoding="utf-8")) == ("bookworm", "de", "Ivy")
    # A name nobody chose is that of the language; a chosen one stays.
    for name, lang, then in (("Ivy", "ja", "Ivy"), ("Nova", "zh", "小夏"), ("小夏", "ja", "ノヴァ"), ("Ivy", "de", "Ivy")):
        sw.write_env(workspace.env, {"PERSONA_NAME": name})
        save(client, character={"lang": lang})
        assert (workspace.config()["PERSONA_NAME"], sw.shipped_persona(persona.read_text(encoding="utf-8"))) == (
            then, ("bookworm", lang, then))
    persona.write_text("Du heißt Ivy.\nMy own words about Ivy", encoding="utf-8")
    assert save(client, character={"name": "Lea", "lang": "en"}).json()["personaUpdated"]
    assert persona.read_text(encoding="utf-8") == "Du heißt Lea.\nMy own words about Ivy"
    save(client, character={"name": "Zoe", "persona": "Du heißt Lea.\nShe likes tea"})
    assert persona.read_text(encoding="utf-8") == "Du heißt Zoe.\nShe likes tea\n"
    # A line break would leave the rest of the name in .env as a setting of its own.
    save(client, character={"name": "Lea\nPAGE_HOST=x"})
    assert workspace.config()["PERSONA_NAME"] == "Lea PAGE_HOST=x"
    assert save(client, you={"name": "Lee"}).json()["personaUpdated"] is False


def test_backup_model_key_is_kept_with_its_address_and_never_returned(client, workspace):
    other = "https://openrouter.ai/api/v1"
    assert refusal(save(client, backup={"model": "cheap", "baseUrl": other})) == ("key_required", "backup.key")
    response = save(client, backup={"model": "cheap", "baseUrl": other, "key": SECRET})
    assert response.status_code == 200 and SECRET not in response.text
    assert workspace.probes[-1] == (other, SECRET, "cheap")
    values = workspace.config()
    assert values["LLM_FALLBACK_API_KEY"] == SECRET and values["LLM_FALLBACK_BASE_URL"] == other
    # A blank key keeps the saved one; a new address drops it.
    save(client, backup={"model": "cheaper", "key": ""})
    assert workspace.config()["LLM_FALLBACK_API_KEY"] == SECRET
    assert refusal(save(client, backup={"baseUrl": "https://api.groq.com/openai/v1"})) == ("key_again", "backup.key")
    save(client, backup={"baseUrl": ""})
    assert workspace.config()["LLM_FALLBACK_API_KEY"] == ""
    # On the main service, the main key is used to check it.
    save(client, backup={"model": "deepseek-other"})
    assert workspace.probes[-1] == ("https://api.deepseek.com", "sk-main-key-0123456789", "deepseek-other")


def test_a_backup_key_does_not_follow_the_main_model_to_another_service(client, workspace):
    sw.write_env(workspace.env, {"LLM_FALLBACK_MODEL": "cheap", "LLM_FALLBACK_API_KEY": SECRET})
    save(client, model={"provider": "openrouter", "key": "sk-or-new"})
    assert workspace.config()["LLM_BASE_URL"] == "https://openrouter.ai/api/v1"
    assert workspace.config()["LLM_FALLBACK_API_KEY"] == ""


@pytest.mark.parametrize("status, code, field", [
    (401, "key_rejected", "key"), (429, "model_limited", "key"), (404, "model_not_found", "model"),
    (500, "model_unreachable", "baseUrl")])
@pytest.mark.parametrize("part", ["model", "backup"])
def test_a_model_that_does_not_answer_is_not_saved(client, workspace, monkeypatch, status, code, field, part):
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: sw.Probe("u", status, "echo " + SECRET))
    before = workspace.env.read_bytes()
    response = save(client, **{part: {"model": "cheap"}})
    assert refusal(response) == (code, f"{part}.{field}") and SECRET not in response.text
    assert workspace.env.read_bytes() == before


def test_backup_model_unreachable_when_the_probe_raises(client, workspace, monkeypatch):
    def boom(*a, **kw):
        raise OSError(SECRET)
    monkeypatch.setattr(sw, "probe_key", boom)
    response = save(client, backup={"model": "cheap"})
    assert refusal(response) == ("model_unreachable", "backup.baseUrl") and SECRET not in response.text


def test_reply_style_card_is_written_and_other_keys_kept(client, workspace):
    path = workspace.home / "persona.card.json"
    path.write_text(json.dumps({"note": "mine", "reply_style": {"emoji": False, "extra": 1}}), encoding="utf-8")
    body = save(client, style={"emoji": True, "charsets": ["music", "ellipsis"], "maxChars": 320}).json()
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved == {"note": "mine", "reply_style": {"extra": 1, "emoji": True,
                                                    "charsets": ["ellipsis", "music"], "max_chars": 320}}
    assert body["settings"]["style"]["maxChars"] == 320 and workspace.restarts == [True]
    # Unchanged: not written again.
    save(client, style={"emoji": True, "charsets": ["ellipsis", "music"], "maxChars": 320})
    assert workspace.restarts == [True]
    save(client, style={"emoji": False, "charsets": [], "maxChars": None})
    assert json.loads(path.read_text(encoding="utf-8"))["reply_style"] == {"extra": 1, "emoji": False,
                                                                           "charsets": []}


def test_a_broken_or_outside_card_is_refused(client, workspace):
    path = workspace.home / "persona.card.json"
    path.write_text("{nope", encoding="utf-8")
    assert view(client)["style"]["broken"] == "tuning_card_broken"
    assert refusal(save(client, style={"emoji": True})) == ("tuning_card_broken", "style")
    assert path.read_text(encoding="utf-8") == "{nope"
    sw.write_env(workspace.env, {"PERSONA_CARD_FILE": "../outside.json"})
    assert refusal(save(client, style={"emoji": True})) == ("tuning_card_outside", "style")
    assert not (workspace.home.parent / "outside.json").exists()
