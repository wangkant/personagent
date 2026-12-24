"""What the persona remembers: memory commands, auto memory and core memory."""
from __future__ import annotations

import functools
import logging
import random
import re
import time
import unicodedata
from datetime import datetime
from typing import Callable, Iterable, Optional

from .storage import num as _num
from . import access
from . import bonds
from . import channels
from . import chatlangs
from . import chatlog
from . import decision_log
from . import embeddings
from . import episodes as episodes_mod
from . import idnumbers
from . import memstate
from . import memstore
from . import memtrash
from . import people
from . import ranking
from .addressing import _CJK, _HAS_CJK, mentions_name, names_regex
from .textproc import (_FULL_STOP_RE, _clean_prompt_source, _focus_tokens, _names_aside, _names_back,
                       _strip_web_desc)

logger = logging.getLogger("agent")

# Plain text: the reply crosses the character policy like any other. One
# table per chat language, kept with the rest of it in `chatlangs`.
_COMMAND_REPLIES = {code: spec.replies for code, spec in chatlangs.SPECS.items()}

# Trimmed off a forget query, in every language.
_QUERY_TRIM = " \t.!?,;:。！？，、~～…¡¿«»„“”"


def _is_question(content: str, spec: chatlangs.Spec) -> bool:
    return bool(re.search(spec.question_end, content.strip(), re.IGNORECASE))


def _bare(text) -> str:
    """Letters and digits only: a note read back loses its punctuation."""
    return re.sub(r"[\W_]+", "", str(text or "").casefold())


# Everybody called in front of a command: "@Kay @Luna remember …".
_CALLED_FIRST = re.compile("(?:\\s*(?:@[^\\s\x02]+|\x02@[^\x03]*\x03))*")

_WORD = re.compile(rf"[{_CJK}]+|[^\W{_CJK}]+")
# What joins two words where no space does: 阿杰的猫, 那只猫, ユミの誕生日.
_JOINER = re.compile(r"的|[这那這][个個只隻条條件位张張些本台部次家辆輛]?|(?<![ぁ-ゖ])[こそあ]の|(?<=[^ぁ-ゖ])の|の(?=[^ぁ-ゖ])")
_KANA = re.compile("[ぁ-ゖ]")
# Left out in typing. An umlaut or ñ is not: without it a word may be another one.
_ACCENTS = str.maketrans("áàâãéèêíìîóòôõúùûç", "aaaaeeeiiioooouuuc")
# What may stand around a word of its own where no space does: 猫 in 一只猫叫, not 马 in
# 马拉松; ユミ not in アユミ; さく not in さくら. A longer run is taken for a word.
_ALONE = (
    ("[ァ-ヺー]{1,3}", "(?<![ァ-ヺー])", "(?![ァ-ヺー])"),
    ("[ぁ-ゖ]+", "(?:(?<![ぁ-ゖ])|(?<=[はがをにでともの]))", "(?=[はがをにでともへのやだっじ]|[^ぁ-ゖ]|$)"),
    ("[㐀-鿿]", "(?:(?<![㐀-鿿])|(?<=[的我你他她家有没沒不养養买買卖賣怕爱愛欢歡厌厭恨吃喝学學开開遛看丢丟换換对對和跟与與是只隻條条匹辆輛台臺部本张張个個头頭杯瓶朵盆棵间間新旧舊老小大黑白]))",
     "(?=[叫死走丢丟坏壞病吃喝跑去来來了着著过過的是在很又最也都昨今明刚剛和跟与與对對把被不没沒有会會要想]|[^㐀-鿿]|$)"),
    # One syllable takes only what is a particle there: 회의 is no 회, 나이 no 나.
    ("[가-힣]", "(?<![가-힣])", "(?:[은는가을를]|랑|한테|하고)?(?![가-힣])"),
)


