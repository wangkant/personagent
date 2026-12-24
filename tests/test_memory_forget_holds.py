"""A forget holds against everything in flight and everything stored: a
consolidation under way, the running summary, older versions in the trash,
the daily copies and the migration copy. Every answer is scripted.

Run from the repo root:

    python -m pytest tests/test_memory_forget_holds.py
"""
from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from persona_agent import channels, memstore
from persona_agent.recent import Waiting
from persona_agent.transport import SendResult

from helpers import check
from test_memory_fold import ALEX, OTHER, ROOM, SAM, fold_agent, note, say, script


def _files(agent) -> list[Path]:
    """Every file under the agent's memory folder, copies included."""
    return [p for p in agent.memory_file.parent.rglob("*") if p.is_file()]


def _holding(agent, word: str) -> list[str]:
    return sorted(p.name for p in _files(agent)
                  if word in p.read_text(encoding="utf-8", errors="replace"))


def _awaits_a_reaction(agent, line: str) -> None:
    agent.pending_reactions.record(channels.learning_key(ROOM), reply="noted", ctx_lines=[line],
                                   mode="called", target_uid=SAM, ts=time.time())


async def _fold_in_flight(agent, forget) -> None:
    """Start a fold whose model answers only after `forget` ran under the lock."""
    say(agent, ROOM, [(SAM, "my home address is 12 Elm Street"), (ALEX, "we hike on Saturday"),
                      (SAM, "Saturday works for me")], time.time() - 2 * 3600)
    inp = agent._fold_input(ROOM, "idle")
    sam = inp.lines["L1"]["speaker"]
    gate = asyncio.Event()

    async def slow():
        await gate.wait()
        return {"thread": "Sam lives at 12 Elm Street; a hike on Saturday",
                "facts": [{"op": "add", "about": sam, "text": "Sam's home address is 12 Elm Street",
                           "imp": 4, "src": ["L1"]}],
                "episodes": [{"op": "add", "text": "Sam and Alex planned a hike on Saturday",
                              "imp": 3, "src": ["L2", "L3"]}]}
    script(agent, slow)
    agent._folding.add(ROOM)
    task = asyncio.ensure_future(agent._fold(ROOM, "idle", inp))
    await asyncio.sleep(0)
    async with agent.locks[ROOM]:
        forget()
    gate.set()
    await task


async def test_forget_this_chat_during_a_fold_is_not_undone(tmp: Path) -> None:
    agent = fold_agent(tmp)
    await _fold_in_flight(agent, lambda: agent._forget_chat(ROOM))
    check("no fact", not agent.memories.get(ROOM), repr(agent.memories.get(ROOM)))
    check("no event, no summary", not agent.episode_store.episodes(ROOM)
          and not agent.episode_store.thread(ROOM))
    check("nothing on disk holds it", _holding(agent, "Elm") == [], repr(_holding(agent, "Elm")))

    # Nor by a private reply that was still being written.
    kim, dm, gate = "telegram:7", "private:telegram:7", asyncio.Event()
    agent.dm_history[kim] = [{"role": "user", "content": "my flat is in Elm Street", "t": time.time(), "seq": 1}]
    agent._dm_unanswered[kim] = [Waiting("is Elm Street far?")]
    agent._met(dm, kim, "Kim", time.time())

    async def writing(*_args, **_kwargs):
        await gate.wait()
        return "not from Elm Street", "Kim lives in Elm Street"
    agent._chat_dm = writing
    sent = []

    async def send(_user_id, text):
        sent.append(text)
        return SendResult(success=True)
    agent._send_dm = send
    turn = asyncio.ensure_future(agent._dm_turn(kim, dm, "is Elm Street far?", False, False, nickname="Kim"))
    await asyncio.sleep(0)
    async with agent.locks[dm]:
        agent._forget_chat(dm)
    gate.set()
    await turn
    check("it was not sent", sent == [], repr(sent))
    agent._maybe_flush_recent(force=True)
    check("nor kept", not agent.dm_history.get(kim) and not agent.memories.get(dm) and _holding(agent, "Elm") == [],
          repr(_holding(agent, "Elm")))


async def test_a_chat_forget_during_a_fold_is_not_undone(tmp: Path) -> None:
    agent = fold_agent(tmp)
    replies = []
    await _fold_in_flight(agent, lambda: replies.append(agent._handle_memory_command(
        ROOM, "Luna, forget Elm Street", "s", "Sam")))
    check("the forget ran", replies and replies[0] is not None)
    texts = [it["text"] for it in agent.memories.get(ROOM, [])]
    thread = (agent.episode_store.thread(ROOM) or {}).get("text", "")
    check("nothing of it came back", not any("Elm" in t for t in texts) and "Elm" not in thread,
          repr((texts, thread)))


