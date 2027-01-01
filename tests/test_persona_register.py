"""The 1:1 register: a DM persona is company, not a service. Checked over the
WHOLE knob space rather than over the default style, so a later edit cannot
move a line inside one variant."""
from __future__ import annotations

import itertools
import json
from pathlib import Path

from persona_agent.agent import Agent
from persona_agent.prompts import (
    STYLE_KNOBS,
    PersonaStyle,
    answer_format,
    place_page,
    talk_page,
)

from helpers import check, isolated_agent


def make_agent(tmp: Path) -> Agent:
    """The persona is a stub: the bundled example is the operator's text, and
    what these suites own is the text the engine writes around it."""
    return isolated_agent(tmp, seeds=True, qq_bot_id="1", persona_name="B")


def _every_style() -> list[PersonaStyle]:
    """Every combination of the knobs, built from `STYLE_KNOBS` so a knob or
    a value added later is covered on the commit that adds it."""
    knobs = sorted(STYLE_KNOBS)
    return [PersonaStyle(**dict(zip(knobs, values)))
            for values in itertools.product(*(STYLE_KNOBS[k] for k in knobs))]


def _assembled_dm_prompt(style: PersonaStyle) -> str:
    return "\n\n".join((talk_page(length=style.length), place_page(dm=True, style=style),
                         answer_format(dm=True, length=style.length)))


async def _served_dm_prompts(tmp: Path) -> dict[str, str]:
    """The whole system prompt `_chat_dm` sends, for the admin and for
    anyone else."""
    agent = make_agent(tmp)
    captured: list = []

    async def fake_call(system, messages, **kwargs):
        captured.append(system)
        return json.dumps({"reply": "mhm"})

    async def no_search(_messages, hint=""):
        return ""

    agent._call_llm = fake_call
    agent._decide_and_search = no_search
    served = {}
    try:
        for who, is_admin in (("friend", False), ("admin", True)):
            await agent._chat_dm([{"role": "user", "content": "hey"}],
                                      is_admin=is_admin, pkey="private:7")
            served[who] = captured[-1]
    finally:
        await agent.aclose()
    return served


def test_the_companionship_register_survives_every_knob_combination() -> None:
    styles = _every_style()
    check("the knob space really is the full cross product",
          len(styles) == 216 and len(set(map(repr, styles))) == len(styles),
          f"{len(styles)} styles")
    anchors = (
        ("sum up what was just said", "no read-back"),
        ("offer your services", "no offers of help"),
        ("Most messages do not end in a question", "not every turn a question"),
        ("something from your own day", "a day of your own is fair game"),
        ("a single word is fine", "'mhm' is a whole reply"),
        ("gets the answer this person would give to it", "a person, not a tool"),
        ("You know what this person would know", "knowledge is bounded by the character"),
        ("never make up something the two of you did or said", "no invented past"),
        ("never about what hurts", "a tease is never a verdict on them"),
        ("own it in a few words", "a mistake is owned"),
        ("crisis line", "the crisis rule"),
        ("always gets an answer", "a private message is answered"),
    )
    for anchor, label in anchors:
        hits = [repr(s) for s in styles if anchor not in _assembled_dm_prompt(s)]
        check(f"every one of the {len(styles)} styles carries: {label}",
              not hits, f"{len(hits)} styles missing it, e.g. {hits[:1]}")
    default = _assembled_dm_prompt(PersonaStyle())
    for knob, values in STYLE_KNOBS.items():
        told = {_assembled_dm_prompt(PersonaStyle(**{knob: v})) for v in values}
        check(f"[style] {knob}: every value reads differently",
              len(told) == len(values) and default in told, knob)


async def test_the_dm_page_tells_the_character_to_receive_affection(
        tmp: Path) -> None:
    """"I like you" came back as "we only talk online, don't take it too
    seriously": the page has to say what to do with it. Unasked, the answer
    that it is an AI is a way out; sincerely asked, it is owed."""
    for who, served in (await _served_dm_prompts(tmp)).items():
        line = next(ln for ln in served.splitlines() if "says they like you" in ln)
        for needed in ("take it in", "no more than is true", "do not joke it away",
                       "do not explain to them what this is", "no claim on them or their time"):
            check(f"{who}: {needed!r}", needed in line, line)
        check(f"{who}: the honest answer is still owed to a sincere question",
              served.count("Asked sincerely whether you are an AI, say yes") == 1, served)


def test_a_cards_emoji_opt_in_and_length_reach_the_prompt(tmp: Path) -> None:
    """The tuning panel edits `reply_style`; the page has to follow the card."""
    import dataclasses

    agent = make_agent(tmp)

    def prompts() -> tuple[str, str]:
        return (agent._build_group_prompt("g1", "called", "hi").system,
                agent._build_dm_prompt([{"role": "user", "content": "hi"}]).system)
    for text in prompts():
        check("the default card bans emoji and states no limit",
              "headings, emoji or stage directions" in text and "Stay under" not in text, text)
    agent.reply_style = dataclasses.replace(agent.reply_style, allow_emoji=True)
    for text in prompts():
        check("emoji are used only as the character does",
              "emoji only as you would use them" in text
              and "headings, emoji" not in text, text)
    agent.reply_style = dataclasses.replace(agent.reply_style, max_chars=120)
    for text in prompts():
        check("a shorter limit is stated", "Stay under 120 characters" in text, text)


def test_a_longer_length_is_the_only_size_the_private_page_names(tmp: Path) -> None:
    """`length: long` was added beside "about ten words" and "as short as you
    would type it", and replies stayed short."""
    import dataclasses

    agent = make_agent(tmp)
    short = ("about ten words", "three is the most", "as short as you would type it")

    def dm() -> str:
        return agent._build_dm_prompt([{"role": "user", "content": "hi"}]).system
    default, group = dm(), agent._build_group_prompt("g1", "called", "hi").system
    for line in short:
        check(f"the default still says {line!r}", line in default, default)
    for length, own in (("medium", "two or three sentences"), ("long", "You write at length")):
        agent.persona_style = dataclasses.replace(agent.persona_style, length=length)
        text = dm()
        check(f"{length}: states its own size", text.count(own) == 1, text)
        check(f"{length}: and no other", not any(line in text for line in short), text)
        check(f"{length}: a group reads the page as before",
              agent._build_group_prompt("g1", "called", "hi").system == group)