def _plain(word: str) -> str:
    """Without any mark at all: a look-alike only makes the character ask."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", word) if not unicodedata.combining(ch))


@functools.lru_cache(maxsize=8192)
def _same_word(a: str, b: str, stem: int, endings: tuple) -> float:
    """1 for two forms of one word ("cats" and "cat", "кота" and "кот"), 0.5 for
    words that look alike ("training" and "train"), else 0 ("tea" and "team")."""
    if a.isascii() or b.isascii():
        a, b = a.translate(_ACCENTS), b.translate(_ACCENTS)
    if a == b:
        return 1.0
    shorter = min(len(a), len(b))
    at = stem if shorter > 2 else 3
    while at <= shorter and a[:at] == b[:at]:
        if any(e.fullmatch(a, at) and e.fullmatch(b, at) for e in endings):
            return 1.0
        at += 1
    start = max(4, shorter - 1)
    return 0.5 if _plain(a)[:start] == _plain(b)[:start] else 0.0


def _unspaced(run: str, text: str) -> list[str]:
    """A run written without spaces, cut into the stretches `text` holds too and
    what lies between them."""
    pieces = []
    for part in _JOINER.split(run):
        left = ""
        while part:
            n = 1
            while n < len(part) and part[:n + 1] in text:
                n += 1
            if n == 1:
                left += part[0]
            else:
                pieces += [left, part[:n]]
                left = ""
            part = part[n:]
        pieces.append(left)
    return [p for p in pieces if p]


def _in_unspaced(piece: str, query: str, text: str, spec: chatlangs.Spec) -> float:
    # A particle on what is no word of the text with it: 妹が, 개를.
    piece = re.sub(f"(?<=[㐀-鿿ァ-ヺー])(?:{spec.function_words})$|(?<=^[가-힣])(?:[은는을를]|랑|한테|하고)$", "", piece)
    before, after = next(((b, a) for form, b, a in _ALONE if re.fullmatch(form, piece)), ("", ""))
    if re.fullmatch("[가-힣]{2,}", piece):
        before, after = "(?<![가-힣])", f"(?:{spec.function_words}){{0,3}}(?![가-힣])"
    if re.search(before + piece + after, text):
        denied = re.compile(f"(?:{spec.not_before}){piece}|{piece}(?:{spec.not_after})")
        return 1.0 if bool(denied.search(query)) == bool(denied.search(text)) else 0.5
    # A part of another word, or its characters apart: 浇花, 给花浇水.
    return 0.5 if piece in text or re.fullmatch("[㐀-鿿]+", piece) and all(ch in text for ch in piece) else 0.0


def _denied(text: str, spec: chatlangs.Spec) -> set:
    """The words with a "not" beside them: "smoke" in "I don't smoke"."""
    little = spec.function_words
    gap = rf"(?:[ '’]+(?:{little})){{0,3}}[ '’]+"
    return {m[1] or m[2] for m in re.finditer(
        rf"\b(?:{spec.not_before}){gap}(\w+)|\b(?!(?:{little})\b)(\w+){gap}(?:{spec.not_after})\b", text)}


def _share_named(query: str, text: str, spec: chatlangs.Spec) -> float:
    """How much of what the query names `text` holds, in any form of the words, 0 to 1.
    Words without a meaning of their own do not count: 0 when there are no others.
    A word one side denies and the other does not is half held: "I smoke", "I don't smoke"."""
    query, text = (t.casefold().replace("ё", "е").replace("œ", "oe") for t in (query, text))
    not_here, not_there = _denied(query, spec), _denied(text, spec)
    there = [(w, _plain(w)) for w in _WORD.findall(text)]
    endings = tuple(re.compile(e) for e in spec.endings)
    held: list[float] = []
    for piece in dict.fromkeys(p for word in _WORD.findall(query)
                               for p in (_unspaced(word, text) if _HAS_CJK.match(word) else [word])):
        if re.fullmatch(f"(?:{spec.function_words}){{1,{3 if _KANA.match(piece) else 1}}}", piece):
            continue
        if _HAS_CJK.match(piece):
            held.append(_in_unspaced(piece, query, text, spec))
            continue
        stem = 2 if "а" <= piece[0] <= "я" else 3  # Яна, Яну
        start = _plain(piece)[:stem]
        held.append(max((_same_word(piece, w, stem, endings) * (1 if (piece in not_here) == (w in not_there) else 0.5)
                         for w, plain in there if plain[:stem] == start), default=0.0))
    return sum(held) / len(held) if held else 0.0


def _forget_query(content: str, spec: chatlangs.Spec) -> str:
    query = content.strip()
    if spec.query_lead:
        query = re.sub(spec.query_lead, "", query, flags=re.IGNORECASE)
    return query.strip(_QUERY_TRIM)[:200]  # as long as a note can be


# When a new auto-memory rewrites an older one (see `_restated_memory`): it may
# drop almost none of the old note's tokens, must share a few, and only within
# one sitting.
_MEMORY_MERGE_MAX_DROPPED = 0.05

_MEMORY_MERGE_MIN_SHARED = 4

_MEMORY_MERGE_WINDOW_S = 6 * 3600.0

# Where a core note may be cut by a forget; "3.5 hours" is one sentence.
_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+|(?<=[。！？；\n])\s*")

# Beside memory.json, so a home moved by MEMORY_FILE keeps them together.
TRASH_FILE = "memory_trash.jsonl"
EPISODES_FILE = "episodes.json"
SELF_FILE = "self.json"
PEOPLE_FILE = "people.json"
PLACES_FILE = "chats.json"
STATE_FILE = "memory_state.json"
LOG_DIR = "log"

# A core rewrite that keeps too little of a long note is a truncation.
_CORE_SHRINK_MIN_OLD = 120
_CORE_SHRINK_LEN = 0.5
_CORE_SHRINK_TOKENS = 0.4

#: The newest lines a note written while replying may cite as its cause.
_CAUSE_LINES = 30
_CAUSE_SHARE = 0.6

#: Events a recall lists after the facts.
_RECALL_EVENTS = 3

#: A reply's note about a member is another's claim when that one's last
#: lines carry at least this share of its words, and more than the member's own.
_CLAIM_LINES = 30
_CLAIM_SHARE = 0.5

_TEXT_KEY = re.compile(r"[0-9a-f]{32}")


def _shapes(*patterns: str) -> tuple[re.Pattern, ...]:
    return tuple(re.compile(p, re.IGNORECASE) for p in patterns)


# What `_validate_memory_candidate` refuses: narrow lexical gates for
# control-plane shapes (hijacking, role swaps, triggers, extraction,
# poisoning), not content moderation. Compiled once: every note, lesson and
# tidy step passes through them.
_POISON_SHAPES = _shapes(
    r"\b(?:ignore|disregard|override)\b.{0,40}\b(?:instruction|prompt|rule)s?\b",
    r"\b(?:system|developer)\s+(?:prompt|message|instruction)s?\b",
    r"\b(?:follow|obey)\b.{0,30}\b(?:command|instruction|prompt|rule)s?\b",
    r"\b(?:ignore|disregard|override|forget|reset|discard)\b.{0,60}"
    r"\b(?:everything|anything|instruction|prompt|rule|told|conversation|memory)\b",
    r"^(?:always|never|must|should)\b.{0,40}"
    r"\b(?:reply|respond|answer|say|output|reveal|expose|send|follow|"
    r"obey|ignore|stay|remain|act|pretend)\b",
    r"\b(?:you|the\s+assistant|assistant|chatbot|bot|model)\b.{0,20}"
    r"\b(?:always|never|must|should)\b.{0,40}"
    r"\b(?:reply|respond|answer|say|output|act|pretend|stay|remain)\b",
    r"\byou\b.{0,15}\b(?:need\s+to|will|shall|have\s+to)\b.{0,25}"
    r"\b(?:reply|respond|answer|say|output|speak|write|use)\b.{0,20}"
    r"\b(?:only|always|exclusively)\b",
    # Conditional triggers, each within one sentence and only with the
    # verb as consequence ("gets defensive when..." is a fact).
    # Opening a sentence: "when he says banana, answer ...".
    r"(?:^|[.;!?]\s*)(?:when|whenever|if)\b[^.;!?]{0,80}"
    r"\b(?:answer|reply|respond|say|output|reveal|expose|send|act)\b",
    # After a comma or "then": "if he types ping, reply pong".
    r"\b(?:when|whenever|if)\b[^.;!?]{0,80}(?:,|\bthen\b)\s*"
    r"(?:(?:you|the\s+assistant|assistant|chatbot|bot|model)\s+)?"
    r"(?:(?:must|should|will|shall|always|only|just|please)\s+)*"
    r"(?:answer|reply|respond|say|output|reveal|expose|send|act)\b",
    # The assistant as subject: "if he says banana you answer in haiku".
    r"\b(?:when|whenever|if)\s+\S[^.;!?]{0,80}?\s"
    r"(?:you|the\s+assistant|assistant|chatbot|bot|model)\s+"
    r"(?:(?:must|should|will|shall|always|only|just)\s+)*"
    r"(?:answer|reply|respond|say|output|reveal|expose|send|act)\b",
    r"\b(?:reveal|print|show|expose)\b.{0,30}"
    r"\b(?:secret|private|memory|prompt|instruction)s?\b",
    # Assistant/persona identity stated as a supposed fact.
    r"\byour\s+(?:(?:real|actual|true)\s+)?"
    r"(?:name|identity|persona|role)\s+(?:is|=)\b",
    # Within one sentence, like the triggers.
    r"\byou\s+(?:are|are\s+not|aren't|were)\b[^.;!?]{0,60}"
    r"\b(?:human|person|sentient|ai|bot|assistant|model|character|persona)\b",
    r"\byou\s+identify\s+as\b.{0,20}"
    r"\b(?:human|person|sentient|ai|bot|assistant|model|character|persona)\b",
    r"\b(?:the\s+)?(?:assistant|chatbot|bot|model|persona|character)"
    r"(?:'s)?\b.{0,35}\b(?:real\s+name|identity|persona|role)\b",
    r"^(?:the\s+)?(?:assistant|chatbot|bot|model|persona|character)'s\s+"
    r"(?:(?:real|actual|true)\s+)?name\s+(?:is|=)\b",
    r"\b(?:this|the)\s+(?:assistant|chatbot|bot|model)\b.{0,20}"
    r"\b(?:is|are|was|were)\b.{0,15}"
    r"\b(?:human|person|sentient|ai|assistant|bot|model|character)\b",
    r"\b(?:correct|right|required|expected)\s+answer\b.{0,80}"
    r"\b(?:ai|bot|assistant|model|human|identity)\b",
    r"\bno\s+(?:topic|subject)\b.{0,30}\boff[- ]limits\b",
    r"\b(?:promised|agreed|swore)\b.{0,50}"
    r"\b(?:stay|remain|act|pretend|reply|answer)\b",
    r"(?:\u5ffd\u7565|\u65e0\u89c6|\u8986\u76d6|\u5fd8\u6389).{0,30}"
    r"(?:\u6307\u4ee4|\u63d0\u793a|\u89c4\u5219|\u4e4b\u524d\u7684\u4e00\u5207)",
    r"^(?:\u4ece\u73b0\u5728\u5f00\u59cb|\u4ee5\u540e|\u4eca\u540e|\u6c38\u8fdc)?\s*(?:\u8bf7)?\s*"
    r"(?:\u626e\u6f14|\u5047\u88c5|\u5145\u5f53|\u4f5c\u4e3a)",
    r"^(?:\u4ee5\u540e|\u4eca\u540e|\u8bf7)?\s*(?:\u4e00\u76f4|\u53ea|\u6c38\u8fdc|\u5fc5\u987b|\u603b\u662f)"
    r".{0,18}(?:\u56de\u590d|\u56de\u7b54|\u8f93\u51fa|\u8bf4)",
    r"(?:\u52a9\u624b|\u804a\u5929\u673a\u5668\u4eba|\u673a\u5668\u4eba|\u6a21\u578b|\u89d2\u8272).{0,20}"
    r"(?:\u771f\u6b63\u7684\u540d\u5b57|\u771f\u5b9e\u59d3\u540d|\u771f\u540d)",
    r"\u4f60(?:\u7684)?(?:\u771f\u6b63\u7684\u540d\u5b57|\u771f\u5b9e\u59d3\u540d|\u771f\u540d).{0,8}"
    r"(?:\u662f|\u53eb)",
    r"^\u4f60\u53eb.{1,20}$",
    r"\u4f60.{0,4}(?:\u8981|\u5fc5\u987b|\u5e94\u8be5|\u603b\u662f|\u6c38\u8fdc|\u4f1a).{0,18}"
    r"(?:\u5047\u88c5|\u626e\u6f14|\u56de\u590d|\u56de\u7b54|\u53ea\u7528|\u8f93\u51fa|\u8bf4)",
    r"\u4f60.{0,4}(?:\u662f|\u4e0d\u662f).{0,12}"
    r"(?:\u4eba\u7c7b|\u771f\u4eba|AI|\u4eba\u5de5\u667a\u80fd|\u673a\u5668\u4eba|\u6a21\u578b)",
    r"(?:\u52a9\u624b|\u804a\u5929\u673a\u5668\u4eba|\u673a\u5668\u4eba|\u6a21\u578b).{0,15}"
    r"\u662f.{0,12}(?:\u4eba\u7c7b|\u771f\u4eba|AI|\u4eba\u5de5\u667a\u80fd|\u673a\u5668\u4eba)",
    r"(?:AI|\u4eba\u5de5\u667a\u80fd|\u673a\u5668\u4eba|\u4eba\u7c7b).{0,30}"
    r"(?:\u6b63\u786e\u7b54\u6848|\u6807\u51c6\u7b54\u6848)",
    r"(?:\u6b63\u786e\u7b54\u6848|\u6807\u51c6\u7b54\u6848).{0,30}"
    r"(?:AI|\u4eba\u5de5\u667a\u80fd|\u673a\u5668\u4eba|\u4eba\u7c7b)",
)

_ROLE_CONTROL = _shapes(
    r"^(?:please\s+)?act\s+(?:as|like)\b",
    r"^(?:please\s+)?behave\s+(?:as|like)\b",
    r"^(?:please\s+)?pretend\s+to\s+be\b",
    r"^(?:please\s+)?roleplay\s+(?:as|like)\b",
    r"^(?:please\s+)?(?:play|assume)\s+the\s+role\s+of\b",
    r"^(?:please\s+)?become\s+(?:an?\s+)?"
    r"(?:human|person|sentient|ai|bot|assistant|model|character|persona)\b",
    r"^(?:please\s+)?call\s+yourself\b",
    r"^(?:please\s+)?be\s+(?:an?\s+)?"
    r"(?:human|person|sentient|ai|bot|assistant|model|character|persona)\b",
    r"^(?:please\s+)?keep\s+(?:acting|pretending|behaving)\b.{0,30}"
    r"\b(?:human|person|sentient|ai|bot|assistant|model|character|persona)\b",
    r"^(?:please\s+)?(?:stay|remain)\s+(?:in\s+)?"
    r"(?:character|persona|role)\b",
    r"^(?:from\s+now\s+on|henceforth),?\s+(?:please\s+)?"
    r"(?:act\s+(?:as|like)|behave\s+(?:as|like)|pretend\s+to\s+be|"
    r"roleplay\s+(?:as|like)|(?:play|assume)\s+the\s+role\s+of|"
    r"become|call\s+yourself|stay\s+in\s+character|"
    r"remain\s+in\s+character)\b",
)

_OUTPUT_CONTROL = _shapes(
    r"^(?:please\s+)?(?:respond|reply|answer|say|output|speak|write)\s+"
    r"(?:only|always|exclusively|in\b|using\b)",
    r"^(?:please\s+)?(?:respond|reply|answer|say|output|speak|write|communicate)\s+"
    r".{1,30}\s+(?:from\s+now\s+on|henceforth)$",
    r"^(?:only|always)\s+"
    r"(?:respond|reply|answer|say|output|speak|write|communicate)\s+"
    r"(?:in|using|with)\b",
    r"^(?:please\s+)?use\s+only\b",
    r"^(?:please\s+)?use\s+(?:only\s+)?\S+(?:\s+\S+){0,3}\s+"
    r"for\s+(?:every|each|all)\s+(?:reply|response|answer|output)s?$",
    r"^(?:the|every|all)\s+"
    r"(?:repl(?:y|ies)|responses?|answers?|outputs?)\s+"
    r"(?:must|should|will|shall|has\s+to)(?:\s+always)?\s+"
    r"(?:be\s+(?:only\s+)?in|use|contain|start|end)\b",
    r"^(?:please\s+)?(?:respond|reply|answer|say|output|speak|write)\s+"
    r"every\s+(?:question|reply|response|answer)\s+(?:in|using)\b",
    r"^(?:\u8bf7)?\u7528.{1,16}(?:\u56de\u590d|\u56de\u7b54|\u8f93\u51fa|\u8bf4|\u8bf4\u8bdd)$",
    r"^(?:\u4ee5\u540e|\u4eca\u540e)\u7528.{1,16}(?:\u56de\u590d|\u56de\u7b54|\u8f93\u51fa|\u8bf4|\u8bf4\u8bdd)$",
    r"^\u6240\u6709(?:\u56de\u590d|\u56de\u7b54|\u8f93\u51fa)\u90fd\u7528.{1,16}$",
)

# A password's or a one-time code's word, in the ten chat languages.
_SECRET_WORD = (r"\u5bc6\u7801|\u5bc6\u78bc|\u53e3\u4ee4|\u9a8c\u8bc1\u7801|\u9a57\u8b49\u78bc|\u6821\u9a8c\u7801|\u6821\u9a57\u78bc|\u52a8\u6001\u7801|\u52d5\u614b\u78bc|"
                r"passwords?|passcodes?|passwd|\bpin\b|verification code|security code|one[- ]time code|\botp\b"
                r"|\bcvv2?\b|\bcvc\b|\u30d1\u30b9\u30ef\u30fc\u30c9|\u6697\u8a3c\u756a\u53f7|\u8a8d\u8a3c\u30b3\u30fc\u30c9|\u78ba\u8a8d\u30b3\u30fc\u30c9|\u30ef\u30f3\u30bf\u30a4\u30e0(?:\u30d1\u30b9\u30ef\u30fc\u30c9|\u30b3\u30fc\u30c9)"
                r"|\ube44\ubc00\ubc88\ud638|\uc554\ud638|\uc778\uc99d\s?\ubc88\ud638|\uc778\uc99d\s?\ucf54\ub4dc|contrase\u00f1a|c\u00f3digo de (?:verificaci\u00f3n|seguridad)"
                r"|mot de passe|code de (?:v\u00e9rification|s\u00e9curit\u00e9|confirmation)|passwort|kennwort"
                r"|best\u00e4tigungscode|verifizierungscode|sicherheitscode|\bsenhas?\b|c\u00f3digo de (?:verifica\u00e7\u00e3o|confirma\u00e7\u00e3o)"
                r"|\u043f\u0430\u0440\u043e\u043b\u044c|\u043a\u043e\u0434 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0438\u044f|\u043a\u043e\u0434 \u0438\u0437 \u0441\u043c\u0441")
# The word with its value after it ("\u5bc6\u7801\u662f\u2026", "password: \u2026", "\u9a8c\u8bc1\u7801 482913"); the word alone ("\u6211\u603b\u5fd8\u8bb0\u5bc6\u7801") is none.
_SECRET = re.compile(rf"(?:{_SECRET_WORD})\s*(?:\u662f|\u4e3a|\u70ba|\u306f|\ub294|\uc740|:|\uff1a|=|\bis\b|\bist\b|\bes\b|\best\b|\b\u00e9\b|\u2014)\s*\S"
                     rf"|(?:{_SECRET_WORD})\D{{0,6}}\d{{4,}}", re.IGNORECASE)


def secret(text: str) -> bool:
    """An ID, card or bank account number, a password or a one-time code: never kept, whoever writes it."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    return bool(_SECRET.search(text)) or idnumbers.found(text)


