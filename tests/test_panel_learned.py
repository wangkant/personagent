"""The learned panel: everything learned, read and decided from the files."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
import pytest

from helpers import page_words
from persona_agent import candidates, evidence
from persona_agent import setup_wizard as sw
from persona_agent import welcome
from persona_agent.panels import learned

TOKEN = "test-local-capability"
HEADERS = {welcome.TOKEN_HEADER: TOKEN}
SECRET = "sk-learned-secret-0123456789"
CONV = "telegram:123456789"


def _ago(days):
    """A stamp that many days before now. The panel reads the real clock and a
    reaction counts for PROMOTE_EVIDENCE_MAX_AGE_DAYS (30) days, so nothing the
    clock ages carries a written date; a decision's own stamp is only shown."""
    return (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")


def _event(reply, said, *, rtype="correction", better="", speaker="u1", name="Alice",
           ts="", conv=CONV):
    return evidence.make_event(
        kind=evidence.KIND_REACTION, ts=ts or _ago(9), lang="en", platform="telegram", conv_id=conv,
        persona="Nova", speaker_id=speaker, speaker_name=name, recipient_id="u1",
        reply=reply, reaction_text=said, directed=True, direction="reply",
        reaction_type=rtype, adjudication={"accept": True, "better": better, "reason": "a short fix"})


def _seed(runtime, lang="en"):
    """One item in each state, plus a rival pair; returns their ids."""
    runtime.mkdir(parents=True, exist_ok=True)
    ledger = candidates.CandidateLedger(runtime / f"candidate_ledger.{lang}.jsonl")
    log = evidence.EvidenceLog(runtime / f"evidence.{lang}.jsonl")
    ids = {}

    def add(key, ctype, reply, better="", said="that was odd", lesson=""):
        ev = _event(reply, said, better=better,
                    rtype="correction" if ctype == candidates.TYPE_PAIR else "positive")
        log.append(ev)
        cand = candidates.make_candidate(
            ctype=ctype, scope=candidates.scope_from_event(ev),
            payload={"reply": reply, "better": better, "lesson": lesson,
                     "context": ["Bob: how are you?"]},
            evidence=[ev["event_id"]], created_at=ev["ts"])
        ledger.propose(cand)
        ids[key] = cand["candidate_id"]

    ts = dict(ts="2026-11-02T09:00:00", actor="auto", reason="2 compatible events, 1 strong")
    add("waiting", candidates.TYPE_PAIR, "Greetings, human.", "hey!",
        said=f"too stiff, my key is {SECRET}", lesson="keep it casual")
    add("in_use", candidates.TYPE_EXAMPLE, "lol same")
    ledger.promote(ids["in_use"], **ts)
    add("discarded", candidates.TYPE_EXAMPLE, "whatever")
    ledger.reject(ids["discarded"], ts="2026-11-02T09:00:00", actor="admin", reason="too rude")
    add("undone", candidates.TYPE_EXAMPLE, "sure thing")
    ledger.promote(ids["undone"], **ts)
    ledger.rollback(ids["undone"], ts="2026-11-03T09:00:00", actor="auto",
                    reason="the person it was for disagreed")
    # Two rewrites of one reply: the first in use, the second waiting.
    add("rival_live", candidates.TYPE_PAIR, "Good day.", "hi")
    ledger.promote(ids["rival_live"], **ts)
    add("rival_new", candidates.TYPE_PAIR, "Good day.", "yo")
    return ids


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ("AGENT_LANG", "AGENT_RUNTIME_DIR", "PROMOTE_AUTO_ENABLED", "ADMIN_IDS",
                 "PERSONA_NAME", "PERSONA_VERSION", "PROMOTE_MIN_SPEAKERS"):
        monkeypatch.delenv(name, raising=False)
    (tmp_path / ".env").write_text(f"LLM_API_KEY={SECRET}\nAGENT_LANG=en\nPERSONA_NAME=Nova\n",
                                   encoding="utf-8")
    value = welcome.Workspace(tmp_path)
    monkeypatch.setattr(sw, "probe_key", lambda *a, **kw: sw.Probe("http://127.0.0.1", 200, ""))
    yield value
    value.close()


@pytest.fixture
def client(workspace):
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as value:
        yield value


@pytest.fixture
def ids(workspace):
    return _seed(workspace.home / "runtime")


def _ledger(workspace, lang="en"):
    return candidates.CandidateLedger(workspace.home / "runtime" / f"candidate_ledger.{lang}.jsonl")


def _error(response):
    assert response.status_code == 400, response.text
    return response.json()["error"]


def test_every_route_needs_the_local_token(client, ids):
    assert client.get("/api/learned").status_code == 403
    assert client.post("/api/learned/decide", json={"id": ids["waiting"], "action": "use"}).status_code == 403


def test_overview_works_with_the_character_stopped(client, ids):
    value = client.get("/api/learned", headers=HEADERS).json()
    assert value["running"] is False and value["lang"] == "en"
    assert value["totals"] == {"in_use": 2, "observing": 2, "set_aside": 2}
    assert value["tab"] == "in_use" and value["count"] == 2
    assert {row["id"] for row in value["items"]} == {ids["in_use"], ids["rival_live"]}
    row = next(r for r in value["items"] if r["id"] == ids["in_use"])
    assert row["chat"]["platform"] == "telegram" and row["chat"]["kind"] == "group"
    assert row["chat"]["tail"] == "…456789" and row["kind"] == "repeat" and row["when"] > 0
    waiting = client.get("/api/learned?tab=observing&limit=1", headers=HEADERS).json()
    assert waiting["count"] == 2 and len(waiting["items"]) == 1
    aside = client.get("/api/learned?tab=set_aside", headers=HEADERS).json()["items"]
    assert {row["state"]: row["decided"]["by"] for row in aside} == {"rejected": "person", "rolled_back": "reactions"}
    assert _error(client.get("/api/learned?tab=bogus", headers=HEADERS)) == "learned_invalid"
    assert _error(client.get("/api/learned?lang=../x", headers=HEADERS)) == "learned_invalid"


def test_nothing_secret_or_persona_internal_leaves(client, workspace, ids):
    response = client.get("/api/learned?tab=observing", headers=HEADERS)
    assert response.status_code == 200
    assert SECRET not in response.text and "persona_hash" not in response.text
    said = learned.item(workspace, ids["waiting"])["events"][0]["said"]
    assert said == "too stiff, my key is ***"


def test_an_empty_home_has_nothing_yet(client):
    value = client.get("/api/learned", headers=HEADERS).json()
    assert value["totals"] == dict.fromkeys(learned.TABS, 0) and value["items"] == []
    assert value["langs"] == [{"code": "en", "count": 0, "current": True}]


def test_the_other_language_pool_is_listed_and_readable(client, workspace, ids):
    zh = _seed(workspace.home / "runtime", "zh")
    value = client.get("/api/learned", headers=HEADERS).json()
    assert {p["code"]: p["count"] for p in value["langs"]} == {"en": 6, "zh": 6}
    other = client.get("/api/learned?lang=zh&tab=observing", headers=HEADERS).json()
    assert other["lang"] == "zh" and other["current"] == "en"
    assert learned.item(workspace, zh["waiting"], "zh")["lang"] == "zh"


def test_one_item_in_full_says_where_it_stands(workspace, ids):
    item = learned.item(workspace, ids["waiting"])
    assert item["tab"] == "observing" and item["kind"] == "wording"
    assert item["better"] == "hey!" and item["lesson"] == "keep it casual"
    event = item["events"][0]
    assert event["who"] == "Alice" and event["self"] is False and event["said"]
    assert item["expires"] > 0
    assert item["actions"] == [] and item["replaces"] == ""
    assert item["decided"] is None


def test_the_master_switch_off_sets_nothing_aside(workspace, ids):
    with workspace.env.open("a", encoding="utf-8") as handle:
        handle.write("PROMOTE_AUTO_ENABLED=false\n")
    assert learned.item(workspace, ids["waiting"])["expires"] == 0


def test_decided_items_explain_who_and_why(workspace, ids):
    done = learned.item(workspace, ids["undone"])
    assert done["tab"] == "set_aside" and done["decided"] == {"by": "reactions", "why": ""}
    # What a rule or the character withdrew comes back; a person's own undo does not.
    assert done["actions"] == ["bring_back"] and done["expires"] == 0
    gone = learned.item(workspace, ids["discarded"])
    assert gone["decided"]["by"] == "person" and gone["actions"] == []
    live = learned.item(workspace, ids["in_use"])
    assert live["actions"] == ["undo"] and live["decided"]["by"] == "reactions"


def test_undo_and_bring_back_write_the_ledger_and_views(client, workspace, ids):
    view = workspace.home / "runtime" / "promoted.feedback.en.jsonl"
    undone = client.post("/api/learned/decide", headers=HEADERS,
                         json={"id": ids["rival_live"], "action": "undo"}).json()
    # A person's undo is final from this page.
    assert undone["tab"] == "set_aside" and undone["state"] == "rolled_back" and undone["actions"] == []
    assert undone["decided"]["by"] == "person"
    assert ids["rival_live"] not in view.read_text(encoding="utf-8")
    assert _error(client.post("/api/learned/decide", headers=HEADERS,
                              json={"id": ids["rival_live"], "action": "bring_back"})) == "learned_changed"
    _ledger(workspace).reject(ids["rival_new"], ts=_ago(1), actor=candidates.ACTOR_CHARACTER, reason="too short")
    back = client.post("/api/learned/decide", headers=HEADERS,
                       json={"id": ids["rival_new"], "action": "bring_back"}).json()
    assert back["tab"] == "in_use" and back["decided"]["by"] == "person"
    assert ids["rival_new"] in view.read_text(encoding="utf-8")
    assert _ledger(workspace).get(ids["rival_new"])["history"][-1]["actor"] == learned.ACTOR


def test_decide_refusals(client, workspace, ids):
    post = lambda body: client.post("/api/learned/decide", headers=HEADERS, json=body)  # noqa: E731
    for old in ("promote", "keep", "discard", "use", "set_aside"):
        assert _error(post({"id": ids["waiting"], "action": old})) == "learned_invalid"
    assert _error(post({"id": "../x", "action": "undo"})) == "learned_invalid"
    assert _error(post({"id": "nope", "action": "undo"})) == "learned_unknown"
    # A person's own discard is never brought back.
    assert _error(post({"id": ids["discarded"], "action": "bring_back"})) == "learned_changed"
    assert _error(post({"id": ids["waiting"], "action": "undo"})) == "learned_changed"
    assert _ledger(workspace).get(ids["discarded"])["state"] == candidates.STATE_REJECTED


def test_a_busy_lock_is_refused(client, workspace, ids, monkeypatch):
    class Held(learned.FileLock):
        def acquire(self):
            raise learned.LockUnavailable("held")

    monkeypatch.setattr(learned, "FileLock", Held)
    assert _error(client.post("/api/learned/decide", headers=HEADERS,
                              json={"id": ids["in_use"], "action": "undo"})) == "learned_busy"
    assert _ledger(workspace).get(ids["in_use"])["state"] == candidates.STATE_PROMOTED


def test_a_running_character_decides_its_own_pool(client, workspace, ids, monkeypatch):
    calls = []

    async def call(method, path, **kwargs):
        calls.append((method, path, kwargs))
        return {"ok": True}

    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    monkeypatch.setattr(workspace, "_activity_call", call)
    assert client.get("/api/learned", headers=HEADERS).json()["running"] is True
    response = client.post("/api/learned/decide", headers=HEADERS,
                           json={"id": ids["in_use"], "action": "undo"})
    assert response.status_code == 200
    assert calls == [("POST", f"/api/dashboard/candidates/{ids['in_use']}/rollback",
                      {"json": {"reason": "on the page"}})]
    # The service writes; the page did not touch the files itself.
    assert _ledger(workspace).get(ids["in_use"])["state"] == candidates.STATE_PROMOTED


def test_the_other_pool_is_decided_here_even_while_running(client, workspace, ids, monkeypatch):
    zh = _seed(workspace.home / "runtime", "zh")

    async def call(*args, **kwargs):
        raise AssertionError("the running character does not hold the other pool")

    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    monkeypatch.setattr(workspace, "_activity_call", call)
    done = client.post("/api/learned/decide", headers=HEADERS,
                       json={"id": zh["in_use"], "action": "undo", "lang": "zh"}).json()
    assert done["state"] == "rolled_back" and done["lang"] == "zh"


@pytest.mark.parametrize("raised, code", [("activity_changed", "learned_changed"),
                                          ("activity_unavailable", "learned_unavailable")])
def test_running_character_refusals(client, workspace, ids, monkeypatch, raised, code):
    async def call(*args, **kwargs):
        raise ValueError(raised)

    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    monkeypatch.setattr(workspace, "_activity_call", call)
    assert _error(client.post("/api/learned/decide", headers=HEADERS,
                              json={"id": ids["in_use"], "action": "undo"})) == code


def test_activity_turned_off_falls_back_to_the_files(client, workspace, ids, monkeypatch):
    async def call(*args, **kwargs):
        return {"off": True}

    monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
    monkeypatch.setattr(workspace, "_activity_call", call)
    done = client.post("/api/learned/decide", headers=HEADERS,
                       json={"id": ids["in_use"], "action": "undo"}).json()
    assert done["state"] == "rolled_back"


def _env_add(workspace, text):
    with workspace.env.open("a", encoding="utf-8") as handle:
        handle.write(text)


def test_everything_in_scope_by_default(client, ids):
    value = client.get("/api/learned", headers=HEADERS).json()
    assert all(row["gap"] == "" for row in value["items"])


@pytest.mark.parametrize("extra", ["PERSONA_VERSION=fresh-1\n", "PERSONA_NAME=Echo\n"])
def test_an_earlier_character_is_not_shown_as_in_use(client, workspace, ids, extra):
    _env_add(workspace, extra)
    value = client.get("/api/learned", headers=HEADERS).json()
    # Counted and listed in one place: under Set aside, never as in use or observed.
    assert value["totals"] == {"in_use": 0, "observing": 0, "set_aside": 6}
    assert value["items"] == []
    aside = client.get("/api/learned?tab=set_aside", headers=HEADERS).json()["items"]
    assert len(aside) == 6 and {row["gap"] for row in aside} == {"persona"}
    assert {row["state"] for row in aside if row["tab"] == "set_aside"} >= {"promoted", "proposed"}
    item = learned.item(workspace, ids["waiting"])
    assert item["gap"] == "persona" and item["actions"] == []
    # Bringing it back would change nothing the character says, so it is refused, not faked.
    assert _error(client.post("/api/learned/decide", headers=HEADERS,
                              json={"id": ids["waiting"], "action": "bring_back"})) == "learned_scope"
    assert _ledger(workspace).get(ids["waiting"])["state"] == candidates.STATE_PROPOSED
    done = client.post("/api/learned/decide", headers=HEADERS,
                       json={"id": ids["in_use"], "action": "undo"}).json()
    assert done["state"] == "rolled_back"


def test_a_lineage_from_another_document_is_another_character(client, workspace, ids):
    (workspace.home / "runtime" / "persona_lineage.json").write_text(
        json.dumps({"lineages": {"": ["0123456789ab"]}}), encoding="utf-8")
    rows = client.get("/api/learned?tab=set_aside", headers=HEADERS).json()["items"]
    assert {row["gap"] for row in rows} == {"persona"}


def test_the_other_languages_items_say_so(client, workspace, ids):
    zh = _seed(workspace.home / "runtime", "zh")
    value = client.get("/api/learned?lang=zh&tab=observing", headers=HEADERS).json()
    assert {row["gap"] for row in value["items"]} == {"lang"}
    item = learned.item(workspace, zh["waiting"], "zh")
    assert item["gap"] == "lang"


def _page_item(workspace, conv, speaker):
    """A waiting rewrite taught twice in the page chat by its sender."""
    runtime = workspace.home / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    ledger = candidates.CandidateLedger(runtime / "candidate_ledger.en.jsonl")
    log = evidence.EvidenceLog(runtime / "evidence.en.jsonl")
    events = []
    for day in (5, 4):
        ev = evidence.make_event(
            kind=evidence.KIND_REACTION, ts=_ago(day), lang="en", platform="browser",
            conv_id=conv, persona="Nova", speaker_id=speaker, speaker_name="you", recipient_id=speaker,
            reply="Salutations.", reaction_text=f"say hi ({day})", directed=True, direction="reply",
            reaction_type="correction", adjudication={"accept": True, "better": "hi", "reason": "shorter"})
        log.append(ev)
        events.append(ev)
    cand = candidates.make_candidate(
        ctype=candidates.TYPE_PAIR, scope=candidates.scope_from_event(events[0]),
        payload={"reply": "Salutations.", "better": "hi"},
        evidence=[e["event_id"] for e in events], created_at=events[0]["ts"])
    ledger.propose(cand)
    return cand["candidate_id"]


def test_an_earlier_page_chat_is_not_in_use(client, workspace):
    cid = _page_item(workspace, "dm:browser:oldconv1234", "browser:oldconv1234")
    (workspace.home / "runtime" / "page.owner").write_text("newconv5678", encoding="utf-8")
    item = learned.item(workspace, cid)
    assert item["gap"] == "chat" and item["actions"] == []
    # The summary's counts and the tabs' agree: nothing out of use is counted as observed.
    value = client.get("/api/learned?tab=set_aside", headers=HEADERS).json()
    assert value["totals"] == {"in_use": 0, "observing": 0, "set_aside": 1}
    assert [row["id"] for row in value["items"]] == [cid] and item["tab"] == "set_aside"
    # The page's own chat is named by the page, never by the placeholder it sends.
    assert all(ev["who"] == "" and ev["self"] for ev in item["events"])


def test_a_reset_page_chat_item_in_use_is_counted_under_set_aside(client, workspace):
    cid = _page_item(workspace, "dm:browser:oldconv1234", "browser:oldconv1234")
    _ledger(workspace).promote(cid, ts="2026-11-07T10:00:00", actor="auto", reason="2 compatible events, 1 strong")
    (workspace.home / "runtime" / "page.owner").write_text("oldconv1234", encoding="utf-8")
    before = client.get("/api/learned", headers=HEADERS).json()
    assert before["totals"]["in_use"] == 1
    owner = workspace.home / "runtime" / "page.owner"
    owner.write_text("newconv5678", encoding="utf-8")
    # The owner is cached by modification time, which a fast rewrite may not move.
    stamp = owner.stat().st_mtime + 5
    os.utime(owner, (stamp, stamp))
    after = client.get("/api/learned", headers=HEADERS).json()
    assert after["totals"] == {"in_use": 0, "observing": 0, "set_aside": 1}
    assert after["items"] == []
    item = learned.item(workspace, cid)
    assert item["tab"] == "set_aside" and item["state"] == "promoted" and item["gap"] == "chat"


def test_every_reason_an_item_is_not_in_use_has_words_on_the_page():
    assert {f"character.gap_{gap}" for gap in ("lang", "persona", "chat")} <= page_words().keys()


def test_a_runtime_folder_outside_the_home_is_refused(client, workspace, tmp_path):
    with workspace.env.open("a", encoding="utf-8") as handle:
        handle.write(f"AGENT_RUNTIME_DIR={tmp_path.parent / 'elsewhere'}\n")
    assert _error(client.get("/api/learned", headers=HEADERS)) == "learned_unavailable"


def test_a_configured_runtime_folder_inside_the_home_is_used(client, workspace):
    _seed(workspace.home / "state")
    with workspace.env.open("a", encoding="utf-8") as handle:
        handle.write("AGENT_RUNTIME_DIR=state\n")
    assert client.get("/api/learned", headers=HEADERS).json()["totals"]["in_use"] == 2


# ------------------------------------------------- the character decides ----

def _approved(workspace, reply):
    """A reply two people approved: only the character can settle it."""
    runtime = workspace.home / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    ledger, log = _ledger(workspace), evidence.EvidenceLog(runtime / "evidence.en.jsonl")
    now = datetime.now().replace(microsecond=0)
    events = []
    for n, uid in enumerate(("u1", "u2")):
        ev = _event(reply, "ha, love it", rtype="positive", speaker=uid, name=uid,
                    ts=(now - timedelta(hours=2 - n)).isoformat())
        log.append(ev)
        events.append(ev)
    cand = candidates.make_candidate(
        ctype=candidates.TYPE_EXAMPLE, scope=candidates.scope_from_event(events[0]),
        payload={"reply": reply}, evidence=[e["event_id"] for e in events],
        created_at=(now - timedelta(hours=3)).isoformat())
    ledger.propose(cand)
    return cand["candidate_id"], [e["event_id"] for e in events], events[-1]["ts"]


def test_an_observed_item_says_when_it_is_set_aside(client, workspace):
    from persona_agent import promotion
    cid, _, newest = _approved(workspace, "lol same")
    # As learning._expire_observing: the newest reaction plus PROMOTE_OBSERVE_MAX_DAYS.
    assert learned.item(workspace, cid)["expires"] == promotion.epoch(newest) + 30 * 86400
    _env_add(workspace, "PROMOTE_JUDGE_ENABLED=false\n")
    assert learned.item(workspace, cid)["expires"] == 0
    _env_add(workspace, "PROMOTE_JUDGE_ENABLED=true\nPROMOTE_OBSERVE_MAX_DAYS=0\n")
    assert learned.item(workspace, cid)["expires"] == 0


def test_what_the_character_decided_says_so_and_why(client, workspace):
    adopted, _, _ = _approved(workspace, "fair point")
    dropped, _, _ = _approved(workspace, "whatever")
    ledger = _ledger(workspace)
    ledger.promote(adopted, ts="2026-11-10T10:00:00", actor="character",
                   reason="It matches how I talk.", judge="adoption-judge/1")
    ledger.reject(dropped, ts="2026-11-10T10:00:00", actor="character",
                  reason="It reads as dismissive.", judge="adoption-judge/1")
    used = learned.item(workspace, adopted)
    assert used["decided"] == {"by": "character", "why": "It matches how I talk."}
    aside = learned.item(workspace, dropped)
    assert aside["decided"]["by"] == "character" and aside["actions"] == ["bring_back"]


def test_bring_back_follows_the_ledger_and_writes_a_person(client, workspace):
    cid, _, _ = _approved(workspace, "whatever")
    _ledger(workspace).reject(cid, ts="2026-11-10T10:00:00", actor="character",
                              reason="It reads as dismissive.")
    back = client.post("/api/learned/decide", headers=HEADERS,
                       json={"id": cid, "action": "bring_back"}).json()
    assert back["tab"] == "in_use" and back["decided"]["by"] == "person"
    last = _ledger(workspace).get(cid)["history"][-1]
    assert last["state"] == "promoted" and last["actor"] == learned.ACTOR
    rows = (workspace.home / "runtime" / "promoted.examples.en.jsonl").read_text(encoding="utf-8")
    assert "whatever" in rows


def test_the_time_limit_says_so_and_is_brought_back_exactly_when_the_ledger_allows(client, workspace):
    from persona_agent import learning
    cid, _, _ = _approved(workspace, "sure thing")
    _ledger(workspace).reject(cid, ts="2026-11-10T10:00:00", actor="auto",
                              reason=learning.REASON_EXPIRED.format(days="30"),
                              judge=getattr(candidates, "JUDGE_EXPIRY", learning.RULES_VERSION))
    item = learned.item(workspace, cid)
    assert item["decided"] == {"by": "time", "why": "", "days": "30"}
    assert ("bring_back" in item["actions"]) == candidates.restorable(_ledger(workspace).get(cid))


def test_a_rule_says_which_rule(client, workspace):
    from persona_agent import learning
    cid, _, _ = _approved(workspace, "you idiot")
    _ledger(workspace).reject(cid, ts="2026-11-10T10:00:00", actor="auto",
                              reason=learning.REASON_POLICY, judge=learning.RULES_VERSION)
    item = learned.item(workspace, cid)
    assert item["decided"] == {"by": "rule", "why": "policy"} and item["actions"] == []
