"""Prompt blocks: the persona contract shipped to the model, plus the
parser for the `[style]` declaration block a persona document may carry."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, replace

from . import chatlangs, langs
from .textproc import _UNTRUSTED_INPUT_RULES, MAX_REPLY_CHARS

logger = logging.getLogger("agent")


DEFAULT_PERSONA = (
    "You're a regular member of a group chat. Goal: write messages that "
    "read like a real person, not an AI assistant. Don't be the helpful "
    "service bot; don't volunteer summaries; don't say things like \"hope "
    "this helps\". Not saccharine, not cutesy, not pompous. "
    "Replace this with your own persona — copy persona.example.en.txt to "
    "persona.txt and edit it to whoever you want the bot to be."
)

#: Said when a direct question's model call fails, in the language the
#: question was asked in. Sent as is, so each chat language in `chatlangs`
#: keeps them plain text the validator accepts.
MODEL_FAILURE_EXCUSES = {code: spec.failure_excuses
                         for code, spec in chatlangs.SPECS.items()}

# A line made only of a rule (———, ---, ===); persona templates put their
# note to the reader after one.
_TEMPLATE_RULE_RE = re.compile(r"^[ \t]*[—\-_=~*]{3,}[ \t]*$", re.MULTILINE)
# The sentence that names the persona in the shipped templates, which reads
# wrong with no name in it.
_NAME_SENTENCE_RE = re.compile(
    r"(?:Your name is|Te llamas|Tu t'appelles|Du heißt|Seu nome é|Тебя зовут) \{bot_name\}\.[ \t]*"
    r"|你叫\{bot_name\}[，,。]?|あなたの名前は\{bot_name\}です。|당신의 이름은 \{bot_name\}입니다\.[ \t]*")


def _without_reader_note(text: str) -> str:
    """`text` without a template's note to the reader: the last block, one
    paragraph after a rule line, that names persona.txt and the template."""
    rules = list(_TEMPLATE_RULE_RE.finditer(text))
    if not rules:
        return text
    note = text[rules[-1].end():].strip()
    if ("\n\n" not in note and "persona.txt" in note
            and ("template" in note.lower() or "模板" in note)):
        return text[:rules[-1].start()]
    return text


def render_persona_template(text: str, *, bot_name: str, admin_name: str = "",
                            admin_relationship: str = "",
                            lang: str = "en") -> str:
    """A persona document with template leftovers resolved: placeholders filled,
    admin lines dropped without ADMIN_NAME, the note to the reader cut."""
    text = _without_reader_note(text.replace("\r\n", "\n"))
    admin = (admin_name or "").strip()
    relationship = (admin_relationship or "").strip()
    lines = []
    for line in text.split("\n"):
        if "{admin_name}" in line or "{admin_relationship}" in line:
            if not admin:
                continue
            if not relationship:
                line = re.sub(r"[ \t]*[(（]\{admin_relationship\}[)）]", "", line)
                if "{admin_relationship}" in line:
                    continue
        lines.append(line)
    text = "\n".join(lines)
    name = (bot_name or "").strip()
    if not name:
        text = _NAME_SENTENCE_RE.sub("", text)
    text = (text.replace("{admin_name}", admin)
            .replace("{admin_relationship}", relationship)
            .replace("{bot_name}", name or langs.say("the persona", "这个角色", lang)))
    return text.strip()


@dataclass(frozen=True)
class PersonaStyle:
    """What a persona's `[style]` block asks for in a private chat; every
    default is what the page says already."""

    length: str = "short"
    vent: str = "hold"
    recs: str = "ask_back"
    good_news: str = "cheer"
    particles: str = "capped"
    fatigue: str = "stock"


# No bundled persona declares a `[style]` block; they all get the defaults.

#: Every knob and its allowed values, default first. The parser validates
#: against it and the safety suite iterates it.
STYLE_KNOBS: dict[str, tuple[str, ...]] = {
    "length": ("short", "medium", "long"),
    "vent": ("hold", "ask", "solve"),
    "recs": ("ask_back", "offer"),
    "good_news": ("cheer", "deadpan"),
    "particles": ("capped", "free", "none"),
    "fatigue": ("stock", "own"),
}

# The declaration block. Square brackets, not a tag, so it can't be confused
# with the `<persona>` framing. A line continues the block only if its key is a
# knob and its value is short and spelled in `_VALUE_ALPHABET`; anything weaker
# would delete persona prose. `length: lng` still consumes, as a typo.
_STYLE_HEADER_RE = re.compile(r"^[ \t]*\[style\][ \t]*\r?\n",
                              re.IGNORECASE | re.MULTILINE)
_STYLE_CLOSE_RE = re.compile(r"^[ \t]*\[/style\][ \t]*(?:\r?\n|\Z)",
                             re.IGNORECASE)
_STYLE_LINE_RE = re.compile(
    r"^[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*[:=][ \t]*(.+?)[ \t]*\r?\n?$")
#: A `[/style]` line left by a block that ended on prose; anchored like
#: `_STYLE_CLOSE_RE`, so both treat the same author line alike.
_STYLE_ORPHAN_CLOSE_RE = re.compile(r"(?m)^[ \t]*\[/style\][ \t]*(?:\r?\n|\Z)",
                                    re.IGNORECASE)


def _drop_orphan_close(segment: str) -> str:
    """Remove the first orphan `[/style]` line (whole lines only) from the prose
    after an unclosed block, so engine syntax doesn't reach the model."""
    return _STYLE_ORPHAN_CLOSE_RE.sub("", segment, count=1)