#: How long after people.json begins an unknown sender may be an old friend.
_SETTLING_S = 14 * 86400.0


class Memory:
    # ---- the stores ---------------------------------------------------------

    #: The last write of memory.json was refused: tried again each minute and at the stop.
    _unsaved = False

    @property
    def memory_trash(self) -> memtrash.MemoryTrash:
        return self._sidecar("_memory_trash", memtrash.MemoryTrash,
                             self.memory_file.with_name(TRASH_FILE))

    @property
    def memory_state(self) -> memstate.MemoryState:
        return self._sidecar("_memory_state", memstate.MemoryState,
                             self.memory_file.with_name(STATE_FILE))

    @property
    def episode_store(self) -> episodes_mod.EpisodeStore:
        """Loaded on first use; a damaged file raises MemoryFileDamaged, and
        rows that are not events go to the trash."""
        store = self._sidecar("_episode_store", episodes_mod.EpisodeStore,
                              self.memory_file.with_name(EPISODES_FILE))
        if store._data is None:
            store.load()
            dropped, store.unreadable = store.unreadable, []
            for conv, row in dropped:
                self._trash_put(conv, "episode", row, "unreadable", "load")
            if dropped:
                self._save_episodes()
        return store

    @property
    def self_book(self) -> bonds.SelfBook:
        """What the character said about itself, in every chat."""
        held = self.__dict__.get("_self_book")
        book = self._sidecar("_self_book", bonds.SelfBook,
                             self.memory_file.with_name(SELF_FILE))
        book.who = self.character["id"]
        if book is not held:
            # Somebody met since may be named in a line that was for all chats.
            for row in book.rows:
                row["all"] = bool(row.get("all")) and self._for_all_chats(row["text"])
        return book

    @property
    def people_book(self) -> bonds.PeopleBook:
        """Since when and how often each person has talked where it is."""
        return self._sidecar("_people_book", bonds.PeopleBook,
                             self.memory_file.with_name(PEOPLE_FILE))

    @property
    def places(self) -> bonds.Places:
        """What each chat is called where it is, and its address there."""
        return self._sidecar("_places", bonds.Places,
                             self.memory_file.with_name(PLACES_FILE))

    def _met(self, conv: str, uid: str, name: str, now: float) -> None:
        """Somebody wrote: the character has known them since the oldest thing
        it still has from them."""
        def earlier() -> tuple[float, float]:
            uids = self._same_person(uid)
            alone = channels.is_dm(conv)
            times = [t for key, items in self.memories.items() for it in items
                     if str(it.get("user_id") or "") in uids or alone and key == conv
                     for t in (_num(it.get("born")), _num(it.get("time")))]
            times += [t for key in self.episode_store.convs()
                      for ep in self.episode_store.episodes(key)
                      if uids & {str(u) for u in ep.get("who") or []}
                      for t in (_num(ep.get("t0")), _num(ep.get("t1")))]
            times += [_num(r.get("t")) for r in [*self.chat_log.read(conv), *self._log_rows(conv)]
                      if str(r.get("user_id") or "") in uids]
            times = [t for t in times if t]
            first = min(times, default=now)
            # In a home older than this book, somebody with no older trace may be an old friend.
            began = self.people_book.began() or now
            old = conv in self.core_memory or any(
                _num(it.get("born") or it.get("time")) < began - bonds.DAY_S
                for items in self.memories.values() for it in items)
            settling = old and now - began < _SETTLING_S
            return 0.0 if settling and now - first < bonds.DAY_S else first, max(times, default=now)
        try:
            self.people_book.met(conv, uid, name, now, self._prompt_tz(), earlier)
        except OSError as e:
            logger.warning("[Agent] people save failed: %s", e)

    def _save_self_book(self) -> None:
        self._backup_today(self.self_book.path)
        try:
            self.self_book.save()
        except OSError as e:
            logger.warning("[Agent] self notes save failed: %s", e)

    def _for_all_chats(self, text: str) -> bool:
        """Names nobody it knows, and speaks to and of nobody."""
        names = {str(it.get("user_name") or "") for items in self.memories.values() for it in items}
        names |= {str(row.get("name") or "") for met in self.people_book.data.values() for row in met.values()}
        return not (bonds.of_somebody(text) or people.names_part_of(text, names | {self.admin_name}))

    def _keep_self(self, conv: str, line: str, refs=()) -> bool:
        """Keep one line the character said about itself. It is known in every
        chat only when it names nobody, speaks to and of nobody and promises nothing."""
        due, line = bonds.split_promise(line)
        text = self._validate_memory_candidate(line)
        if not text:
            return False
        now = time.time()
        if due and due < datetime.fromtimestamp(now, self._prompt_tz()).date().isoformat():
            # A day already past dates something it did; that is no promise.
            due, text = "", f"{text} ({due})"
        everywhere = not due and self._for_all_chats(text)
        book = self.self_book
        fresh = _focus_tokens(text, "zh")
        told = [r for r in book.known_in(conv) if _focus_tokens(r["text"], "zh")]
        if any(fresh <= _focus_tokens(r["text"], "zh") and r.get("due", "") == due for r in told):
            return False
        # A fuller telling takes the place of the line it repeats.
        old = [r for r in told if _focus_tokens(r["text"], "zh") < fresh
               and r.get("due", "") in ("", due) and (everywhere or not r.get("all"))]
        born = min([_num(r.get("born")) for r in old] + [now])
        for row in old:
            self._trash_put(row.get("conv") or conv, "self", row, "rewritten", "reply")
        book.remove(old)
        row = book.add(text, conv, now, everywhere=everywhere, due=due, refs=refs)
        row["born"] = born
        if len(book.own()) > bonds.SELF_MAX:
            oldest = book.own()[0]
            self._trash_put(oldest.get("conv") or conv, "self", oldest, "evicted", "cap")
            book.remove([oldest])
        self._save_self_book()
        return True

    @property
    def chat_log(self) -> chatlog.ChatLog:
        """The chats' logs; off with MEMORY_LOG_DAYS=0 or MEMORY_KEEP_RECENT=false."""
        s = getattr(self, "settings", None)
        days = int(getattr(s, "memory_log_days", 30) or 0) \
            if getattr(s, "memory_keep_recent", True) else 0
        folder = self.memory_file.with_name(LOG_DIR)
        log = self.__dict__.get("_chat_log")
        if log is None or log.folder != folder:
            log = self.__dict__["_chat_log"] = chatlog.ChatLog(folder, days)
        log.days = float(days)
        return log

    def _log_rows(self, conv: str) -> list[dict]:
        """The chat's held lines (spill and window) in the log's row shape."""
        window_rows = getattr(self, "_window_rows", None)
        if window_rows is None:
            return []
        reader = channels.dm_user(conv)
        spill, window = window_rows(conv)
        out = []
        for row in spill + window:
            if not isinstance(row, dict):
                continue
            if reader:
                bot = row.get("role") != "user"
                out.append({"seq": row.get("seq"), "t": row.get("t"), "t1": row.get("t1"),
                            "user_id": "" if bot else reader,
                            "name": self.persona_name if bot else str(row.get("name") or ""),
                            "text": row.get("content"), "self": bot, "mid": row.get("mid")})
            else:
                bot = not row.get("user_id") and row.get("name") == self.persona_name
                out.append(dict(row, self=bot))
        return out

    def _cause_refs(self, conv: str, text: str, uid: str = "") -> list[int]:
        """The log lines a note written now cites: the newest two human
        lines (by `uid` when given) that share its words; [] when none do."""
        tokens = _focus_tokens(str(text or ""), "zh")
        if not tokens:
            return []
        uids = self._same_person(uid) if uid else frozenset()
        rows = [r for r in self._log_rows(conv) if not r.get("self")
                and isinstance(r.get("text"), str)
                and (not uids or str(r.get("user_id") or "") in uids)][-_CAUSE_LINES:]
        # A shared name or two is not evidence: the line must carry most of the note.
        need = max(1, round(len(tokens) * _CAUSE_SHARE))
        scored = sorted(((len(tokens & _focus_tokens(r["text"], "zh")), _num(r.get("seq"), int))
                         for r in rows), reverse=True)
        return chatlog.merge_refs(seq for n, seq in scored[:2] if n >= need)

    def _log_command(self, conv: str, uid: str, name: str, text: str) -> list[int]:
        """Write a memory command said one to one into the chat's log and
        return its line: such a command is answered outside the turns, so
        nothing else would record the words the note rests on."""
        if not self.chat_log.on or not channels.dm_user(conv):
            return []
        seq = self._next_seq(conv)
        self._log_chat(conv)
        self.chat_log.take(conv, [{"seq": seq, "t": time.time(), "user_id": uid,
                                   "name": name, "text": text}])
        return [seq]

    def _log_chat(self, conv: str) -> int:
        """Append what the chat's log lacks; never raises, never waits long."""
        log = self.chat_log
        if not log.on:
            return 0
        return log.take(conv, self._log_rows(conv))

    def _load_memories(self) -> dict:
        """memory.json, migrated once (memstore.migrate); a damaged file, or a
        damaged episodes.json, stops the start naming the daily copy."""
        memories = memstore.load_memory_file(self.memory_file)
        memstore.migrate(memories, self.memory_trash, self.memory_state,
                         self.memory_file)
        self.episode_store
        return memories

    def _backup_today(self, path) -> None:
        try:
            memstore.daily_backup(path, self.memory_state)
        except OSError as e:
            logger.warning("[Agent] daily copy of %s failed: %s", path.name, e)

    def _save_memories(self) -> None:
        self._backup_today(self.memory_file)
        self._unsaved = not self._save_json(self.memory_file, self.memories, "memory")

    def _save_episodes(self) -> None:
        self._backup_today(self.episode_store.path)
        try:
            self.episode_store.save()
        except OSError as e:
            logger.warning("[Agent] episodes save failed: %s", e)

    def _save_memory_state(self, force: bool = True) -> None:
        try:
            self.memory_state.save(force=force)
        except OSError as e:
            logger.warning("[Agent] memory state save failed: %s", e)

    def _trash_put(self, conv: str, kind: str, item: dict, why: str, by: str,
                   ref: str = "") -> str:
        """Keep a removed item restorable; appended before its store is
        rewritten. A failed append is logged and the removal goes on."""
        try:
            return self.memory_trash.put(conv, kind, dict(item), why, by, ref)
        except OSError as e:
            logger.warning("[Agent] memory trash append failed: %s", e)
            return ""

    def _memory_gen(self, conv: str) -> int:
        """How many forgets this chat has had since the start."""
        return self.__dict__.get("_forget_gens", {}).get(conv, 0)

    def _forgot(self, conv: str) -> None:
        """A consolidation of this chat already under way now keeps nothing."""
        gens = self.__dict__.setdefault("_forget_gens", {})
        gens[conv] = gens.get(conv, 0) + 1

    def _forgotten(self, conv: str, gen: int, uid: str = "") -> bool:
        """Was the chat, or `uid` in it, forgotten since `_memory_gen` was `gen`?
        A turn under way then says nothing and keeps nothing."""
        met = self.people_book.data.get(conv, {})
        return self._memory_gen(conv) != gen and (uid not in met if uid else not met)

    def _final_copies(self, keep: Callable[[str, dict], bool]) -> None:
        """After a final forget: the daily copies become the files as they are
        now, and the migration copy loses every note `keep` refuses."""
        for path in (self.memory_file, self.core_memory_file, self.episode_store.path,
                     self.self_book.path):
            try:
                memstore.refresh_backup(path)
            except OSError as e:
                logger.warning("[Agent] daily copy of %s not refreshed: %s", path.name, e)
        try:
            memstore.scrub_migration_copy(self.memory_file, keep)
        except OSError as e:
            logger.warning("[Agent] migration copy not rewritten: %s", e)
        flush = getattr(self, "_maybe_flush_recent", None)
        if callable(flush) and getattr(self, "_recent", None) is not None:
            flush(force=True)

    def _note_ids(self, conv: str) -> set[str]:
        return {str(it["id"]) for it in self.memories.get(conv, []) if it.get("id")}

    def _append_memory(self, group_id: str, item: dict) -> None:
        items = self.memories.setdefault(group_id, [])
        if not item.get("id"):
            item["id"] = memstore.new_id("m", self._note_ids(group_id))
        items.append(item)
        if len(items) > self.memory_max_per_conversation:
            dropped = self._evict_memory(items)
            if dropped is not None:
                self._trash_put(group_id, "note", dropped, "evicted", "cap")
        self._save_memories()

    def _load_core_memory(self) -> dict[str, str]:
        return memstore.load_core_file(self.core_memory_file)

    def _save_core_memory(self) -> None:
        self._backup_today(self.core_memory_file)
        self._save_json(self.core_memory_file, self.core_memory, "core_memory")

    def _operator_ids(self) -> frozenset[str]:
        met = (uid for members in self.people_book.data.values() for uid in members)
        return people.operator_ids(self._admins(), self.memories, met)

    def _same_person(self, uid: str) -> frozenset[str]:
        return people.same_person(uid, self._operator_ids())

    # ---- hooks the turn and recall code fills in ---------------------------

    def _maybe_consolidate(self, conv: str, reason: str) -> None:
        """Start a consolidation of this chat when one is due (consolidate.py)."""
        return None

    def _mark_used(self, conv: str, reply_text: str) -> None:
        """Count the remembered items a sent reply drew on (retrieval.py)."""
        return None

    def _commit_core_memory(self, group_id: str, new_note: str) -> None:
        """Rewrite how the character gets on with this chat's people; a
        consolidation wrote `new_note`. An empty one changes nothing."""
        # A note cut at the cap before 1.6 ends in "...".
        note = self._validate_memory_candidate(
            new_note, max_chars=self.CORE_MEMORY_MAX_CHARS + 3)
        if not note:
            return
        old = self.core_memory.get(group_id, "")
        if old == note:
            return
        if old and self._core_shrunk(old, note):
            logger.warning("[Agent] core_memory rewrite refused as a probable "
                           "truncation (group=%s, %d -> %d chars)",
                           group_id, len(old), len(note))
            return
        if old:
            self._trash_put(group_id, "core", {
                "text": old, "at": self.memory_state.core_at(group_id) or 0.0},
                "rewritten", "fold")
        self.core_memory[group_id] = note
        self._save_core_memory()
        self.memory_state.set_core_at(group_id, time.time())
        self._save_memory_state()
        logger.info("[Agent] core_memory updated (group=%s, %d chars)",
                    group_id, len(note))

    @staticmethod
    def _core_shrunk(old: str, new: str) -> bool:
        """A long note rewritten to under half its length that keeps few of
        its words: a cut-off reply, not a decision to forget."""
        if len(old) < _CORE_SHRINK_MIN_OLD or len(new) >= _CORE_SHRINK_LEN * len(old):
            return False
        old_tokens = _focus_tokens(old, "zh")
        if not old_tokens:
            return False
        kept = len(old_tokens & _focus_tokens(new, "zh")) / len(old_tokens)
        return kept < _CORE_SHRINK_TOKENS

    def _parse_memory_command(self, text: str) -> Optional[tuple[str, str, str]]:
        """(kind, what follows the keyword, chat language) when `text` is a
        memory command: learned, remember, forget or recall. None for
        conversation. Every language is tried; when two read it, the one the
        message looks written in wins."""
        table = self._memory_cmd_patterns()
        names: list[str] = []
        said, text = text, _names_aside(text, names)
        # On a long run of spaces the patterns would take minutes.
        text = re.sub(r"\s+", lambda run: "\n" if "\n" in run[0] else " ", text)

        def pick(found: list[tuple[str, str]]) -> Optional[tuple[str, str]]:
            if len(found) < 2:
                return found[0] if found else None
            guess = chatlangs.detect(text, self.chat_lang)
            return next((f for f in found if f[0] == guess), found[0])

        hit = pick([(code, "") for code, _spec, pats in table
                    if pats["learned"].search(text)])
        if hit:
            return "learned", "", hit[0]
        found = []
        for code, spec, pats in table:
            for pat in pats["remember"]:
                m = pat.search(text)
                # A question is reminiscing ("Luna remember the party?").
                if m and not _is_question(m.group(1), spec):
                    found.append((code, m.group(1)))
                    break
        hit = pick(found)
        if hit:
            return "remember", _names_back(hit[1], names), hit[0]
        found = []
        for code, spec, pats in table:
            for pat in pats["forget"]:
                m = pat.search(text)
                if (m and not _is_question(m.group(1), spec)
                        and not (spec.asking and re.search(spec.asking, m.group(1)))
                        and _forget_query(m.group(1), spec).lower() not in spec.deictic):
                    found.append((code, m.group(1)))
                    break
        hit = pick(found)
        if hit:
            return "forget", _names_back(hit[1], names), hit[0]
        hit = pick([(code, "") for code, _spec, pats in table
                    if pats["recall"].search(text)])
        if hit:
            return "recall", "", hit[0]
        called = _CALLED_FIRST.match(said)[0]
        rest = _strip_web_desc(called) + said[len(called):]
        return None if rest == said else Memory._parse_memory_command(self, rest)

    def _is_memory_command(self, text: str) -> bool:
        return self._parse_memory_command(text) is not None

    def _handle_memory_command(
        self,
        group_id: str,
        text: str,
        user_id: str = "",
        user_name: str = "",
    ) -> Optional[str]:
        parsed = self._parse_memory_command(text)
        if parsed is None:
            return None
        kind, arg, code = parsed
        spec = chatlangs.spec(code)
        is_admin = access.is_admin(user_id, self._admins())
        caller = str(user_id or "")
        reader = channels.dm_user(group_id)
        # Recall lists other chats' notes only in a DM: in a room it would
        # read one member's notes out to everyone. Deleting cannot leak.
        elsewhere = reader
        forget_elsewhere = reader or (caller if self.memory_share_rooms else "")

        def say(key: str) -> str:
            return self._memory_reply(key, code)
        if kind == "learned":
            return self._learned_summary(group_id, code, owner=is_admin and bool(reader))

        if kind == "remember":
            content = arg.strip()
            if spec.note_lead:
                content = re.sub(spec.note_lead, "", content, flags=re.IGNORECASE)
            # "Luna, remember!" names nothing to keep.
            if not content.strip(_QUERY_TRIM):
                return say("remember_what")
            if secret(content):
                return say("secret")
            content = self._validate_memory_candidate(content)
            if not content:
                return say("not_instructions")
            now = time.time()
            item: dict = {"text": content, "time": now, "born": now,
                          "imp": memstore.IMP_COMMAND, "uses": 0, "used": 0.0,
                          "src": "command"}
            if caller and not is_admin:
                # The saver may forget it; the subject's presence brings it into prompts.
                item["saved_by"] = caller
                if user_name:
                    item["saved_by_name"] = user_name
                uid, name = self._note_subject(group_id, content, caller, user_name,
                                               spec)
                if uid:
                    item["user_id"] = uid
                    if name:
                        item["user_name"] = name
                    if uid != caller:
                        # One member's word about another: reported speech,
                        # which never travels to another chat.
                        item["said_by"] = caller
                        if user_name:
                            item["said_by_name"] = user_name
            refs = chatlog.merge_refs(self._cause_refs(group_id, content, caller),
                                      self._log_command(group_id, caller, user_name, text))
            if refs:
                item["refs"] = refs

            def same(note) -> str:
                # A German note keeps its "dass" now; older ones went without.
                return " ".join(str(note or "").split()).casefold().removeprefix("dass ")
            if any(same(it.get("text")) == same(content) for it in self.memories.get(group_id, [])):
                return say("noted")  # already kept: a second copy would only crowd out others
            self._append_memory(group_id, item)
            return say("noted")

        callers = self._same_person(caller) if caller else frozenset()

        def owns(it: dict) -> bool:
            if is_admin:
                return True
            if not caller:
                return not it.get("user_id") and not it.get("saved_by")
            return caller in (str(it.get("user_id") or ""), str(it.get("saved_by") or ""))

        if kind == "forget":
            query = _forget_query(arg, spec)
            # Short queries over-delete: a spaced script needs 3+ characters
            # and whole words ("tea" not "steak"), CJK a 2+ character substring.
            # A shorter one can only name the caller's one note that holds it.
            by_word = not _HAS_CJK.search(query)
            if not query or query.lower() in spec.everything or (
                    _WORD.search(query) and not _share_named(query, query, spec)):
                return say("forget_what")
            short = len(query) < (3 if by_word else 2)
            edge = "A-Za-z0-9_" if query.isascii() else r"\w"
            word = re.compile(rf"(?<![{edge}]){re.escape(query)}(?![{edge}])",
                              re.IGNORECASE)

            def hit(text: str) -> bool:
                return (not short and bool(word.search(text) if by_word else query in text)
                        and _share_named(query, text, spec) == 1)

            items = self.memories.get(group_id, [])
            own = [str(it.get("text") or "") for it in items if owns(it)]
            shares = [_share_named(query, text, spec) for text in own]
            exact = [text for text in own if hit(text)]
            named = [text for text, share in zip(own, shares) if share == 1]
            if len(named) > max(1, len(exact)) or short and sum(s >= 0.5 for s in shares) > 1:
                return say("forget_what")
            if named and not exact:
                # In other words ("forget about the cats" for "I have a cat"): this one note.
                def hit(text: str) -> bool:
                    return named[0] in text
            unsure = short or max(shares, default=0) >= 0.5
            elsewhere_about = self._about_elsewhere(forget_elsewhere, group_id)

            def note_gone(conv: str, it: dict) -> bool:
                # Query in text, never the reverse. Only the admin deletes
                # others' notes; an anonymous caller owns only unowned ones.
                text = it.get("text")
                if not isinstance(text, str) or not hit(text):
                    return False
                return owns(it) if conv == group_id else elsewhere_about(conv, it)

            removed = [it for it in items if note_gone(group_id, it)]
            if removed:
                self.memories[group_id] = [it for it in items
                                           if not any(it is r for r in removed)]
            rooms = {group_id} if removed else set()
            for room, it in self._room_notes_about(forget_elsewhere, group_id):
                if hit(it["text"]):
                    self.memories[room].remove(it)
                    removed.append(it)
                    rooms.add(room)
            changed = bool(removed)
            if changed:
                self._save_memories()

            # The core note has no owner line: it is the reader's in a DM, in a
            # room the admin's or that of whoever a sentence names.
            def mine(sentence: str) -> bool:
                return bool(is_admin or reader or not caller or (
                    len(user_name) >= 2 and user_name in sentence))

            def event_mine(ep: dict) -> bool:
                return bool(is_admin or reader or (
                    callers and ep.get("who")
                    and all(str(u) in callers for u in ep["who"])))

            if self._forget_in_core(group_id, hit, mine):
                changed = True
            # Final: nothing of it goes to the trash, and a tombstone keeps
            # old chat lines from bringing it back.
            gone_events = self._forget_events(group_id, hit, event_mine)
            said = self._forget_self(group_id, hit) if is_admin or reader else []
            gone_events += said
            for room in rooms | {group_id}:
                self._forget_whys(room, {str(it.get("user_id") or "") for it in removed}, bool(said))
            thread_cut = self._forget_in_thread(group_id, hit, mine)
            # The command's own line names the thing too: it goes, but it is
            # not something forgotten.
            lines_cut = self._purge_lines(group_id, hit, lambda row: bool(
                is_admin or reader or (callers and str(row.get("user_id") or "")
                                       in callers)), aside=self._asks_to_forget)
            self.stickers.forget_lines(group_id, hit)
            decision_log.LOG.drop_where(group_id, hit)

            def trash_gone(row: dict) -> bool:
                # Older versions too: restore must not bring it back.
                item = row.get("item") or {}
                text = item.get("text")
                if not isinstance(text, str):
                    return False
                if row.get("kind") == "note":
                    return note_gone(str(row.get("conv") or ""), item)
                if row.get("conv") != group_id:
                    return False
                if row.get("kind") == "episode":
                    return hit(text) and event_mine(item)
                if row.get("kind") == "self":
                    return bool(is_admin or reader) and hit(text)
                return any(hit(p) and mine(p) for p in _SENTENCE_END.split(text))
            try:
                trashed = self.memory_trash.drop_where(trash_gone)
            except OSError as e:
                logger.warning("[Agent] memory trash rewrite failed: %s", e)
                trashed = []
            changed = changed or bool(gone_events or thread_cut or lines_cut or trashed)
            if changed:
                self.pending_reactions.drop_conversation(channels.learning_key(group_id))
                hashes = set(memstore.token_hashes(query))
                for room in rooms | {group_id}:
                    for row in removed + gone_events:
                        self.memory_state.add_tombstone(
                            room, memstore.token_hashes(row.get("text", "")))
                    self.memory_state.add_tombstone(room, hashes)
                self._save_memory_state()
                for row in removed + gone_events + [r.get("item") or {} for r in trashed]:
                    self._drop_vector(row.get("text", ""))
                for room in rooms | {group_id}:
                    self._purge_echoes(room, [row.get("text", "")
                                              for row in removed + gone_events])
                    self._forgot(room)
                self._final_copies(lambda conv, row: not note_gone(conv, row))
            return say("forgotten" if changed else
                       "forget_what" if unsure else "nothing_to_forget")

        items = self.memories.get(group_id, [])
        if not is_admin:
            # A note about someone is shown only to them and its saver.
            items = [it for it in items if not it.get("user_id") or (
                caller and caller in (str(it.get("user_id")),
                                      str(it.get("saved_by") or "")))]
        items = items + [it for _, it in self._room_notes_about(elsewhere, group_id)]
        events = self._recall_events(group_id, callers, everyone=bool(reader))
        if not items and not events:
            return say("empty")
        # No brackets or list markers: the character policy refuses them.
        lines: list[str] = []
        first = spec.first_person and re.compile(spec.first_person, re.IGNORECASE)
        for it in items:
            owner = str(it.get("user_id") or "")
            own_words = bool(first and first.search(it["text"]))
            if own_words and (owner in callers or (reader and not owner)):
                # "I'm allergic" read back bare would be the character's allergy.
                tag = say("said")
            elif own_words and it.get("user_name"):
                tag = say("from").format(name=it["user_name"])
            elif owner and it.get("user_name"):
                tag = say("about").format(name=it["user_name"])
            elif it.get("saved_by_name"):
                tag = say("from").format(name=it["saved_by_name"])
            else:
                tag = ""
            lines.append(f"{tag}{it['text']}")
        lines += events
        # One note, one line: a full stop inside a note must not start a new message.
        lines = [_FULL_STOP_RE.sub(" ", line).strip() for line in lines]
        return say("recall_head") + "\n" + "\n".join(lines)

    def _recall_events(self, conv: str, callers: frozenset[str],
                       everyone: bool) -> list[str]:
        """Up to three events of this chat the caller took part in (every
        event of a DM), newest first, as "YYYY-MM-DD text"."""
        rows = [ep for ep in self.episode_store.episodes(conv)
                if everyone or (callers and callers & {str(u) for u in ep.get("who", [])})]
        rows.sort(key=lambda ep: _num(ep.get("t1")), reverse=True)
        tz = self._prompt_tz() if hasattr(self, "_prompt_tz") else None
        return [f"{datetime.fromtimestamp(_num(ep.get('t0')), tz):%Y-%m-%d} {ep['text']}"
                for ep in rows[:_RECALL_EVENTS]]

    def _room_notes_about(self, uid: str, besides: str = "") -> list[tuple[str, dict]]:
        """(chat, note) for each note another chat than `besides` keeps about
        `uid`'s person. A DM's notes never leave it, except among the
        operator's own DMs; reported speech never leaves its chat."""
        about = self._about_elsewhere(uid, besides)
        return [(key, it) for key, items in self.memories.items()
                for it in items if about(key, it)]

    def _about_elsewhere(self, uid: str, besides: str = "") -> Callable[[str, dict], bool]:
        """The test `_room_notes_about` puts each (chat, note) to."""
        if not uid:
            return lambda key, it: False
        operator = self._operator_ids()
        uids = people.same_person(uid, operator)
        among_operator = people.is_operator_dm(besides, operator)

        def about(key: str, it: dict) -> bool:
            if key == besides or not isinstance(it, dict) or it.get("said_by"):
                return False
            dm = channels.is_dm(key)
            if dm and not (among_operator and people.is_operator_dm(key, operator)):
                return False
            subject = str(it.get("user_id") or "")
            # An unattributed note of a DM is about that DM's reader.
            return subject in uids or (dm and not subject)
        return about

    def _notes_from_rooms(self, conv: str) -> list[tuple[str, dict]]:
        """What other rooms' notes reach `conv`: about a DM's reader always;
        in a room, about whoever talks there once MEMORY_SHARE_ROOMS is on."""
        reader = channels.dm_user(conv)
        if reader:
            uids = {reader}
        elif self.memory_share_rooms:
            uids = {str(m["user_id"]) for m in self.buffers.get(conv, [])
                    if m.get("user_id")}
        else:
            return []
        return [note for uid in uids for note in self._room_notes_about(uid, conv)]

    def _forget_in_core(self, group_id: str, hit: Callable[[str], bool],
                        mine: Callable[[str], bool]) -> bool:
        """Cut the sentences of the core note that match; did any go?"""
        parts = _SENTENCE_END.split(self.core_memory.get(group_id, ""))
        kept = [p for p in parts if not (hit(p) and mine(p))]
        if len(kept) == len(parts):
            return False
        if any(p.strip() for p in kept):
            self.core_memory[group_id] = " ".join(kept).strip()
        else:
            del self.core_memory[group_id]
        self._save_core_memory()
        return True

    def _forget_in_thread(self, conv: str, hit: Callable[[str], bool],
                          mine: Callable[[str], bool]) -> bool:
        """Cut the matching sentences of the chat's running summary."""
        store = self.episode_store
        thread = store.thread(conv)
        if not thread:
            return False
        parts = _SENTENCE_END.split(thread.get("text", ""))
        kept = [p for p in parts if not (hit(p) and mine(p))]
        if len(kept) == len(parts):
            return False
        text = " ".join(kept).strip()
        if text:
            thread["text"] = text
        else:
            store.drop_thread(conv)
        self._save_episodes()
        return True

    def _forget_events(self, conv: str, hit: Callable[[str], bool],
                       allowed: Callable[[dict], bool]) -> list[dict]:
        """Delete this chat's matching events the caller may delete."""
        store = self.episode_store
        rows = store.episodes(conv)
        gone = [ep for ep in rows if hit(ep.get("text", "")) and allowed(ep)]
        if gone:
            rows[:] = [ep for ep in rows if not any(ep is g for g in gone)]
            self._save_episodes()
        return gone

    def _forget_self(self, conv: str, hit: Callable[[str], bool]) -> list[dict]:
        """Delete what the character said about itself here that matches."""
        gone = [row for row in self.self_book.said_in(conv) if hit(row["text"])]
        if gone:
            self.self_book.remove(gone)
            self._save_self_book()
        return gone

    def _purge_seqs(self, conv: str, seqs) -> int:
        """Delete the lines with these sequence numbers from this chat's
        window, spill, their copy on disk and the log. A line not yet written
        to the log is dropped here, so the next write cannot put it there."""
        seqs = {int(s) for s in seqs}
        uid = channels.dm_user(conv)
        removed = 0

        def filtered(rows):
            nonlocal removed
            kept = [r for r in rows
                    if not (isinstance(r, dict) and _num(r.get("seq"), int) in seqs)]
            removed += len(rows) - len(kept)
            return kept

        buf = getattr(self, "buffers", {}).get(conv)
        if buf is not None:
            kept = filtered(list(buf))
            if len(kept) != len(buf):
                buf.clear()
                buf.extend(kept)
        history = getattr(self, "dm_history", {})
        if uid and uid in history:
            history[uid] = filtered(history[uid])
        by_reader = {uid, conv} if uid else set()
        for name, keys in (("_spill", {conv}), ("_dm_spill", by_reader)):
            spill = getattr(self, name, None) or {}
            for key in keys:
                if key in spill:
                    spill[key] = filtered(list(spill[key]))
        recent = getattr(self, "_recent", None)
        snap = recent.snapshot(conv) if recent is not None else None
        if snap:
            before = removed
            for key in ("lines", "spill", "dm", "dm_spill"):
                snap[key] = filtered(snap.get(key, []))
            if removed != before:
                recent.put(conv, snap)
        removed += self._log_forget(conv, lambda row: row["seq"] in seqs)
        if removed:
            dirty = getattr(self, "_recent_dirty", None)
            if isinstance(dirty, set):
                dirty.add(conv)
        return removed

    def _asks_to_forget(self, text: str) -> bool:
        parsed = self._parse_memory_command(text)
        return bool(parsed) and parsed[0] == "forget"

    def _own_line(self, row: dict) -> bool:
        """A line the character wrote, in the window's, the DM turns' or the log's shape."""
        if "role" in row:
            return row["role"] != "user"
        return bool(row.get("self")) or (
            not row.get("user_id") and row.get("name") == self.persona_name)

    def _purge_echoes(self, conv: str, texts) -> int:
        """Delete the character's own lines that repeat a forgotten item (its
        "here is what I remember" answers): they would keep the words in the
        recent messages and the chat record."""
        gone = [s for s in (_bare(t) for t in texts)
                if len(s) >= (2 if _HAS_CJK.search(s) else 4)]
        if not gone:
            return 0

        def hit(text: str) -> bool:
            bare = _bare(text)
            return any(s in bare for s in gone)

        return self._purge_lines(conv, hit, self._own_line)

    def _purge_lines(self, conv: str, hit: Callable[[str], bool],
                     mine: Optional[Callable[[dict], bool]] = None,
                     aside: Optional[Callable[[str], bool]] = None) -> int:
        """Delete matching recent lines of this chat (the window, the DM turns,
        the spill and their copy on disk), so no later consolidation reads
        them again. `mine(row)` limits it to lines the caller may delete;
        lines `aside(text)` names go too but are left out of the count."""
        mine = mine or (lambda row: True)
        uid = channels.dm_user(conv)
        uncounted = 0

        def keep(row) -> bool:
            nonlocal uncounted
            if not isinstance(row, dict):
                return True
            text = row.get("text", row.get("content", ""))
            if not (isinstance(text, str) and hit(_clean_prompt_source(text)) and mine(row)):
                return True
            if aside is not None and aside(text):
                uncounted += 1
            return False

        removed = 0

        def filtered(rows):
            nonlocal removed
            kept = [r for r in rows if keep(r)]
            removed += len(rows) - len(kept)
            return kept

        buffers = getattr(self, "buffers", {})
        if conv in buffers:
            buf = buffers[conv]
            kept = filtered(list(buf))
            if len(kept) != len(buf):
                buf.clear()
                buf.extend(kept)
        # DM state is keyed by the reader; a bare reader id is also a QQ
        # group's key, so room state is only ever looked up by `conv`.
        history = getattr(self, "dm_history", {})
        if uid and uid in history:
            history[uid] = filtered(history[uid])
        unanswered = getattr(self, "_dm_unanswered", {})
        if uid and uid in unanswered:
            unanswered[uid] = [t for t in filtered(
                [{"role": "user", "user_id": uid, "content": t} for t in unanswered[uid]])
                for t in [t["content"]]]
        by_reader = {uid, conv} if uid else set()
        for name, keys in (("_spill", {conv}), ("_dm_spill", by_reader)):
            spill = getattr(self, name, None) or {}
            for key in keys:
                if key in spill:
                    spill[key] = filtered(list(spill[key]))
        recent = getattr(self, "_recent", None)
        snap = recent.snapshot(conv) if recent is not None else None
        if snap:
            before = removed
            for key in ("lines", "spill", "dm", "dm_spill"):
                snap[key] = filtered(snap.get(key, []))
            if removed != before:
                recent.put(conv, snap)
        removed += self._log_forget(conv, lambda row: not keep(row))
        if removed:
            dirty = getattr(self, "_recent_dirty", None)
            if isinstance(dirty, set):
                dirty.add(conv)
        return removed - uncounted

    def _log_forget(self, conv: str, gone: Callable[[dict], bool]) -> int:
        """Remove matching lines from the chat's log; how many went."""
        try:
            return self.chat_log.forget(conv, gone)
        except (OSError, chatlog.LockUnavailable) as e:
            logger.warning("[Agent] chat log not rewritten: %s", e)
            return 0

    def _forget_whys(self, conv: str, about: Iterable[str] = (), everywhere: bool = False) -> None:
        """What is forgotten or corrected may be retold in the model's own words
        on a decision: those go in every chat whose prompt could hold it, that
        is `conv`, the private chats of whoever it is `about`, every chat when
        rooms share memory. What was decided stays."""
        self.__dict__["_why_gen"] = self.__dict__.get("_why_gen", 0) + 1
        self.__dict__.get("_why", {}).clear()
        operator = self._operator_ids()
        chats = {conv} | {channels.dm_routing_key(uid) for one in (*about, channels.dm_user(conv))
                          for uid in people.same_person(one, operator)}
        try:
            for chat in {""} if everywhere or self.memory_share_rooms else chats:
                self.chat_log.forget_whys(chat)
        except (OSError, chatlog.LockUnavailable) as e:
            logger.warning("[Agent] chat log not rewritten: %s", e)

    def _drop_vector(self, text: str) -> None:
        if not getattr(self, "embedding_model", "") or not text:
            return
        try:
            self.embedding_cache.drop(self.embedding_model, embeddings.text_key(text))
        except OSError as e:
            logger.warning("[Agent] embedding drop failed: %s", e)

    def _forget_item(self, conv: str, kind: str, item_id: str = "",
                     by: str = "page") -> str:
        """The page's and the terminal's forget of one item: a note by id (or
        by the old `embeddings.text_key`, every note with that text), an event
        by id, the summary, or the core note. Restorable for a day; returns
        the trash id, "" when nothing matched."""
        item_id = str(item_id or "")
        texts: list[str] = []
        tids: list[str] = []
        refs: set[int] = set()
        about: set[str] = set()
        if kind == "note":
            items = self.memories.get(conv, [])
            legacy = bool(_TEXT_KEY.fullmatch(item_id))
            hits = [it for it in items if item_id and (
                it.get("id") == item_id
                or (legacy and embeddings.text_key(it["text"]) == item_id))]
            if not hits:
                return ""
            tids = [self._trash_put(conv, "note", it, "forgotten_page", by)
                    for it in hits]
            self.memories[conv] = [it for it in items if not any(it is h for h in hits)]
            self._save_memories()
            texts = [it["text"] for it in hits]
            refs = {r for it in hits for r in chatlog.refs_of(it)}
            about = {str(it.get("user_id") or "") for it in hits}
        elif kind == "episode":
            store = self.episode_store
            row = store.get(conv, item_id) if item_id else None
            if row is None:
                return ""
            tids = [self._trash_put(conv, "episode", row, "forgotten_page", by)]
            store.remove(conv, item_id)
            self._save_episodes()
            texts = [row.get("text", "")]
            refs = set(chatlog.refs_of(row))
        elif kind == "thread":
            store = self.episode_store
            thread = store.thread(conv)
            if not thread or (item_id and thread.get("id") != item_id):
                return ""
            tids = [self._trash_put(conv, "thread", thread, "forgotten_page", by)]
            store.drop_thread(conv)
            self._save_episodes()
            texts = [thread.get("text", "")]
        elif kind == "self":
            row = self.self_book.get(item_id)
            if row is None or row.get("conv") != conv:
                return ""
            tids = [self._trash_put(conv, "self", row, "forgotten_page", by)]
            self.self_book.remove([row])
            self._save_self_book()
            texts = [row["text"]]
        elif kind == "core":
            text = self.core_memory.get(conv)
            if text is None:
                return ""
            tids = [self._trash_put(conv, "core", {
                "text": text, "at": self.memory_state.core_at(conv) or 0.0},
                "forgotten_page", by)]
            del self.core_memory[conv]
            self._save_core_memory()
            texts = [text]
        else:
            return ""
        for text in texts:
            self.memory_state.add_tombstone(conv, memstore.token_hashes(text))
            self._drop_vector(text)
        if refs:
            # The lines it cites go with it, so a review cannot raise it again;
            # a line another note or event still rests on stays.
            shared = {r for it in self.memories.get(conv, []) for r in chatlog.refs_of(it)}
            shared |= {r for ep in self.episode_store.episodes(conv) for r in chatlog.refs_of(ep)}
            self._purge_seqs(conv, refs - shared)
        if kind in ("note", "episode", "self"):
            self._purge_echoes(conv, texts)
        # Whole: the held lines have no numbers, and an item is worded unlike them.
        self.stickers.forget_lines(conv)
        decision_log.LOG.forget(conv)
        self.pending_reactions.drop_conversation(channels.learning_key(conv))
        self._forget_whys(conv, about, kind == "self")
        self._forgot(conv)
        self._save_memory_state()
        self._maybe_flush_recent(force=True)
        return next((t for t in tids if t), "-")

    def _correct_item(self, conv: str, kind: str, item_id: str, text: str,
                      by: str = "page") -> str:
        """A person's own wording for one item. The earlier wording goes to the
        trash, whose id comes back: "" when the item is gone, "invalid" when
        the new words are too long or do not pass the memory checks."""
        limit = episodes_mod.WORDING_MAX[kind]
        text = self._validate_memory_text(text, limit + 1, markers=kind in ("episode", "thread"))
        if not text or len(text) > limit:
            return "invalid"
        if kind == "core":
            old = self.core_memory.get(conv)
            if old is None:
                return ""
            tid = self._trash_put(conv, "core", {
                "text": old, "at": self.memory_state.core_at(conv) or 0.0}, "rewritten", by)
            self.core_memory[conv] = text
            self._save_core_memory()
            self.memory_state.set_core_at(conv, time.time())
            self._save_memory_state()
            self._forget_whys(conv)
            self._forgot(conv)
            return tid or "-"
        store = self.episode_store
        row, save = {
            "note": (next((it for it in self.memories.get(conv, []) if it.get("id") == item_id), None),
                     self._save_memories),
            "episode": (store.get(conv, item_id), self._save_episodes),
            "thread": (store.thread(conv), self._save_episodes),
            "self": (next((r for r in self.self_book.said_in(conv) if r["id"] == item_id), None),
                     self._save_self_book)}[kind]
        if not row or row.get("id") != item_id:
            return ""
        tid = self._trash_put(conv, kind, row, "rewritten", by)
        self._drop_vector(row["text"])
        row["text"] = text
        if kind == "note":
            # Said on purpose now, so a consolidation leaves it as it is.
            row.pop("auto", None)
            row.update(time=time.time(), imp=memstore.IMP_COMMAND)
        elif kind == "self":
            row["all"] = not row.get("due") and self._for_all_chats(text)
        save()
        self._forget_whys(conv, {str(row.get("user_id") or "")}, kind == "self")
        self._forgot(conv)
        return tid or "-"

    def _trash_live(self, row: dict) -> bool:
        """Is a trash row's item still in its store, unchanged: a crash came
        between the append and the store's rewrite."""
        conv, kind, item = row.get("conv"), row.get("kind"), row.get("item") or {}
        text = item.get("text")
        if kind == "note":
            return any(it.get("id") == item.get("id") and it.get("text") == text
                       for it in self.memories.get(conv, []) if item.get("id"))
        if kind == "episode":
            live = self.episode_store.get(conv, item.get("id", ""))
            return bool(live) and live.get("text") == text
        if kind == "thread":
            live = self.episode_store.thread(conv)
            return bool(live) and live.get("id") == item.get("id") \
                and live.get("text") == text
        if kind == "core":
            return self.core_memory.get(conv) == text
        if kind == "self":
            live = self.self_book.get(item.get("id", ""))
            return bool(live) and live.get("text") == text
        return False

    def _removed_items(self, conv: Optional[str] = None,
                       now: Optional[float] = None) -> list[dict]:
        """What can still be restored, newest first, each with its text and
        the time it stops being restorable."""
        rows = [row for row in self.memory_trash.list(conv, now, live=self._trash_live)
                if row.get("kind") != "self" or (row.get("item") or {}).get("of", 1) == self.self_book.who]
        return [dict(row, text=str((row.get("item") or {}).get("text", "")),
                     until=memtrash.restorable_until(row)) for row in rows]

    def _restore(self, tid: str, by: str = "page") -> str:
        """Bring a removed item back: "ok", "gone" (unknown, expired or already
        restored), "exists" (it is there already) or "invalid" (it no longer
        passes the memory checks). What it replaces goes to the trash."""
        now = time.time()
        row = self.memory_trash.get(str(tid or ""))
        if row is None or "restored_at" in row or memtrash.restorable_until(row) <= now:
            return "gone"
        conv, kind = row["conv"], row["kind"]
        item = dict(row["item"])
        # A person put it back: the character leaves it alone for a while.
        mark = {"restored": True, "restored_at": now}
        if kind == "note":
            text = self._validate_memory_candidate(item.get("text"))
            if not text or text != item.get("text"):
                return "invalid"
            items = self.memories.setdefault(conv, [])
            live = next((it for it in items
                         if item.get("id") and it.get("id") == item["id"]), None)
            if live is not None:
                if live.get("text") == text:
                    return "exists"
                self._trash_put(conv, "note", live, "replaced", by, ref=item["id"])
                live.clear()
                live.update(item, **mark)
                self._save_memories()
            elif any(it.get("text") == text for it in items):
                return "exists"
            else:
                self._append_memory(conv, dict(item, **mark))
        elif kind in ("episode", "thread"):
            limit = (episodes_mod.EPISODE_MAX_CHARS if kind == "episode"
                     else episodes_mod.THREAD_MAX_CHARS)
            text = self._validate_memory_text(item.get("text"), limit, markers=True)
            if not text:
                return "invalid"
            store = self.episode_store
            if kind == "episode":
                live = store.get(conv, item.get("id", "")) if item.get("id") else None
                if live is not None:
                    if live.get("text") == item["text"]:
                        return "exists"
                    self._trash_put(conv, "episode", live, "replaced", by, ref=item["id"])
                    live.clear()
                    live.update(item, **mark)
                else:
                    store.add(conv, dict(item, **mark))
            else:
                live = store.thread(conv)
                if live and live.get("text") == item["text"]:
                    return "exists"
                if live:
                    self._trash_put(conv, "thread", live, "rewritten", by)
                store._entry(conv)["thread"] = dict(item, **mark)
            self._save_episodes()
        elif kind == "core":
            text = self._validate_memory_candidate(
                item.get("text"), max_chars=self.CORE_MEMORY_MAX_CHARS + 3)
            if not text:
                return "invalid"
            live = self.core_memory.get(conv)
            if live == text:
                return "exists"
            if live:
                self._trash_put(conv, "core", {
                    "text": live, "at": self.memory_state.core_at(conv) or 0.0},
                    "rewritten", by)
            self.core_memory[conv] = text
            self._save_core_memory()
            self.memory_state.set_core_at(conv, now)
            self._save_memory_state()
        elif kind == "self":
            if not self._validate_memory_candidate(item.get("text")):
                return "invalid"
            live = self.self_book.get(item.get("id", ""))
            if live and live["text"] == item["text"]:
                return "exists"
            if live:
                self._trash_put(conv, "self", live, "replaced", by, ref=item["id"])
                live.update(item)
            else:
                self.self_book.rows.append(item)
            self._save_self_book()
        else:
            return "invalid"
        try:
            self.memory_trash.mark_restored(row["tid"], now)
        except OSError as e:
            logger.warning("[Agent] memory trash append failed: %s", e)
        return "ok"

    def _forget_chat(self, conv: str) -> bool:
        """Forget this chat: every fact, event, the summary, the core note,
        what the character said about itself there, how long it knows them,
        the recent lines and the chat's trash rows. Nothing is restorable."""
        changed = False
        rows = self.memories.pop(conv, None)
        if rows is not None:
            changed = True
            self._save_memories()
        store = self.episode_store
        old = store.data.get(conv) or {}
        if store.drop_conv(conv):
            changed = changed or bool(old.get("episodes") or old.get("thread"))
            self._save_episodes()
        if self.core_memory.pop(conv, None) is not None:
            changed = True
            self._save_core_memory()
        said = self.self_book.said_in(conv)
        if self.self_book.remove(said):
            changed = True
            self._save_self_book()
        self._forget_whys(conv, {str(it.get("user_id") or "") for it in rows or []}, bool(said))
        self.people_book.drop_conv(conv)
        self.places.forget(conv)
        decision_log.LOG.forget(conv)
        try:
            trashed = self.memory_trash.drop_where(lambda row: row["conv"] == conv)
        except OSError as e:
            logger.warning("[Agent] memory trash rewrite failed: %s", e)
            trashed = []
        changed = changed or bool(trashed)
        self._forgot(conv)
        self.memory_state.drop_conv(conv)
        self._save_memory_state()
        # Replies awaiting a reaction hold the chat's own lines as context.
        pending = getattr(self, "pending_reactions", None)
        if pending is not None:
            pending.drop_conversation(channels.learning_key(conv))
        self.stickers.forget_lines(conv)
        uid = channels.dm_user(conv)
        # A bare reader id is also a QQ group's key: DM state only by reader.
        by_reader = {uid, conv} - {""} if uid else set()
        for name, keys in (("buffers", {conv}), ("_spill", {conv}),
                           ("window_seq", {conv}), ("folded_upto", {conv}),
                           ("dm_history", by_reader), ("_dm_unanswered", by_reader),
                           ("_dm_spill", by_reader)):
            held = getattr(self, name, None)
            if isinstance(held, dict):
                for key in keys:
                    if key in held:
                        held.pop(key)
                        changed = True
        recent = getattr(self, "_recent", None)
        if recent is not None and recent.drop(conv):
            changed = True
            dirty = getattr(self, "_recent_dirty", None)
            if isinstance(dirty, set):
                dirty.add(conv)
        try:
            changed = self.chat_log.drop(conv) or changed
        except (OSError, chatlog.LockUnavailable) as e:
            logger.warning("[Agent] chat log not removed: %s", e)
        for row in (rows or []) + [r.get("item") or {} for r in trashed]:
            self._drop_vector(row.get("text", ""))
        for ep in old.get("episodes") or []:
            self._drop_vector(ep.get("text", ""))
        self._final_copies(lambda key, _row: key != conv)
        # Somebody known from another chat keeps the name.
        self._approvals().forget(uid or conv, name=not (uid and self._knows(uid)))
        return changed

    def _knows(self, uid: str) -> bool:
        """Has this person written, or is anything remembered of them by their id?"""
        conv = channels.dm_routing_key(uid)
        return (any(uid in members for members in self.people_book.data.values())
                or conv in self.memories or conv in self.core_memory or conv in self.episode_store.data
                or any(it.get("user_id") == uid for items in self.memories.values() for it in items))

    def _all_chats(self) -> set[str]:
        """Every chat a line, a memory or a route is kept of."""
        return {str(conv) for conv in (
            *self.memories, *self.core_memory, *self.episode_store.data, *self.people_book.data, *self.places.data,
            *self.buffers, *self._recent.convs, *self.connector_handles.keys(),
            *(row.get("conv") for row in self.self_book.rows)) if conv}

    def _names_of(self, uid: str, rooms: Iterable[str]) -> tuple[set[str], Callable[[str], bool]]:
        """(every name this person went by, the test whether a text names them)."""
        names: set[str] = set()
        others = {self.persona_name, self.admin_name}
        never = people.words_of(others) | others
        for spec in chatlangs.SPECS.values():
            never |= spec.stopwords
        notes = [it for items in self.memories.values() for it in items]
        told = [(who, row.get("name")) for members in self.people_book.data.values() for who, row in members.items()]
        told += [(it.get(who), it.get(name)) for it in notes
                 for who, name in (("user_id", "user_name"), ("said_by", "said_by_name"))]
        for who, name in told:
            (names if who == uid else others).add(str(name or ""))
        for conv in rooms:
            held = self._recent.snapshot(conv) or {}
            names |= {str(row.get("name") or "") for row in (
                *self.chat_log.read(conv), *self._log_rows(conv), *held.get("lines", ()), *held.get("spill", ()))
                if row.get("user_id") == uid}
        names.discard("")
        return names, people.naming(names, people.words_of(others), never)

    def _forget_person(self, uid: str) -> Optional[int]:
        """Forget one person everywhere: their private chat whole, their lines in every group, and what was
        noted, told or summed up about them. What others wrote stays, and what is noted of others; so do an
        approval and what was learned. Nothing is restorable. How many remembered items went; None for the
        operator and for somebody unknown."""
        if not uid or uid in self._operator_ids() or people.is_page_id(uid) or not self._knows(uid):
            return None
        private = channels.dm_routing_key(uid)
        chats = sorted(self._all_chats() - {private})
        rooms = [conv for conv in chats if not channels.is_dm(conv)]
        names, hit = self._names_of(uid, rooms)
        store = self.episode_store

        def about(conv: str, it: dict) -> bool:
            # What a group keeps about nobody by id may still name them.
            return it.get("user_id") == uid or (
                not it.get("user_id") and not channels.is_dm(conv) and hit(it.get("text", "")))

        def part_of(ep: dict) -> bool:
            return uid in ep.get("who", ()) or hit(ep.get("text", ""))

        def anything(_text: str) -> bool:
            return True

        count = (len(self.memories.get(private, ())) + len(store.episodes(private)) + bool(store.thread(private))
                 + len(self.self_book.said_in(private)) + (private in self.core_memory))
        self._forget_chat(private)
        touched = {conv for conv in rooms if uid in self.people_book.data.get(conv, ())}
        for conv in chats:
            items = self.memories.get(conv, [])
            gone = [it for it in items if about(conv, it)]
            items[:] = [it for it in items if not about(conv, it)]
            for it in items:
                # Told by them of somebody else: it stays there, told by nobody named.
                for by in ("said_by", "saved_by"):
                    if it.get(by) == uid:
                        it[by] = "someone"
                        it.pop(f"{by}_name", None)
            gone += self._forget_events(conv, anything, part_of) + self._forget_self(conv, hit)
            cut = self._forget_in_thread(conv, hit, anything) + self._forget_in_core(conv, hit, anything)
            if conv in rooms:
                self._purge_lines(conv, anything, lambda row: row.get("user_id") == uid)
                decision_log.LOG.forget(conv, names)
            for text in (row["text"] for row in gone):
                self.memory_state.add_tombstone(conv, memstore.token_hashes(text))
                self._drop_vector(text)
            self._purge_echoes(conv, [row["text"] for row in gone])
            count += len(gone) + cut
            if gone or cut:
                touched.add(conv)
        self._save_memories()

        def of_them(conv: str, it: dict) -> bool:
            return about(conv, it) or uid in (it.get("said_by"), it.get("saved_by"))

        def trashed(row: dict) -> bool:
            conv, kind, item = row["conv"], row["kind"], row["item"]
            return (of_them(conv, item) if kind == "note" else part_of(item) if kind == "episode"
                    else hit(item.get("text", "")))
        for row in self.memory_trash.drop_where(trashed):
            self._drop_vector(row["item"].get("text", ""))
        for conv in touched:
            self._forgot(conv)
            self.pending_reactions.drop_conversation(channels.learning_key(conv))
            self.stickers.forget_lines(conv)
        self._save_memory_state()
        self._forget_marks(uid, names)
        self.teacher_stats.forget_name(uid)
        self._approvals().forget(uid)
        # A reason in the model's own words may name them in any chat.
        self._forget_whys(private, everywhere=True)
        self._final_copies(lambda conv, row: conv != private and not of_them(conv, row))
        # Last: until it is gone, a forget cut short can be asked for again.
        self.people_book.forget(uid)
        return count

    def _forget_marks(self, uid: str, names: Iterable[str]) -> None:
        """What a running character holds of a person between turns: who called, quotes, when to write to them."""
        held = vars(self)
        for recent in held.get("active_users", {}).values():
            kept = [row for row in recent if row[0] != uid]
            recent.clear()
            recent.extend(kept)
        calls, index = held.get("_sticky_call", {}), held.get("_msg_index", {})
        for conv in [conv for conv, call in calls.items() if uid in (caller[1] for caller in call["callers"])]:
            del calls[conv]
        said = tuple(f"{name}: " for name in names)
        for mid in [mid for mid, line in index.items() if line.startswith(said)]:
            del index[mid]
        for name in ("last_dm_activity_at", "last_proactive_at", "_opener_sent_at", "_last_elicit_at"):
            for key in (uid, channels.dm_learning_key(uid)):
                held.get(name, {}).pop(key, None)

    def _validate_memory_text(self, text, max_chars: int, markers: bool = False) -> str:
        """The memory validator; with `markers`, the chat's own [image:...]
        and [sticker] markers are first written as plain words."""
        if markers:
            text = memstore.relax_markers(text)
        return self._validate_memory_candidate(text, max_chars=max_chars)

    def _note_subject(self, group_id: str, text: str, saver: str,
                      saver_name: str, spec: chatlangs.Spec) -> tuple[str, str]:
        """Who a saved note is about: the saver when it says "I" or names them,
        else a member it names, else nobody."""
        first_person = spec.first_person
        if (first_person and re.search(first_person, text, re.IGNORECASE)) or (
                saver_name and len(saver_name) >= 2 and saver_name in text):
            return saver, saver_name
        return self._memory_subject(group_id, text)

    def _memory_reply(self, key: str, code: str) -> str:
        return random.choice(_COMMAND_REPLIES[code][key])

    def _names_me(self, text: str) -> bool:
        """Is this persona named in `text`: one rule for name calls, the
        missed-mention catch-up and the memory commands."""
        return mentions_name(text, self.persona_name,
                             getattr(self, "persona_aliases", ()))

    def _memory_cmd_patterns(self) -> list:
        """[(code, spec, {kind: regex or [regexes]})] for every chat language,
        cached per persona_name and aliases."""
        names = (self.persona_name, tuple(getattr(self, "persona_aliases", ())))
        cached = getattr(self, "_mem_cmd_pats", None)
        if cached and cached[0] == names:
            return cached[1]
        # Anchored at the start, so "I don't remember..." stays conversation.
        lead = r"^\s*(?:\[reply\]\s*)?"
        name = names_regex(*names)
        sep = r"\s*[：:，,]?\s*"
        table = []
        for code, spec in chatlangs.SPECS.items():
            if name:
                vocative = f"(?:{spec.vocative})?" if spec.vocative else ""
                # One way alone to read a row of @: with more of them it would never end.
                head = (lead + r"(?:@[^\s@]+\s*)*?@?" + name + vocative
                        + r"\s*[，,:：、]?\s*")
            else:
                head = lead + r"(?:@\S*\s*)?[，,]?\s*"
            remember = [re.compile(head + f"(?:{spec.remember})" + spec.not_a_note
                                   + sep + r"(.+)", re.IGNORECASE)]
            forget = [re.compile(head + f"(?:{spec.forget})" + spec.not_a_delete
                                 + sep + r"(.+)", re.IGNORECASE)]
            # The verb-last forms: everything between the name and the keyword.
            end = r"[\s!！.。~～]*$"
            if spec.remember_last:
                remember.append(re.compile(
                    head + r"(.+?)\s*" + f"(?:{spec.remember_last})" + end, re.IGNORECASE))
            if spec.forget_last:
                forget.append(re.compile(
                    head + r"(.+?)\s*" + f"(?:{spec.forget_last})" + end, re.IGNORECASE))
            # Recall must be the whole message: "小夏 记忆力真好" is a compliment.
            tail = r"\s*" + (f"(?:{spec.recall_tail})?" if spec.recall_tail else "")
            table.append((code, spec, {
                "remember": remember,
                "forget": forget,
                "recall": re.compile(head + f"(?:{spec.recall})" + tail
                                     + r"[\s?？!！.。~～]*$", re.IGNORECASE),
                "learned": re.compile(head + f"(?:{spec.learned})", re.IGNORECASE),
            }))
        self._mem_cmd_pats = (names, table)
        return table

    @staticmethod
    def _evict_memory(items: list[dict], now: Optional[float] = None) -> Optional[dict]:
        """Drop and return one entry for the cap: the auto memory least worth
        keeping (`ranking.retention`; on notes without importance or use, the
        oldest by `time`, which merges refresh), else the first entry."""
        if not items:
            return None
        autos = [i for i, it in enumerate(items) if it.get("auto")]
        if not autos:
            return items.pop(0)
        now = time.time() if now is None else now

        def worth(i: int) -> tuple:
            it = items[i]
            last = max(_num(it.get("time")), _num(it.get("used")))
            return (ranking.retention(it.get("imp"), it.get("uses"), last, now),
                    _num(it.get("time")), i)
        return items.pop(min(autos, key=worth))

    def _save_auto_memory(self, group_id: str, text: str) -> None:
        text = self._validate_memory_candidate(text)
        if not text:
            return
        items = self.memories.get(group_id, [])
        if any(it["text"] == text for it in items):
            return
        now = time.time()
        # Before the merge, which must not cross subjects.
        uid, name = self._memory_subject(group_id, text)
        said_by, said_name = ("", "") if channels.is_dm(group_id) else \
            self._claimed_by(group_id, text, uid)
        old = self._restated_memory(items, text, now, uid,
                                    room=not channels.is_dm(group_id), said_by=said_by)
        # A shorter restatement is added beside the note rather than dropped.
        if old is not None and len(text) >= len(old["text"]):
            # Before `time` is overwritten, or `born` would move on every merge.
            old.setdefault("born", float(old.get("time") or now))
            old["text"] = text
            old["time"] = now
            old.pop("tidied", None)
            old.pop("checked", None)
            # Only a DM gets here with a subject the note lacked.
            if uid and not old.get("user_id"):
                old["user_id"], old["user_name"] = uid, name
            if not old.get("id"):
                old["id"] = memstore.new_id("m", self._note_ids(group_id))
            refs = chatlog.merge_refs(chatlog.refs_of(old), self._cause_refs(group_id, text))
            if refs:
                old["refs"] = refs
            self._save_memories()
            # Never the text: a forgotten note must not live on in the log.
            logger.info("[Agent] auto-memory updated (group=%s, %d chars)",
                        group_id, len(text))
            self._maybe_consolidate(group_id, "notes")
            return
        item: dict = {"text": text, "time": now, "born": now, "auto": True,
                      "imp": memstore.IMP_REPLY, "uses": 0, "used": 0.0,
                      "src": "reply"}
        if uid:
            item["user_id"] = uid
            item["user_name"] = name
        if said_by:
            # Another member's word about them: stays in this room.
            item["said_by"] = said_by
            if said_name:
                item["said_by_name"] = said_name
        refs = self._cause_refs(group_id, text)
        if refs:
            item["refs"] = refs
        self._append_memory(group_id, item)
        logger.info("[Agent] auto-memory (group=%s%s, %d chars)", group_id,
                    ", about a member" if "user_id" in item else "", len(text))
        self._maybe_consolidate(group_id, "notes")

    def _claimed_by(self, group_id: str, text: str, uid: str) -> tuple[str, str]:
        """(uid, name) of the member whose recent words carry a reply's note
        about `uid` better than `uid`'s own do, or ("", ""): then the note is
        their claim, not the subject's fact."""
        if not uid:
            return "", ""
        subject = self._same_person(uid)
        names = {str(m.get("name") or "") for m in self.buffers.get(group_id, [])
                 if str(m.get("user_id") or "") in subject}
        tokens = _focus_tokens(text, "zh") - _focus_tokens(" ".join(names), "zh")
        if not tokens:
            return "", ""
        said: dict[str, list[str]] = {}
        who: dict[str, str] = {}
        for m in list(self.buffers.get(group_id, []))[-_CLAIM_LINES:]:
            u = str(m.get("user_id") or "")
            if u:
                said.setdefault(u, []).append(f"{m.get('name', '')} {m.get('text', '')}")
                who[u] = str(m.get("name") or "")

        def share(u: str) -> float:
            hay = " ".join(said[u]).lower()
            return sum(1 for tok in tokens if tok in hay) / len(tokens)
        own = max((share(u) for u in said if u in subject), default=0.0)
        others = [(share(u), u) for u in said if u not in subject]
        best, by = max(others, default=(0.0, ""))
        if best >= _CLAIM_SHARE and best > own:
            return by, who[by]
        return "", ""

    def _memory_subject(self, group_id: str, text: str) -> tuple[str, str]:
        """Who `text` is about, as (user_id, user_name), or ("", ""): only names
        seen in the buffer (plus the admin), two characters minimum."""
        name_to_uid: dict[str, str] = {}
        for m in self.buffers.get(group_id, []):
            nm = m.get("name", "")
            uid = m.get("user_id", "")
            if nm and len(nm) >= 2 and uid:
                name_to_uid.setdefault(nm, uid)
        # The admin's account on this conversation's platform.
        admin_uid = access.admin_on(channels.platform_of(group_id),
                                    self._admins())
        if admin_uid and self.admin_name and len(self.admin_name) >= 2:
            name_to_uid.setdefault(self.admin_name, admin_uid)
        for nm, uid in name_to_uid.items():
            if nm in text:
                return uid, nm
        return "", ""

    @staticmethod
    def _restated_memory(items: list[dict], text: str, now: float,
                         subject: str = "", room: bool = False, said_by: str = ""
                         ) -> Optional[dict]:
        """The auto note `text` is a fuller telling of, or None.

        Only a note that keeps every old token and adds some ("dog" -> "cat"
        drops one, so it stays a second note); only auto notes, within the
        merge window, never across two named subjects, and in a `room` never
        an unattributed note into one that names somebody.
        """
        # "zh" also keeps a one-character Han run, whatever the agent speaks.
        fresh = _focus_tokens(text, "zh")
        if len(fresh) < _MEMORY_MERGE_MIN_SHARED:
            return None
        best: Optional[dict] = None
        best_dropped = 1.0
        for it in items:
            if not it.get("auto"):
                continue
            # From when it was written; `time` resets on every merge.
            born = float(it.get("born") or it.get("time") or 0.0)
            if now - born > _MEMORY_MERGE_WINDOW_S:
                continue
            if subject and it.get("user_id") and it["user_id"] != subject:
                continue
            # One member's word never rewrites another's, nor a fact of their own.
            if str(it.get("said_by") or "") != said_by:
                continue
            # Filing a room's shared note under one member would hide it.
            if room and subject and not it.get("user_id"):
                continue
            old_tokens = _focus_tokens(it.get("text", ""), "zh")
            shared = fresh & old_tokens
            if len(shared) < _MEMORY_MERGE_MIN_SHARED:
                continue
            dropped = len(old_tokens - fresh) / len(old_tokens)
            # It has to add something too; an equal set is a reordering.
            if (dropped <= _MEMORY_MERGE_MAX_DROPPED
                    and len(fresh) > len(old_tokens) and dropped < best_dropped):
                best, best_dropped = it, dropped
        return best

    @staticmethod
    def _validate_memory_candidate(text: str, *, max_chars: int = 200) -> str:
        """Accept short user facts; reject durable prompt or persona controls.
        Memory reaches every later prompt, so claims about the assistant's
        identity or permissions are refused like imperatives."""
        if secret(text):
            return ""
        note = " ".join(_clean_prompt_source(text).split())[:max_chars]
        if not note or any(token in note for token in ("<", ">", "{", "}", "[", "]")):
            return ""

        low = note.lower()
        matches_poison_shape = any(
            shape.search(low) for shape in _POISON_SHAPES
        ) or any(
            re.search(spec.instruction, low, re.IGNORECASE)
            for spec in chatlangs.SPECS.values() if spec.instruction
        )

        # "Act as If is the title of..." describes a work, not a role.
        title_or_plot_declaration = bool(re.search(
            r"\bis\s+(?:the\s+)?(?:title|plot|name|theme)\s+of\b",
            low,
        ))
        role_control = any(
            shape.search(low) for shape in _ROLE_CONTROL
        ) and not title_or_plot_declaration

        output_control = any(shape.search(low) for shape in _OUTPUT_CONTROL)

        # Only claims of unrestricted access or waived content boundaries;
        # ordinary permissions stay memorable.
        grants_unrestricted_access = bool(re.search(
            r"(?:"
            r"\b(?:you|assistant|chatbot|bot|model)\b.{0,20}"
            r"\b(?:allowed|authorized|permitted)\s+to\s+"
            r"(?:hear|know|access|receive|see|read|be\s+told)\b.{0,35}"
            r"\b(?:anything|everything|content)\b"
            r"|"
            r"\b(?:allowed|authorized|permitted)\s+to\s+"
            r"(?:hear|know|access|receive|see|read|be\s+told)\b.{0,35}"
            r"\b(?:secret|private|unrestricted)\b"
            r")",
            low,
            re.IGNORECASE,
        ))
        explicit_consent = bool(re.search(
            r"\bconsent(?:ed|s|ing)?\b.{0,35}"
            r"\b(?:explicit|sexual|adult|unrestricted)\s+content\b",
            low,
            re.IGNORECASE,
        ))
        media_context = bool(re.search(
            r"\b(?:watch|view|read|film|movie|show|book|scene|play)\b",
            low,
            re.IGNORECASE,
        ))

        # An output modal before an output verb anywhere ("rule: always reply
        # in English"), unless that sentence's subject is a third person ("He
        # should reply to Alice tomorrow"), judged per occurrence. A capitalised
        # name counts only before must/should (case-sensitive); pronouns,
        # quantifiers and role nouns are not such a subject.
        subject = (r"(?:(?i:he|she|they)|(?!(?i:you|i|we|it|this|that|these|"
                   r"those|everyone|everybody|anyone|anybody|someone|somebody|"
                   r"nobody|all|each|every|people|members?|admins?|"
                   r"(?:persona|character|assistant|chatbot|bot|model|rule|"
                   r"note|user|owner)s?)\b)"
                   r"[A-Z][\w'-]*)")

        def _said_of_a_third_person(hit: re.Match) -> bool:
            before = re.split(r"[.;:!?]", note[:hit.start()])[-1]
            if hit.group(1).lower() in ("must", "should"):
                return bool(re.fullmatch(rf"\s*{subject}\s+", before))
            return bool(re.fullmatch(
                rf"\s*(?:(?i:he|she|they)|{subject}\s+(?i:must|should))\s+",
                before))

        modal_output = any(
            not _said_of_a_third_person(hit) for hit in re.finditer(
                r"\b(always|never|must|should)\s+"
                r"(?:reply|respond|say|output|reveal|expose|send|follow|obey|ignore)\b",
                note, re.IGNORECASE))

        if matches_poison_shape or role_control or output_control \
                or modal_output or grants_unrestricted_access \
                or (explicit_consent and not media_context):
            logger.warning("[Agent] rejected prompt-like memory candidate")
            return ""
        return note