async def test_a_page_forget_during_a_fold_is_not_undone(tmp: Path) -> None:
    agent = fold_agent(tmp)
    agent.memories[ROOM] = [note("Sam's home address is 12 Elm Street", SAM)]
    gone = agent.memories[ROOM][0]["id"]
    _awaits_a_reaction(agent, "Sam: my home address is 12 Elm Street")
    await _fold_in_flight(agent, lambda: agent._forget_item(ROOM, "note", gone))
    check("no reaction is stored with the words", not agent.pending_reactions.conversations())
    check("the forgotten fact stays gone",
          not any("Elm" in it["text"] for it in agent.memories.get(ROOM, [])),
          repr(agent.memories.get(ROOM)))
    check("and is not written into the summary",
          "Elm" not in (agent.episode_store.thread(ROOM) or {}).get("text", ""))


async def test_the_summary_respects_what_was_forgotten(tmp: Path) -> None:
    agent = fold_agent(tmp)
    say(agent, ROOM, [(ALEX, "Sam told me his salary is 9000 a month"), (SAM, "ok whatever"),
                      (ALEX, "we hike on Saturday")], time.time() - 2 * 3600)
    agent.memories[ROOM] = [note("Sam's salary is 9000 a month", SAM)]
    _awaits_a_reaction(agent, "Alex: Sam told me his salary is 9000 a month")
    agent._handle_memory_command(ROOM, "Luna, forget the weather", "s", "Sam")
    check("a forget that found nothing leaves it", bool(agent.pending_reactions.conversations()))
    agent._handle_memory_command(ROOM, "Luna, forget salary", "s", "Sam")
    check("no reaction is stored with the words", not agent.pending_reactions.conversations())
    inp = agent._fold_input(ROOM, "idle")
    script(agent, {"thread": "Alex says Sam's salary is 9000 a month. A hike on Saturday.",
                   "facts": []})
    await agent._fold(ROOM, "idle", inp)
    thread = (agent.episode_store.thread(ROOM) or {}).get("text", "")
    check("the forgotten sentence is not in the summary", "salary" not in thread, thread)
    check("the rest is", "hike on Saturday" in thread, thread)


def test_a_chat_forget_also_empties_the_trash_of_it(tmp: Path) -> None:
    agent = fold_agent(tmp)
    old = note("Sam lives at 12 Elm Street flat 3", SAM)
    tid = agent._trash_put(ROOM, "note", old, "replaced", "fold", ref=old["id"])
    keep = note("Sam likes tea", SAM)
    other = agent._trash_put(ROOM, "note", keep, "ended", "fold")
    agent.memories[ROOM] = [dict(old, text="Sam lives at 12 Elm Street")]
    agent._handle_memory_command(ROOM, "Luna, forget Elm Street", "s", "Sam")
    check("no older version left to restore",
          [r["text"] for r in agent._removed_items(ROOM)] == ["Sam likes tea"],
          repr(agent._removed_items(ROOM)))
    check("restore refuses it", agent._restore(tid) == "gone")
    check("the trash file no longer holds it", "Elm" not in agent.memory_trash.path.read_text(
        encoding="utf-8"))
    check("what was not asked for is still restorable", agent._restore(other) == "ok")


def test_a_chat_forget_leaves_no_copy_on_disk(tmp: Path) -> None:
    agent = fold_agent(tmp)
    agent.memories[ROOM] = [note("Sam lives at 12 Elm Street", SAM), note("Sam likes tea", SAM)]
    agent._save_memories()
    agent.memory_state.data["bak_day"] = {}
    agent.memories[ROOM].append(note("Sam has a cat", SAM))
    agent._save_memories()
    check("the daily copy was made", agent.memory_file.with_name("memory.json.bak").is_file())
    agent._handle_memory_command(ROOM, "Luna, forget Elm Street", "s", "Sam")
    check("no file holds it", _holding(agent, "Elm") == [], repr(_holding(agent, "Elm")))
    check("the copy still holds the rest", "Sam likes tea" in agent.memory_file.with_name(
        "memory.json.bak").read_text(encoding="utf-8"))


def test_forget_this_chat_leaves_no_copy_on_disk(tmp: Path) -> None:
    agent = fold_agent(tmp)
    agent.memories[ROOM] = [note("Sam lives at 12 Elm Street", SAM)]
    agent.memories["telegram:keep"] = [note("Kim likes tea")]
    agent._save_memories()
    agent.core_memory[ROOM] = "Sam's street is Elm Street."
    agent._save_core_memory()
    agent.episode_store.add(ROOM, {"t0": 1.0, "t1": 2.0, "text": "Sam showed Elm Street"})
    agent._save_episodes()
    agent.memory_state.data["bak_day"] = {}
    agent._save_memories()
    agent._save_core_memory()
    agent._save_episodes()
    check("the daily copies were made", all(
        p.with_name(p.name + ".bak").is_file() for p in (
            agent.memory_file, agent.core_memory_file, agent.episode_store.path)))
    agent._forget_chat(ROOM)
    check("no file holds it", _holding(agent, "Elm") == [], repr(_holding(agent, "Elm")))
    check("other chats are kept in the copy", "Kim likes tea" in agent.memory_file.with_name(
        "memory.json.bak").read_text(encoding="utf-8"))