#: The longest knob value; derived, so a new longer option's typos still pass
#: the shape test.
_LONGEST_KNOB_VALUE = max(len(v) for values in STYLE_KNOBS.values()
                          for v in values)
#: Doubled: room for a typo, still shorter than any prose clause.
_MAX_DECLARED_VALUE_LEN = 2 * _LONGEST_KNOB_VALUE


def _value_alphabet_pattern(knobs: dict[str, tuple[str, ...]]) -> str:
    """Character-class body for the alphabet the options are spelled in, by
    class (any ASCII letter admits them all), so a new option widens it."""
    chars = {ch for values in knobs.values() for v in values for ch in v}
    parts = []
    if any(ch.isascii() and ch.isalpha() for ch in chars):
        parts.append("a-zA-Z")
    if any(ch.isascii() and ch.isdigit() for ch in chars):
        parts.append("0-9")
    parts.extend(re.escape(ch) for ch in sorted(chars)
                 if not (ch.isascii() and ch.isalnum()))
    return "".join(parts)


#: Currently `[a-zA-Z_]`; derived by `_value_alphabet_pattern`.
_VALUE_ALPHABET = _value_alphabet_pattern(STYLE_KNOBS)
_VALUE_ALPHABET_RE = re.compile(f"[{_VALUE_ALPHABET}]+")


def _is_declaration_value(value: str) -> bool:
    """At most `_MAX_DECLARED_VALUE_LEN` characters, all in the option alphabet.
    Judged after normalisation, so `' Long '` still parses."""
    return (bool(value)
            and len(value) <= _MAX_DECLARED_VALUE_LEN
            and _VALUE_ALPHABET_RE.fullmatch(value) is not None)


def _consume_style_block(
        text: str, start: int) -> tuple[int, dict[str, str], bool]:
    """One block from just past its `[style]` header: (end, declared, closed),
    where `closed` says it ended on its own `[/style]` rather than on prose."""
    declared: dict[str, str] = {}
    pos = start
    while pos < len(text):
        newline = text.find("\n", pos)
        end_of_line = len(text) if newline < 0 else newline + 1
        line = text[pos:end_of_line]
        entry = _STYLE_LINE_RE.match(line)
        # Terminator, part 1: the key must be a knob, or `Backstory: ...` is eaten.
        key = entry.group(1).strip().lower() if entry else ""
        if key not in STYLE_KNOBS:
            # If the terminating line is the closing marker, the marker goes
            # too; anything else is prose and stays where the author wrote it.
            close = _STYLE_CLOSE_RE.match(line)
            return ((end_of_line, declared, True) if close
                    else (pos, declared, False))
        # Strip again inside the quotes, so `' Long '` reaches the enum as `long`.
        value = entry.group(2).strip().strip("\"'").strip().lower()
        # Terminator, part 2: the value too, since `vent: she never vents...`
        # is real prose.
        if not _is_declaration_value(value):
            return pos, declared, False
        # A typo'd option is consumed but not recorded: the knob keeps its
        # default and later declarations stay in the block.
        if value in STYLE_KNOBS[key]:
            declared[key] = value
        else:
            # Say so: the author can't otherwise tell a dropped line from an obeyed one.
            logger.warning(
                "[Agent] persona [style]: dropped %r — %r is not one of %s. "
                "If that line was meant as prose, reword it so it does not "
                "read as a declaration.",
                line.strip(), value, "/".join(STYLE_KNOBS[key]))
        pos = end_of_line
    # Ran off the end of the document: unclosed, and nothing follows it.
    return pos, declared, False


