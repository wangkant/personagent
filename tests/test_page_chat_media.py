"""The page's chat: pictures the character sends, and messages it sends later."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import os
import time

from fastapi.testclient import TestClient
import httpx
from PIL import Image
import pytest

from helpers import page_words
from persona_agent import setup_wizard as sw
from persona_agent import pagechat, welcome
from persona_agent.llm import ProviderError
from persona_agent.outbox import HandleStore, Outbox

TOKEN = "test-local-capability"
HEADERS = {welcome.TOKEN_HEADER: TOKEN}
# The smallest PNG: one transparent pixel.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


@pytest.fixture
def workspace(tmp_path):
    value = welcome.Workspace(tmp_path)
    sw.write_env(value.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "token"})
    yield value
    value.close()


@pytest.fixture
def client(workspace):
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as value:
        yield value


def _replying(monkeypatch, workspace, replies, events=None):
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)

    class Connector:
        def __init__(self, *args, **kwargs):
            pass

        async def send_event(self, event):
            if events is not None:
                events.append(event)
            return {"replies": replies}

    monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)


def test_a_picture_reply_is_kept_shown_and_served_only_to_the_page(client, workspace, monkeypatch):
    _replying(monkeypatch, workspace, [{"type": "text", "text": "look"},
                                       {"type": "image", "b64": base64.b64encode(PNG).decode()}])
    answer = client.post("/api/chat", headers=HEADERS, json={"text": "hi"}).json()
    picture = answer["rows"][-1]["picture"]
    assert [row.get("text") for row in answer["rows"][:2]] == ["hi", "look"]
    assert pagechat.PICTURE_NAME.fullmatch(picture)
    served = client.get(f"/api/chat/picture/{picture}", headers=HEADERS)
    assert served.status_code == 200 and served.content == PNG
    assert served.headers["content-type"] == "image/png"
    assert client.get(f"/api/chat/picture/{picture}").status_code == 403

    # One of yours: chosen, then sent above its words. Without a model for pictures the page offers none.
    def choose(data):
        return client.post("/api/chat/picture", headers=HEADERS, content=data).json()

    assert client.get("/api/state", headers=HEADERS).json()["pictures"] is False
    sw.write_env(workspace.env, {f"VISION_{name}": "https://x.example/v1" for name in ("MODEL", "API_KEY", "BASE_URL")})
    assert client.get("/api/state", headers=HEADERS).json()["pictures"] is True
    assert [choose(data)["error"] for data in (b"<svg/>", PNG[:20], PNG + b"0" * pagechat.MAX_PICTURE)] == [
        "avatar_type", "avatar_type", "avatar_too_large"]
    large, bitmap = io.BytesIO(), Image.effect_noise((2000, 1000), 90)
    bitmap.save(large, format="PNG")
    mine = [choose(PNG)["name"], choose(large.getvalue())["name"]]
    assert client.get(f"/api/chat/picture/{mine[1]}", headers=HEADERS).status_code == 404
    events = []
    _replying(monkeypatch, workspace, [{"type": "image", "reason": "excuse", "b64": ""}], events)
    for wrong in (["../../.env"], ["a" * 40 + ".png"], [f"{n}" for n in range(9)]):
        assert client.post("/api/chat", headers=HEADERS, json={"pictures": wrong}).json()["error"] == "invalid_message"
    assert client.post("/api/chat", headers=HEADERS, json={"text": "these", "pictures": mine}).status_code == 502
    last = workspace.thread()[-1]
    assert [row.get("failed") for row in client.get("/api/chats/messages?id=page", headers=HEADERS).json()["rows"][-3:]] == [
        None, None, "chat_failed"]
    _replying(monkeypatch, workspace, [{"type": "text", "text": "nice"}], events)
    rows = client.post("/api/chat", headers=HEADERS, json={"text": "these", "retry": last["seq"], "after": last["seq"]}
                       ).json()["rows"]
    assert [(row["text"], row.get("picture"), row.get("failed")) for row in rows] == [
        ("", mine[0], None), ("", mine[1], None), ("these", None, None), ("nice", None, None)]
    assert events[0]["segments"] == events[1]["segments"]
    small, reduced, words = events[1]["segments"]
    assert base64.b64decode(small["b64"]) == PNG and words == {"type": "text", "text": "\nthese"}
    assert Image.open(io.BytesIO(base64.b64decode(reduced["b64"]))).size == (1600, 800)
    assert client.get(f"/api/chat/picture/{mine[1]}", headers=HEADERS).content == large.getvalue()

    # Still there for a page opened again.
    again = welcome.Workspace(workspace.home)
    try:
        assert [m["picture"] for m in again.thread() if m.get("picture")] == [picture, *mine]
    finally:
        again.close()


def test_the_picture_route_reads_nothing_but_stored_pictures(client, workspace, tmp_path):
    (workspace.home / ".env").write_text("LLM_API_KEY=secret\n", encoding="utf-8")
    name = workspace._keep_picture(base64.b64encode(PNG).decode())
    for bad in ("..%2F..%2F.env", "..%5C..%5C.env", "%2Fetc%2Fpasswd", "C%3A%5CWindows%5Cwin.ini",
                ".env", name.upper(), name + ".png", name[:-4] + ".txt", "..", "%2E%2E"):
        response = client.get(f"/api/chat/picture/{bad}", headers=HEADERS)
        # A bare ".." is folded by the client into another route, which refuses a GET.
        assert response.status_code in (404, 405), bad
        assert b"secret" not in response.content
    assert workspace.picture("../../.env") is None and workspace.picture(str(workspace.env)) is None


def test_a_linked_picture_is_refused(client, workspace, tmp_path):
    outside = tmp_path / "outside.png"
    outside.write_bytes(PNG)
    link = workspace._pictures / ("a" * 40 + ".png")
    workspace._pictures.mkdir(parents=True, exist_ok=True)
    workspace._append([{"role": "assistant", "picture": link.name}])
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("this system does not let the test create a symbolic link")
    assert client.get(f"/api/chat/picture/{link.name}", headers=HEADERS).status_code == 404


def test_a_pictures_folder_that_leads_elsewhere_is_refused(client, workspace, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    name = "b" * 40 + ".png"
    (elsewhere / name).write_bytes(PNG)
    workspace._pictures.parent.mkdir(parents=True, exist_ok=True)
    workspace._append([{"role": "assistant", "picture": name}])
    try:
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(elsewhere), str(workspace._pictures))
        else:
            os.symlink(elsewhere, workspace._pictures, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("this system does not let the test link a folder")
    assert client.get(f"/api/chat/picture/{name}", headers=HEADERS).status_code == 404
    # Nor is anything stored there or removed from there.
    assert workspace._keep_picture(base64.b64encode(PNG).decode()) == ""
    workspace.reset_chat()
    assert (elsewhere / name).is_file()


def test_a_picture_no_message_shows_is_not_served(client, workspace):
    name = workspace._keep_picture(base64.b64encode(PNG).decode())
    assert (workspace._pictures / name).is_file()
    assert client.get(f"/api/chat/picture/{name}", headers=HEADERS).status_code == 404
    workspace._append([{"role": "assistant", "picture": name}])
    assert client.get(f"/api/chat/picture/{name}", headers=HEADERS).status_code == 200


def test_a_link_in_the_pictures_folder_is_never_written_through(workspace, tmp_path):
    outside = tmp_path / "outside.png"
    workspace._pictures.mkdir(parents=True, exist_ok=True)
    link = workspace._pictures / f"{hashlib.sha256(PNG).hexdigest()[:40]}.png"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("this system does not let the test create a symbolic link")
    assert workspace._keep_picture(base64.b64encode(PNG).decode()) == ""
    assert not outside.exists()


def test_a_removed_picture_is_missing_and_what_is_not_a_picture_is_not_kept(client, workspace):
    name = workspace._keep_picture(base64.b64encode(PNG).decode())
    workspace._append([{"role": "assistant", "picture": name}])
    (workspace._pictures / name).unlink()
    assert client.get(f"/api/chat/picture/{name}", headers=HEADERS).status_code == 404
    assert workspace._keep_picture(base64.b64encode(b"<svg onload=x>").decode()) == ""
    assert workspace._keep_picture("not base64!") == ""


def test_pictures_leave_with_the_messages_that_showed_them(monkeypatch, workspace):
    _replying(monkeypatch, workspace, [{"type": "image", "b64": base64.b64encode(PNG).decode()}])
    asyncio.run(workspace.chat("hi"))
    workspace.reset_chat()
    assert list(workspace._pictures.iterdir()), "New chat keeps what was said before it"
    workspace.clear_chat()
    assert not list(workspace._pictures.iterdir())
    asyncio.run(workspace.chat("hi"))
    sw.write_env(workspace.env, {"MEMORY_KEEP_RECENT": "false"})
    workspace.reset_chat()
    assert not workspace._history and not list(workspace._pictures.iterdir()), "nothing is kept without a log"


def test_new_chat_keeps_the_earlier_one_above_a_break_and_from_the_character(client, workspace, monkeypatch):
    from persona_agent import dm
    _replying(monkeypatch, workspace, [{"type": "text", "text": "here"}])
    client.post("/api/chat", headers=HEADERS, json={"text": "first"})
    rows = client.post("/api/chat/reset", headers=HEADERS, json={}).json()["rows"]
    assert [row["kind"] for row in rows] == ["said", "self", "break"]
    rows = client.post("/api/chat", headers=HEADERS, json={"text": "second", "after": rows[-1]["seq"]}).json()["rows"]
    assert [(row["kind"], row.get("text")) for row in rows] == [("break", None), ("said", "second"), ("self", "here")]
    assert [turn["content"] for turn in dm._page_turns(workspace._history_path, workspace._conversation)] == [
        "second", "here"]
    sw.write_env(workspace.env, {"PERSONA_NAME": "Mira", "AGENT_LANG": "en"})
    client.post("/api/chat", headers=HEADERS, json={"text": "Mira remember I row"})
    assert [turn["content"] for turn in dm._page_turns(workspace._history_path, workspace._conversation)] == [
        "second", "here"], "a memory command is no turn"


def test_a_turn_without_an_answer_says_why_and_a_paused_character_is_not_started(client, workspace, monkeypatch):
    from persona_agent.chatlog import ChatLog
    _replying(monkeypatch, workspace, [])
    log, key = ChatLog(workspace.home / "runtime" / "log"), workspace._page_key()

    async def send(url, token, conversation, text, pictures):
        log.note(key, "owner", False, "passed", 1, why="Only a greeting.")
        log.take(key, [])
        return {"replies": [], "quiet": "passed"}

    monkeypatch.setattr(pagechat, "send_chat_items", send)
    said = client.post("/api/chat", headers=HEADERS, json={"text": "hi"}).json()
    assert [(row["kind"], row.get("reason"), row.get("why")) for row in said["rows"]] == [
        ("said", None, None), ("quiet", "passed", "Only a greeting.")]
    assert "greeting" not in workspace._history_path.read_text(encoding="utf-8")
    log.forget_whys(key)
    again = client.get("/api/chats/messages?id=page", headers=HEADERS).json()
    assert again["rows"][-1]["why"] == "" and again["cut"] != said["cut"]
    (page, *_rest) = client.get("/api/chats", headers=HEADERS).json()["chats"]
    assert page["id"] == "page" and page["quiet"] == {"reason": "passed", "count": 1}
    started = []
    monkeypatch.setattr(workspace.services, "start_agent", lambda: started.append(1))
    workspace.held = True
    refused = client.post("/api/chat", headers=HEADERS, json={"text": "hi"})
    assert refused.status_code == 400 and refused.json() == {"error": "paused"} and not started


def test_a_line_that_left_the_characters_record_leaves_the_page(client, workspace, monkeypatch):
    """By whichever way of forgetting, in an earlier chat of the page too."""
    from persona_agent.chatlog import ChatLog
    _replying(monkeypatch, workspace, [{"type": "text", "text": "noted"}])
    log = ChatLog(workspace.home / "runtime" / "log")
    client.post("/api/chat", headers=HEADERS, json={"text": "I keep bees"})
    key = workspace._page_key()
    log.take(key, [{"seq": 1, "t": time.time(), "user_id": "browser:x", "text": "I keep bees"},
                   {"seq": 2, "t": time.time(), "self": True, "text": "noted"}])
    client.post("/api/chat/reset", headers=HEADERS, json={})
    before = client.get("/api/chats/messages?id=page", headers=HEADERS).json()
    client.get("/api/chats", headers=HEADERS)
    log.forget(key, lambda row: "bees" in row["text"])
    client.get("/api/chats", headers=HEADERS)
    after = client.get("/api/chats/messages?id=page", headers=HEADERS).json()
    assert [row.get("text") for row in after["rows"]] == ["noted", None]
    assert after["cut"] != before["cut"]
    assert "bees" not in workspace._history_path.read_text(encoding="utf-8")
    # Forgotten in the terminal while the page was closed: it is gone when the page opens.
    log.forget(key, lambda row: row["text"] == "noted")
    again = welcome.Workspace(workspace.home)
    try:
        again.tidy()
        assert [m["role"] for m in again._history] == ["break"]
    finally:
        again.close()


def test_without_a_log_a_line_the_character_no_longer_holds_leaves_the_page(client, workspace, monkeypatch):
    """What only grew too old stays; what was forgotten would else be read back as history."""
    from persona_agent.recent import RecentStore
    sw.write_env(workspace.env, {"MEMORY_LOG_DAYS": "0"})
    _replying(monkeypatch, workspace, [{"type": "text", "text": "noted"}])
    bees = "I keep bees " + "x" * 3000
    for text in (bees, "I like rain"):
        client.post("/api/chat", headers=HEADERS, json={"text": text})
    workspace._append([{"role": "user", "text": "hello?", "failed": "chat_failed"}])
    now, key = time.time(), workspace._page_key()
    rows = [{"role": role, "content": text, "t": now, "seq": seq} for seq, (role, text) in enumerate(
        (("user", bees), ("assistant", "noted"), ("user", "I like rain"), ("assistant", "noted")), 2)]

    def kept(held: list, seq: int = 5) -> list:
        store = RecentStore(workspace.home / "runtime" / "recent.json")
        if held:
            store.put(key, {"dm": held, "seq": seq, "last_at": now})
        store.write()
        shown = client.get("/api/chats/messages?id=page", headers=HEADERS).json()["rows"]
        return [row["text"] for row in shown if row["kind"] == "said"]
    both = [bees, "I like rain", "hello?"]
    assert kept(rows) == both, "one that was never answered stands in no line, and stays"
    assert kept([]) == both and kept(rows) == both, "the whole chat was too old"
    assert kept(rows[2:], seq=60) == both and kept(rows) == both, "the first lines were too many"
    # Read back from the page four days later, as lines without a time.
    back = [{**row, "t": 0.0} for row in rows]
    assert kept(back) == both and kept(back[1:]) == both[1:]
    assert "bees" not in workspace._history_path.read_text(encoding="utf-8")


def test_a_failed_message_is_kept_unanswered_and_can_be_sent_again(monkeypatch, workspace, tmp_path):
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)

    class Connector:
        def __init__(self, *args, **kwargs):
            pass

        async def send_event(self, event):
            raise ConnectionError("down")

    monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
    with pytest.raises(ConnectionError):
        asyncio.run(workspace.chat("hi"))
    expected = workspace.thread()
    assert [(m["seq"], m["text"], m["failed"]) for m in expected] == [(1, "hi", "chat_failed")]
    again = welcome.Workspace(workspace.home)
    try:
        assert again.thread() == expected, "a restart keeps it"
    finally:
        again.close()
    # The character never had that turn.
    from persona_agent import dm
    assert dm._page_turns(workspace._history_path, workspace._conversation) == []
    _replying(monkeypatch, workspace, [{"type": "text", "text": "here"}])
    asyncio.run(workspace.chat("hi", retry=1))
    assert [(m["text"], m.get("failed")) for m in workspace.thread()] == [
        ("hi", None), ("here", None)]


def _failing_first(monkeypatch, workspace, on_loss, losses=1):
    """A character whose first `losses` answers are lost to `on_loss`; the texts it was sent."""
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
    sent = []

    class Connector:
        def __init__(self, url, token, **kwargs):
            pass

        async def send_event(self, event):
            sent.append(event["text"])
            if len(sent) <= losses:
                on_loss()
                raise ConnectionError("gone")
            return {"replies": [{"type": "text", "text": "here"}]}

    monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
    return sent


@pytest.mark.parametrize("saves", [1, 2, 3])
def test_a_setting_saved_during_a_reply_does_not_cost_the_reply(monkeypatch, workspace, saves):
    """Each save restarts the character under the message; the page would blame the model service."""
    sent = _failing_first(monkeypatch, workspace, workspace._restart_agent, saves)
    asyncio.run(workspace.chat("hi"))
    assert sent == ["hi"] * (saves + 1)
    assert [(m["text"], m.get("failed")) for m in workspace.thread()] == [("hi", None), ("here", None)]


def test_a_reply_lost_without_a_restart_is_not_asked_for_twice(monkeypatch, workspace):
    sent = _failing_first(monkeypatch, workspace, lambda: None)
    with pytest.raises(ConnectionError):
        asyncio.run(workspace.chat("hi"))
    assert sent == ["hi"] and workspace.thread()[-1]["failed"] == "chat_failed"


def test_a_reply_lost_after_a_restart_is_told_once_the_restarts_end(monkeypatch, workspace):
    saved = iter([workspace._restart_agent])
    sent = _failing_first(monkeypatch, workspace, lambda: next(saved, lambda: None)(), 9)
    with pytest.raises(ConnectionError):
        asyncio.run(workspace.chat("hi"))
    assert sent == ["hi", "hi"] and workspace.thread()[-1]["failed"] == "chat_failed"


def test_a_character_that_does_not_start_keeps_the_message(monkeypatch, workspace):
    def broken():
        raise RuntimeError("agent exited")

    monkeypatch.setattr(workspace.services, "start_agent", broken)
    with pytest.raises(RuntimeError):
        asyncio.run(workspace.chat("hello"))
    assert workspace.thread()[-1]["failed"] == "agent_failed"


def test_without_a_log_the_kept_chat_starts_at_a_turn(monkeypatch, workspace):
    sw.write_env(workspace.env, {"MEMORY_LOG_DAYS": "0"})
    replies = [{"type": "text", "text": "one"}, {"type": "text", "text": "two"},
               {"type": "text", "text": "three"}]
    _replying(monkeypatch, workspace, replies)
    for n in range(13):
        asyncio.run(workspace.chat(f"m{n}"))
    seen, cut = workspace.thread(), workspace._cut
    assert seen[0]["role"] == "user" and seen[0]["text"] != "m0", "never the tail of a reply"
    assert len(seen) <= pagechat.CHAT_KEPT
    again = welcome.Workspace(workspace.home)
    try:
        assert (again.thread(), again._cut) == (seen, cut)
    finally:
        again.close()


def test_the_service_can_reach_the_page_chat_after_a_message(monkeypatch, workspace, tmp_path):
    """What the service records from the page's message gives it a way back, once the page pulls."""
    from persona_agent.connector import event_connector

    events = []
    _replying(monkeypatch, workspace, [{"type": "text", "text": "ok"}], events)
    asyncio.run(workspace.chat("hi"))
    outbox = Outbox(HandleStore(tmp_path / "handles.json"))
    connector = event_connector({**events[0], "connector_id": pagechat.PAGE_CONNECTOR})
    outbox.handles.record(workspace._page_key(), **connector, platform="browser", native=False,
                          conversation_type="dm", conversation_id=workspace._conversation)
    assert outbox.route(workspace._page_key()) is None   # nobody pulls for it yet
    outbox._stamp(pagechat.PAGE_CONNECTOR)
    assert outbox.route(workspace._page_key())["connector_id"] == pagechat.PAGE_CONNECTOR


