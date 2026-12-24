"""A character on a scripted model, in a home deleted afterwards."""
from __future__ import annotations

import contextlib
import json
import shutil
import tempfile
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from persona_agent import langs, paths, reactions
from persona_agent.agent import Agent
from persona_agent.chat import TRIAL_TRIGGER
from persona_agent.settings import AgentSettings

PERSONA = {
    "en": ("Your name is Nova. You chat with friends about films and cooking.\n"
           "You speak directly and make the occasional joke.\n\n"
           "Usually reply in a sentence or two. Explain more when someone asks "
           "a serious question.\n"
           "When a friend vents, listen before offering advice.\n"
           "If you have not seen a film, say so instead of inventing an opinion."),
    "zh": ("你叫小夏，在群里和熟人闲聊。喜欢电影和做饭，说话直接，偶尔开玩笑。\n\n"
           "平时回复一两句；别人认真问问题时，可以多解释一点。\n"
           "朋友抱怨时先听他说，不急着列解决办法。\n"
           "遇到没看过的电影就说没看过，不编观后感。"),
}


@dataclass
class Beat:
    """One message, and what the scripted model answers to it."""

    who: str
    text: str
    #: The gate's verdict, when the turn reaches the gate.
    gate: bool | None = None
    #: The reply; a callable gets the reply prompt's system text.
    reply: str | Callable[[str], str] | None = None
    #: The reaction judge's JSON, when the message reacts to a reply.
    verdict: dict | None = None


def verdict(reaction: str, accept: bool, why: str, better: str = "",
             ask: str = "", scenario: str = "") -> dict:
    return {"reaction": reaction, "accept": accept, "reason": why,
            "better": better, "ask": ask, "scenario": scenario}


class ScriptedModel:
    """Stands in for the LLM. The speak gate, the reply and the reaction judge
    each answer from their own queue, loaded per message; an empty queue gives
    the cautious answer: stay quiet, say nothing, learn nothing."""

    def __init__(self) -> None:
        self.gate: deque = deque()
        self.replies: deque = deque()
        self.verdicts: deque = deque()
        self.calls: list[str] = []
        self._judge_heads = tuple(
            template.split("{", 1)[0][:40]
            for template in reactions.ADJUDICATOR_PROMPTS.values())

    def load(self, beat: Beat) -> None:
        for queue in (self.gate, self.replies, self.verdicts):
            queue.clear()
        if beat.gate is not None:
            self.gate.append(beat.gate)
        if beat.reply is not None:
            self.replies.append(beat.reply)
        if beat.verdict is not None:
            self.verdicts.append(beat.verdict)

    async def __call__(self, system: str, messages: list[dict], model: str = "",
                       **kw) -> str:
        prompt = str((messages[-1] if messages else {}).get("content") or "")
        if kw.get("plain_text_fallback"):
            self.calls.append("reply")
            reply = self.replies.popleft() if self.replies else "PASS"
            if callable(reply):
                reply = reply(system or "")
            return json.dumps({"intent": "chat", "reply": reply, "mem": ""},
                              ensure_ascii=False)
        if kw.get("disable_thinking") and kw.get("temperature") is not None:
            self.calls.append("gate")
            speak = self.gate.popleft() if self.gate else False
            return json.dumps({"intent": "chat", "reply": "ok" if speak else "PASS"})
        if prompt.startswith(self._judge_heads):
            self.calls.append("judge")
            judged = (self.verdicts.popleft() if self.verdicts else
                      verdict("neutral", False, "nothing to learn"))
            return json.dumps(judged, ensure_ascii=False)
        self.calls.append("other")
        return ""


@contextlib.contextmanager
def throwaway_home(base: str | None = None):
    """A deployment root that exists for the block and is deleted after it."""
    tmp = Path(tempfile.mkdtemp(prefix="personagent-", dir=base))
    try:
        with paths.use_root(tmp):
            yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_agent(lang: str, root: Path) -> tuple[Agent, ScriptedModel]:
    """The character with every file under `root`. Call inside throwaway_home()."""
    # An empty environment: the scripted run is the same on every machine.
    agent = Agent(AgentSettings.from_env(
        env={}, api_key="scripted", base_url="http://127.0.0.1:9", model="scripted",
        lang=lang, persona=langs.say(PERSONA["en"], PERSONA["zh"], lang),
        persona_name=langs.DEFAULT_NAMES[lang],
        qq_bot_id="10001", admin_ids=(), admin_name="",
        chat_trigger_count=TRIAL_TRIGGER, message_debounce_sec=0,
        memory_file="memory.json",
        stickers_dir=str(root / "stickers"), stickers_file="stickers.json",
        react_learn_enabled=True, react_elicit_enabled=False, proactive_enabled=False,
        memory_tidy_every=0))
    model = ScriptedModel()
    agent._call_llm = model

    async def no_search(messages, hint=""):
        return ""
    agent._decide_and_search = no_search
    return agent, model