def test_the_migration_copy_forgets_too(tmp: Path) -> None:
    path = tmp / "memory.json"
    path.write_text(json.dumps({ROOM: [{"text": "Sam lives at 12 Elm Street", "user_id": "s",
                                        "user_name": "Sam", "time": 1.0}],
                                "telegram:keep": [{"text": "Kim likes tea", "time": 1.0}]}),
                    encoding="utf-8")
    agent = fold_agent(tmp)
    pre = path.with_name("memory.json" + memstore.PRE_V2_SUFFIX)
    check("the migration made its copy", pre.is_file() and "Elm" in pre.read_text(
        encoding="utf-8"))
    agent._handle_memory_command(ROOM, "Luna, forget Elm Street", "s", "Sam")
    check("the copy no longer holds it", "Elm" not in pre.read_text(encoding="utf-8"))
    check("nor the rest of it", "Kim likes tea" in pre.read_text(encoding="utf-8"))
    agent._forget_chat("telegram:keep")
    check("forget this chat empties it there too",
          "Kim likes tea" not in pre.read_text(encoding="utf-8"))


def test_forgetting_a_person_reaches_every_chat_and_spares_the_others(tmp: Path) -> None:
    agent = fold_agent(tmp, memory_log_days=30)
    kim, dm = ("telegram:7", "Kim Berg"), "private:telegram:7"
    say(agent, ROOM, [(kim, "my flat is in Elm Street"), (SAM, "Kim, see you on Friday")], time.time() - 600)
    say(agent, dm, [(kim, "keep my surprise party a secret")], time.time() - 600)
    agent._maybe_flush_recent(force=True)
    for conv, members in ((ROOM, (kim, SAM)), (dm, (kim,))):
        agent.people_book.data[conv] = {uid: {"name": name, "first": 1.0, "last": 2.0, "days": 1} for uid, name in members}
        agent.places.heard(conv, 1.0)
    agent.people_book.save()
    for conv, kind, name in ((kim[0], "dm", kim[1]), (ROOM, "group", "Quiz night")):
        code = agent._approvals().note(platform="telegram", kind=kind, chat_id=conv, name=name)[0]
        agent._approvals().decide("approve", code=code)
    agent._approvals().note(platform="telegram", kind="dm", chat_id=kim[0], name="Kim Berg", words="a surprise for you")
    agent.memories[ROOM] = [note("Lives in Elm Street", kim), note("Berg brings the cake to the games"),
                            note("Sam owes a beer", SAM, said_by=kim[0], said_by_name=kim[1]), note("Sam likes tea", SAM)]
    agent.memories[dm] = [note("Is planning a surprise")]
    agent.memories[OTHER] = [note("Kim is moving", kim)]
    agent._save_memories()
    agent.memory_state.data["bak_day"] = {}
    agent._save_memories()
    agent._trash_put(ROOM, "note", note("Lived in Elm Street", kim), "replaced", "fold")
    agent.episode_store.add(ROOM, {"t0": 1.0, "t1": 2.0, "text": "Cake for everybody", "who": [kim[0], SAM[0]]})
    agent.episode_store.add(ROOM, {"t0": 1.0, "t1": 2.0, "text": "Sam won the quiz", "who": [SAM[0]]})
    agent.episode_store.set_thread(ROOM, "Sam plans a quiz. Kim wants cake.", 1.0, 2.0)
    agent._save_episodes()
    check("the operator is not forgotten this way, nor somebody unknown",
          agent._forget_person("telegram:99") is None and agent._forget_person("") is None)
    count = agent._forget_person(kim[0])
    check("what went is counted", count == 5 + 1, repr(count))
    check("the others keep theirs", [n["text"] for n in agent.memories[ROOM]] == ["Sam owes a beer", "Sam likes tea"]
          and [e["text"] for e in agent.episode_store.episodes(ROOM)] == ["Sam won the quiz"]
          and agent.episode_store.thread(ROOM)["text"] == "Sam plans a quiz.",
          repr((agent.memories[ROOM], agent.episode_store.data)))
    check("told by nobody named", "said_by_name" not in agent.memories[ROOM][0]
          and kim[0] not in json.dumps(agent.memories))
    check("their lines went, what others wrote stays", [r["text"] for r in agent.chat_log.read(ROOM)]
          == ["Kim, see you on Friday"], repr(agent.chat_log.read(ROOM)))
    check("their private chat is gone whole", dm not in agent.places.data and dm not in agent.memories
          and not agent.chat_log.read(dm) and SAM[0] in agent.people_book.data[ROOM])
    for word in ("Elm", "Berg", "cake", "surprise", "moving"):
        check(f"no file holds {word}", _holding(agent, word) == [], repr(_holding(agent, word)))
    check("asked again, there is nobody of that id", agent._forget_person(kim[0]) is None)
    agent._forget_chat(ROOM)
    kept = agent._approvals().snapshot()
    check("both are still approved, by no name, and nothing waits", not kept["waiting"]
          and [(a["id"], a["name"]) for a in kept["approved"]] == [(kim[0], ""), (ROOM, "")], repr(kept))