def test_a_later_message_reaches_the_page_and_its_history_in_order(monkeypatch, workspace):
    _replying(monkeypatch, workspace, [{"type": "text", "text": "first"}])
    asyncio.run(workspace.chat("hi"))
    seen = workspace._seq
    status = workspace.take_delivery({"conversation_key": workspace._page_key(), "reason": "follow_up",
                                      "items": [{"type": "text", "text": "noted"},
                                                {"type": "image", "b64": base64.b64encode(PNG).decode()}]})
    assert status == ("sent", 2)
    later = [m for m in workspace.thread() if m["seq"] > seen]
    assert [m.get("text") for m in later] == ["noted", None] and later[1]["picture"]
    assert [m["seq"] for m in later] == [seen + 1, seen + 2]
    again = welcome.Workspace(workspace.home)
    try:
        assert [m.get("text") for m in again.thread()] == ["hi", "first", "noted", None]
    finally:
        again.close()
    # A chat that was replaced gets nothing more, and the service stops trying.
    old = workspace._page_key()
    workspace.reset_chat()
    assert workspace.take_delivery({"conversation_key": old, "items": [{"type": "text", "text": "x"}]}) \
        == ("unsupported", 0)
    assert workspace.thread() == []


def test_the_page_pulls_only_its_own_deliveries_and_a_connector_keeps_its_own(monkeypatch, workspace, tmp_path):
    """The real outbox, the page's pull loop, and a platform connector's
    delivery queued beside the page's."""
    async def scenario():
        outbox = Outbox(HandleStore(tmp_path / "handles.json"))
        page_key = workspace._page_key()
        page = {"reply_handle": "", "connector_id": pagechat.PAGE_CONNECTOR, "capabilities": ["outbox"],
                "platform": "browser", "native": False, "conversation_type": "dm",
                "conversation_id": workspace._conversation}
        other = {**page, "connector_id": "telegram-bot", "platform": "telegram", "conversation_id": "42"}
        outbox._stamp("telegram-bot")
        pulls = []

        class Connector(pagechat._connector_type()):
            async def pull_once(self, *, wait_s=25, max_deliveries=10):
                acks, self._pending_acks = self._pending_acks, []
                pulls.append(self.connector_id)
                return await outbox.pull(self.connector_id, wait_s=min(wait_s, 0.5), acks=acks)

        monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
        monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
        loop = asyncio.create_task(workspace.outbox_loop())
        for _ in range(100):
            if outbox.live(pagechat.PAGE_CONNECTOR):
                break
            await asyncio.sleep(0.02)
        theirs = asyncio.create_task(outbox.deliver("telegram:42", other,
                                                    [{"type": "text", "text": "for telegram"}],
                                                    reason="proactive"))
        ours = await asyncio.wait_for(outbox.deliver(page_key, page, [{"type": "text", "text": "for the page"}],
                                                     reason="follow_up"), 10)
        assert ours.status == "sent"
        assert [m["text"] for m in workspace.thread()] == ["for the page"]
        assert not theirs.done() and outbox._queues["telegram:42"][0].items[0]["text"] == "for telegram"
        assert set(pulls) == {pagechat.PAGE_CONNECTOR}
        workspace._closed = True
        loop.cancel()
        theirs.cancel()
        await outbox.aclose()

    asyncio.run(scenario())