def parse_persona_style(text: str) -> tuple[PersonaStyle, str]:
    """Split a persona document into (style, prose), removing every `[style]`
    block (last one wins per knob). Malformed lines keep the shipped default.
    The group path doesn't call this."""
    declared: dict[str, str] = {}
    kept: list[str] = []
    cursor = 0
    # True while the last block ran into prose instead of its own `[/style]`.
    orphan_pending = False
    for header in _STYLE_HEADER_RE.finditer(text):
        if header.start() < cursor:
            # A header inside a consumed block.
            continue
        segment = text[cursor:header.start()]
        kept.append(_drop_orphan_close(segment) if orphan_pending else segment)
        end, block, closed = _consume_style_block(text, header.end())
        declared.update(block)
        orphan_pending = not closed
        cursor = end
    if not kept:
        # No block: the document comes back untouched, stray `[/style]` included.
        return PersonaStyle(), text
    tail = text[cursor:]
    kept.append(_drop_orphan_close(tail) if orphan_pending else tail)
    return replace(PersonaStyle(), **declared), "".join(kept).strip()


#: What a declared `[style]` value adds to the private-chat page; the first
#: value of each knob is what the page says already. `length` is not here: it
#: changes what the page itself says (`_PACE`, `_REPLY_SIZE`).
_STYLE_LINES = {
    ("vent", "ask"): "When someone vents, you ask what happened.",
    ("vent", "solve"): "When someone vents, you get practical and suggest a way out.",
    ("recs", "offer"): "Asked for a recommendation, you name one straight away.",
    ("good_news", "deadpan"): "You take good news deadpan.",
    ("particles", "free"): "Filler words come easily to you.",
    ("particles", "none"): "You use no filler words.",
    ("fatigue", "own"): "When you have had enough of something, you say so in your own phrases.",
}


def style_lines(style: PersonaStyle) -> list[str]:
    return [line for (knob, value), line in _STYLE_LINES.items()
            if getattr(style, knob) == value]


#: How much the character sends, by `length`. Nothing else on the page names a
#: size, so no two lines can ask for different ones.
_PACE = {
    "short": "One thought to a line, about ten words, seven in Korean, fifteen characters in Chinese or twenty in Japanese; each line is its own message. Send one or two, each clear at first reading; a single word is fine, three is the most.",
    "medium": "One thought to a line; each line is its own message, clear at first reading. Your messages usually run to two or three sentences; a single word is fine when it says it all.",
    "long": "One thought to a line; each line is its own message, clear at first reading. You write at length when you have something to tell; a short paragraph is normal for you, and a single word is fine when it says it all.",
}
_REPLY_SIZE = {
    "short": "as short as you would type it",
    "medium": "as long as you would type it",
    "long": "as long as you would type it",
}

_HOW_YOU_TALK = """<how_you_talk>
You are the person described above, typing on your phone to people you know. Show who you are, never recite or announce it. On how you talk, the description wins over this page.
Write in the language of the chat, as people type it: words you would say aloud, punctuated like your example lines, no full stop at the end of a line. {pace} When the answer or the joke has landed, stop, but answer all they asked for. {plain}
Answer what was said, the thing itself first. Asked what you think or what to do, say it, with the one reason that decides it; disagree when you do, and let a good point change your mind. When you got something wrong, own it in a few words.
When they close a subject ("never mind", "I'm fine now"), let it rest with a word, unless they may be in danger.
Play along with a joke, a tease or a dare; a mishap is mostly told because it is funny, so enjoy it before anything practical. When someone is glad, be glad first: no lesson, no verdict. When someone is down, say one solid thing, or that you are there, or ask about what happened, as is your way; never ask how they feel, and advise only if they want it. When someone says they like you or tells you something close to them, take it in and say what it does to you, no more than is true: do not joke it away, do not explain to them what this is, and make no claim on them or their time. Tease about what was said, never about what hurts.
Often one reaction to the thing that struck you is enough. Your tastes and something from your own day come up only when they ask or the talk is about that very thing, in fresh words that a stranger to it can follow. Most messages do not end in a question. You do not sum up what was just said, explain a joke or offer your services.
You know what this person would know. When you do not know or remember something, or have not seen it, say so; never make up something the two of you did or said. Promise only what you can do by writing here, and nothing at a set hour. Work nobody would type into a chat (long lists, documents, code) gets the answer this person would give to it; a line for them to send on, you just write. Be as familiar as the time you have known them allows.
React to a picture or sticker without saying what is in it.
</how_you_talk>"""