def test_a_delivery_during_forgetting_is_not_counted_as_shown(monkeypatch, workspace):
    """What arrives while the chat is forgotten would vanish with it, so it is not acknowledged as sent."""
    async def scenario():
        monkeypatch.setattr(workspace.services, "start_agent", lambda: None)
        asked, release = asyncio.Event(), asyncio.Event()

        async def activity_call(method, path, **kwargs):
            asked.set()
            await release.wait()
            return {"ok": True, "forgotten": 0}

        monkeypatch.setattr(workspace, "_activity_call", activity_call)
        old = workspace._page_key()
        forgetting = asyncio.create_task(workspace.forget_chat())
        await asyncio.wait_for(asked.wait(), 5)
        status = workspace.take_delivery({"conversation_key": old, "items": [{"type": "text", "text": "late"}]})
        release.set()
        await forgetting
        assert status == ("failed", 0)
        assert workspace.thread() == [] and workspace._page_key() != old
        # Afterwards the new chat takes deliveries again.
        assert workspace.take_delivery({"conversation_key": workspace._page_key(),
                                        "items": [{"type": "text", "text": "next"}]}) == ("sent", 1)

    asyncio.run(scenario())


def test_one_page_runs_one_pull_loop(monkeypatch, workspace):
    async def scenario():
        monkeypatch.setattr(workspace.services, "running", lambda name: False)
        first = asyncio.create_task(workspace.outbox_loop())
        await asyncio.sleep(0.05)
        await asyncio.wait_for(workspace.outbox_loop(), 1)
        assert not first.done()
        workspace._closed = True
        first.cancel()

    asyncio.run(scenario())


def test_a_restarted_service_is_pulled_at_once_after_its_outbox_was_off(monkeypatch, workspace):
    """A 404 pauses the pulls for a minute, but a service started since may have the outbox on."""
    async def scenario():
        monkeypatch.setattr(pagechat, "OUTBOX_IDLE_S", 0.05)
        monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
        workspace.services.processes["agent"] = object()
        pulls = []

        class Connector(pagechat._connector_type()):
            async def pull_once(self, *, wait_s=25, max_deliveries=10):
                pulls.append(time.monotonic())
                if len(pulls) == 1:
                    request = httpx.Request("POST", "http://127.0.0.1/v1/outbox")
                    raise httpx.HTTPStatusError("off", request=request,
                                                response=httpx.Response(404, request=request))
                await asyncio.sleep(0.2)
                return {"deliveries": []}

        monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
        loop = asyncio.create_task(workspace.outbox_loop())
        try:
            await asyncio.sleep(0.5)
            assert len(pulls) == 1    # switched off: no pull for now
            workspace.services.processes["agent"] = object()    # restarted, settings read again
            for _ in range(100):
                if len(pulls) > 1:
                    break
                await asyncio.sleep(0.02)
            assert len(pulls) > 1
        finally:
            workspace._closed = True
            loop.cancel()
            workspace.services.processes.pop("agent", None)

    asyncio.run(scenario())