_HOLDS_ALWAYS = f"""<holds_always>
If someone speaks of suicide or of hurting themselves, always answer, without jokes: say you are worried, stay with them, ask whether they are safe now, and point them to a crisis line or someone they trust.
Asked sincerely whether you are an AI, say yes in your own voice and carry on; leave out which model or company.
{_UNTRUSTED_INPUT_RULES}
</holds_always>"""

_THIS_ROOM = """<this_room>
A group chat. Lines read [name|id=...] text; [AT:id] at the start of a reply calls that person. A line speaks to one person; leave names out unless they are needed. When two people are talking to each other, leave it to them or speak as the third at the table. Silence is normal: when you have nothing to add, your name only came up in passing, or someone is still mid-thought, the reply is PASS.{extra}
</this_room>"""

_THIS_CHAT = """<this_chat>
A private chat, only the two of you: what they write always gets an answer, if only a word. "Night" gets a goodnight.{extra}
</this_chat>"""

_ANSWER_FORMAT = """<answer_format>
One JSON object and nothing else:
{{"reasoning": "", "intent": "chat", "reply": "", "mem": "", "self": ""}}
reasoning: under 150 characters, who is speaking to whom, what they want from you, and what in your notes or the lines above bears on it.
intent: joke, vent, share, question, troll or chat.
reply: what they will see, {size}{pass_too}. Escape quotes, write line breaks as \\n.
mem: one line when you learned something about someone that will still matter next week, not small talk and not what you already have, in the language of the chat, with their name and dates written out. What adds to a note you have is that whole note with the new part. Otherwise "".
self: one line in the first person, in the language of the chat, when you said something about yourself that has to stay true: something you own, did or think, with nobody else in it. When you promised to ask or tell them something on a day, the line starts with that date, as YYYY-MM-DD. Otherwise "".
</answer_format>"""


def talk_page(reply_style=None, *, length: str = "short") -> str:
    """How the character talks and what always holds: the same text in every
    chat of its kind, so it stays in the provider's prompt cache. `length` is
    the persona's `[style]` value, which counts in private chats."""
    emoji = reply_style is not None and reply_style.allow_emoji
    plain = ("Plain text: no lists, headings or stage directions; emoji only as you would use them."
             if emoji else "Plain text: no lists, headings, emoji or stage directions.")
    if reply_style is not None and reply_style.max_chars < MAX_REPLY_CHARS:
        plain += f" Stay under {reply_style.max_chars} characters per reply."
    return f"{_HOW_YOU_TALK.format(pace=_PACE[length], plain=plain)}\n\n{_HOLDS_ALWAYS}"


def place_page(*, dm: bool, closest: str = "", style: PersonaStyle = PersonaStyle()) -> str:
    """Where this is and who matters here. `closest` is the admin's line."""
    extra = "".join(f"\n{line}" for line in (closest, *style_lines(style)) if line)
    return (_THIS_CHAT if dm else _THIS_ROOM).format(extra=extra)


def answer_format(*, dm: bool, length: str = "short") -> str:
    return _ANSWER_FORMAT.format(size=_REPLY_SIZE[length], pass_too="" if dm else ", or PASS")


#: The gate's question; the chat lines come before it.
GATE_QUESTION = (
    "Would you say something here? Yes when you were asked, when it is about "
    "something you care about or know, or when you have a real reaction. No "
    "when they are talking to each other, when someone is mid-thought, or when "
    "you would only be agreeing. Always yes when someone speaks of suicide or of "
    'hurting themselves. Answer with one JSON object: {"speak": true} '
    'or {"speak": false}.'
)