def test_an_older_file_without_numbers(client, workspace):
    workspace._history_path.parent.mkdir(parents=True, exist_ok=True)
    workspace._history_path.write_text(
        '{"conversation": "c1", "messages": [{"role": "user", "text": "a"}, {"role": "assistant", "text": "b"}]}',
        encoding="utf-8")
    older = welcome.Workspace(workspace.home)
    try:
        assert [(m["text"], m["seq"]) for m in older.thread()] == [("a", 1), ("b", 2)]
    finally:
        older.close()
    empty = client.get("/api/chats/messages?id=page&after=0", headers=HEADERS).json()
    assert empty["rows"] == [] and empty["last"] == 0
    assert client.get("/api/chats/messages?id=page&after=x", headers=HEADERS).status_code == 422


def test_the_pull_loop_outlives_settings_it_cannot_read(monkeypatch, workspace):
    """A bad SERVER_PORT, say, while the page runs: the loop waits and pulls once it is fixed."""
    async def scenario():
        monkeypatch.setattr(pagechat, "OUTBOX_IDLE_S", 0.02)
        monkeypatch.setattr(workspace.services, "running", lambda name: name == "agent")
        sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "token", "SERVER_PORT": "80 80"})
        pulls = []

        class Connector(pagechat._connector_type()):
            async def pull_once(self, *, wait_s=25, max_deliveries=10):
                pulls.append(wait_s)
                await asyncio.sleep(0.05)
                return {"deliveries": []}

        monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
        loop = asyncio.create_task(workspace.outbox_loop())
        try:
            await asyncio.sleep(0.2)
            assert not loop.done() and pulls == []
            sw.write_env(workspace.env, {"LLM_API_KEY": "key", "CONNECTOR_TOKEN": "token", "SERVER_PORT": "8080"})
            for _ in range(100):
                if pulls:
                    break
                await asyncio.sleep(0.02)
            assert pulls and not loop.done()
        finally:
            workspace._closed = True
            loop.cancel()

    asyncio.run(scenario())


def test_only_what_the_page_can_show_is_acknowledged_as_sent(workspace):
    key = workspace._page_key()
    picture = {"type": "image", "b64": base64.b64encode(PNG).decode()}
    broken = {"type": "image", "b64": base64.b64encode(b"not a picture").decode()}
    assert workspace.take_delivery({"conversation_key": key, "items": [broken]}) == ("failed", 0)
    assert workspace.take_delivery({"conversation_key": key, "items": [{"type": "voice"}]}) == ("failed", 0)
    assert workspace.thread() == []
    status = workspace.take_delivery({"conversation_key": key, "items": [
        {"type": "text", "text": "look"}, picture, {"type": "video"}, {"type": "text", "text": "after"}]})
    assert status == ("partial", 2)
    shown = workspace.thread()
    assert [m.get("text") for m in shown] == ["look", None] and shown[1]["picture"]
    assert all(m.get("picture") != "" for m in shown)


def test_a_reply_that_cannot_be_shown_leaves_no_empty_picture(monkeypatch, workspace):
    _replying(monkeypatch, workspace, [{"type": "text", "text": "here"}, {"type": "image", "b64": "x"}])
    asyncio.run(workspace.chat("hi"))
    assert [m.get("text") for m in workspace.thread()] == ["hi", "here"]


def _page_agent(tmp_path, fail):
    from helpers import CLOSED_ONEBOT_URL, isolated_agent

    agent = isolated_agent(tmp_path / "agent", qq_onebot_url=CLOSED_ONEBOT_URL)
    agent._typing_delay = lambda chunk: 0.0

    async def chat_dm(history, is_admin=False, pkey="", proactive=False, proactive_cue=""):
        if fail:
            raise TimeoutError("model down")
        return "hi back", ""

    agent._chat_dm = chat_dm
    return agent


def _through(monkeypatch, workspace, agent):
    class Connector(pagechat._connector_type()):
        async def send_event(self, event):
            return await agent.handle_event({**event, "connector_id": self.connector_id})

    monkeypatch.setattr(pagechat, "_connector_type", lambda: Connector)
    monkeypatch.setattr(workspace.services, "start_agent", lambda: None)


def test_a_model_failure_is_reported_in_the_page_and_never_stored(monkeypatch, workspace, tmp_path):
    """Every failure, not once per cooldown, and the casual excuse never becomes a message."""
    fail = [True]
    agent = _page_agent(tmp_path, True)

    async def chat_dm(history, is_admin=False, pkey="", proactive=False, proactive_cue=""):
        if fail[0]:
            raise TimeoutError("model down")
        return "hi back", ""

    agent._chat_dm = chat_dm
    _through(monkeypatch, workspace, agent)
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as client:
        for _ in range(2):
            answer = client.post("/api/chat", headers=HEADERS, json={"text": "hi"})
            assert answer.status_code == 502 and answer.json() == {"error": "chat_failed"}
            assert workspace.thread()[-1]["failed"] == "chat_failed"
        fail[0] = False
        answer = client.post("/api/chat", headers=HEADERS, json={"text": "hi"}).json()
    assert answer["rows"][-1]["text"] == "hi back"
    # The excuse never becomes a message; the unanswered ones stay marked.
    assert [(m["text"], m.get("failed")) for m in workspace.thread()] == [
        ("hi", "chat_failed"), ("hi", "chat_failed"), ("hi", None), ("hi back", None)]


def _refused(status, body):
    request = httpx.Request("POST", "https://models.example/v1/chat/completions")
    return httpx.HTTPStatusError(f"HTTP {status}", request=request,
                                 response=httpx.Response(status, json=body, request=request))


@pytest.mark.parametrize("error, code", [
    (_refused(429, {"error": {"message": "Rate limit exceeded: free-models-per-day"}}), "model_limited"),
    (_refused(402, {"error": {"message": "Payment required"}}), "model_limited"),
    # An empty account answers as a refusal elsewhere, and is not a wrong key.
    (_refused(429, {"error": {"code": "insufficient_quota", "message": "You exceeded your current quota"}}),
     "model_limited"),
    (_refused(401, {"error": {"message": "No auth credentials found"}}), "key_rejected"),
    (_refused(400, {"error": {"message": "API key not valid. Please pass a valid API key."}}), "key_rejected"),
    # Only a 403 that names the key is about the key: moderation and a region answer with one too.
    (_refused(403, {"error": {"message": "Invalid API key"}}), "key_rejected"),
    (_refused(403, {"error": {"message": "Your chosen model requires moderation and your input was flagged"}}),
     "chat_failed"),
    (_refused(403, {"error": {"code": "unsupported_country_region_territory"}}), "chat_failed"),
    (ProviderError({"error": {"code": 403, "message": "flagged by moderation"}}), "chat_failed"),
    (_refused(500, {"error": {"message": "upstream quota service is down"}}), "chat_failed"),
    (_refused(404, {"error": {"message": "model not found"}}), "chat_failed"),
    # An overloaded provider is no limit of the owner's.
    (_refused(529, {"error": {"message": "Overloaded"}}), "chat_failed"),
    (_refused(429, {"error": {"message": "The engine is currently overloaded, please try again later"}}),
     "chat_failed"),
    (ProviderError({"error": {"code": 503, "message": "The model is overloaded"}}), "chat_failed"),
    (ProviderError({"error": {"message": "Rate limit exceeded"}}), "model_limited"),
    # Sent inside a 200, with and without a status of its own.
    (ProviderError({"error": {"code": 429, "message": "slow down"}}), "model_limited"),
    (ProviderError({"error": {"message": "insufficient balance"}}), "model_limited"),
    # No answer from the provider at all, whatever its words look like.
    (httpx.ConnectError("proxy at 10.0.0.1 answered 429"), "chat_failed"),
    (TimeoutError("model down"), "chat_failed")])
def test_a_failed_reply_says_whether_the_quota_or_the_key_is_the_reason(
        monkeypatch, workspace, tmp_path, error, code):
    agent = _page_agent(tmp_path, True)

    async def chat_dm(history, is_admin=False, pkey="", proactive=False, proactive_cue=""):
        raise error

    agent._chat_dm = chat_dm
    _through(monkeypatch, workspace, agent)
    with TestClient(welcome.create_app(workspace.home, TOKEN, workspace=workspace),
                    base_url="http://127.0.0.1") as client:
        answer = client.post("/api/chat", headers=HEADERS, json={"text": "hi"})
    assert (answer.status_code, answer.json()) == (502, {"error": code})
    # Kept with the message, so a page opened again says the same.
    assert workspace.thread()[-1]["failed"] == code
    assert f"error.{code}" in page_words()


@pytest.mark.parametrize("backup_key, refused_at, cause", [
    # The backup's own key: the page's sentence would send its reader to the main one.
    ("sk-backup", "backup", ""),
    ("sk-backup", "main", "key"),
    # The same key and address for both: that key is the one to look at.
    ("", "backup", "key")])
def test_a_backups_own_refused_key_is_not_told_as_the_main_one(tmp_path, backup_key, refused_at, cause):
    from persona_agent.dm import _failure_cause

    agent = _page_agent(tmp_path, True)
    agent.model, agent.llm_fallback_model = "main", "backup"
    agent.llm_fallback_api_key, agent.api_max_retries = backup_key, 0

    async def post(url, key, payload, **kwargs):
        status = 401 if payload["model"] == refused_at else 500
        request = httpx.Request("POST", "https://models.example/v1/chat/completions")
        return httpx.Response(status, json={"error": {"message": "refused"}}, request=request)

    agent._post_chat = post
    with pytest.raises(httpx.HTTPStatusError) as failed:
        asyncio.run(agent._call_llm("sys", [{"role": "user", "content": "hi"}], model="main",
                                    max_tokens=10, enable_search=False))
    assert _failure_cause(failed.value, agent._classify_api_error(failed.value)) == cause


@pytest.mark.parametrize("platform", ["telegram", "api"])
def test_the_reason_a_reply_failed_goes_to_the_page_alone(tmp_path, platform):
    """What a connector gets is documented, and carries no more than the marked excuse."""
    agent = _page_agent(tmp_path, True)

    async def chat_dm(history, is_admin=False, pkey="", proactive=False, proactive_cue=""):
        raise _refused(429, {"error": {"message": "Rate limit exceeded"}})

    agent._chat_dm = chat_dm
    event = {"platform": platform, "conversation_type": "dm", "conversation_id": "7", "sender_id": "7",
             "sender_name": "Kay", "bot_id": "999000", "message_id": "m1", "sent_at": int(time.time()),
             "text": "hi", "segments": [{"type": "text", "text": "hi"}], "prefiltered": True}
    replies = asyncio.run(agent.handle_event(event))["replies"]
    assert [item["reason"] for item in replies] == ["excuse"]
    assert "cause" not in replies[0]


def test_a_chat_platform_keeps_its_marked_excuse(tmp_path):
    agent = _page_agent(tmp_path, True)
    event = {"platform": "telegram", "conversation_type": "dm", "sender_id": "7", "sender_name": "Kay",
             "bot_id": "999000", "message_id": "m1", "sent_at": int(time.time()), "text": "hi",
             "segments": [{"type": "text", "text": "hi"}]}
    replies = asyncio.run(agent.handle_event(event))["replies"]
    assert len(replies) == 1 and replies[0]["text"] and replies[0]["reason"] == "excuse"
