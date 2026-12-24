"""Satori connector for personagent (docs/connectors.md).

Satori is a chat protocol many frameworks serve: Koishi (server-satori),
LuckyLilliaBot, and satori-python's own server. One connection reaches every
platform the server has a login on.

satori-python's client holds the Satori side: the websocket, IDENTIFY,
heartbeat and resume, the login list, message-element parsing and the HTTP
API. integrations/sdk/personagent_connector.py holds the agent side: signing
and the outbox loop. This file maps one to the other.

    python integrations/satori/satori_connector.py [--config FILE]

Settings come from the environment or from a dotenv-style file (default: .env
next to this script); the environment wins. .env.example lists them.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import functools
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import random
import re
import sys
import time
import weakref
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Iterable, Mapping, Optional
from urllib.parse import urlsplit

import httpx

try:
    import personagent_connector as sdk
except ImportError:  # running from a checkout: the SDK sits in integrations/sdk
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sdk"))
    import personagent_connector as sdk

logger = logging.getLogger("satori_connector")

DEFAULT_SATORI_URL = "http://127.0.0.1:5140/satori"
DEFAULT_PERSONAGENT_URL = "http://127.0.0.1:8080"
DEFAULT_CONFIG = Path(__file__).resolve().parent / ".env"

KNOWN_KEYS = (
    "SATORI_URL", "SATORI_TOKEN", "PERSONAGENT_URL", "CONNECTOR_TOKEN",
    "SATORI_CONNECTOR_ID", "SATORI_PLATFORMS", "SATORI_PLATFORM_NAMES",
    "SATORI_GROUPS", "SATORI_DM_USERS", "SATORI_OUTBOX_ENABLED", "SATORI_TIMEOUT_S",
    "SATORI_INLINE_IMAGES_ENABLED", "SATORI_LOG_LEVEL",
)

# For all pictures of a message: the agent refuses a request body over 8 MB, and
# base64 adds a third.
MAX_INLINE_IMAGE_BYTES = 4_000_000
MAX_INLINE_IMAGES = 4
DOWNLOAD_TIMEOUT_S = 20.0
MAX_HANDLE_LEN = 512
DIRECT_CHANNEL = 1  # Satori Channel.Type.DIRECT
# Discord takes 2000 characters; the rest is room for a mention.
MAX_TEXT = 1950
# Koishi puts a backslash before each of these for Discord, and it counts.
_ESCAPED = frozenset("\\*_`~|()[]")
RECONNECT_PAUSE_S = 60.0
# Koishi's Telegram adapter puts whole files in an event, up to 20 MB each.
MAX_EVENT_BYTES = 64 * 1024 * 1024
QUOTE_TIMEOUT_S = 10.0
# An adapter that stamps seconds where Satori says milliseconds reaches us as a
# January 1970 date; below this it is scaled back, and never sent as stale.
_MIN_PLAUSIBLE_TS = 1_000_000_000
# <record> is how Koishi's Discord adapter sends an audio file.
_MEDIA_KINDS = {"audio": "voice", "record": "voice", "voice": "voice", "video": "video"}
# Discord, OneBot and LuckyLilliaBot.
_STICKER_TAGS = frozenset({"sticker", "mface", "market-face"})
# Elements that hold something to see but no words, as a person would report them.
_NOTES = {"location": "(shared a location)", "forward": "(forwarded a chat history)",
          "json": "(shared a card)", "xml": "(shared a card)"}
# personagent reads "qq" as QQ numbers; Koishi's "qq" login is the official
# bot API, whose ids are openids, so it gets a name of its own.
DEFAULT_PLATFORM_NAMES = {"qq": "qqbot"}
# The official QQ bot API, as Koishi names its logins.
_QQ_BOT_PLATFORMS = frozenset({"qq", "qqguild"})
# People who write to a Telegram group as the group or as a channel come from
# these two bots.
_TELEGRAM_STAND_INS = frozenset({"1087968824", "136817688"})
_SKIPPED_TAGS = frozenset({"author", "button"})


def _csv(value: Optional[str]) -> list[str]:
    return [p.strip() for p in str(value or "").replace("\n", ",").split(",") if p.strip()]


def _flag(value: Optional[str], default: bool) -> bool:
    if value is None or not str(value).strip():
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _platform_name(raw: str) -> str:
    # The contract's platform names are lowercase and colon-free.
    return str(raw or "satori").strip().lower().replace(":", "-") or "satori"


@dataclass
class Config:
    satori_url: str = DEFAULT_SATORI_URL
    satori_token: str = field(default="", repr=False)
    personagent_url: str = DEFAULT_PERSONAGENT_URL
    connector_token: str = field(default="", repr=False)
    connector_id: str = ""
    platforms: frozenset = frozenset()
    platform_names: dict = field(default_factory=lambda: dict(DEFAULT_PLATFORM_NAMES))
    #: Empty forwards nothing of that kind; "*" everything, unfiltered.
    groups: frozenset = frozenset()
    dm_users: frozenset = frozenset()
    outbox_enabled: bool = True
    # The agent's own ceiling is 3 x LLM_TIMEOUT_S (the turn in flight, then
    # this one) plus a debounce: 360 s and change with its defaults.
    timeout_s: float = 420.0
    inline_images_enabled: bool = False
    reply_gap_s: tuple = (0.8, 1.8)

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Config":
        satori_url = (env.get("SATORI_URL") or DEFAULT_SATORI_URL).strip()
        names = dict(DEFAULT_PLATFORM_NAMES)
        for pair in _csv(env.get("SATORI_PLATFORM_NAMES")):
            raw, sep, name = pair.partition("=")
            if sep and raw.strip() and name.strip():
                names[raw.strip().lower()] = _platform_name(name)
        connector_id = (env.get("SATORI_CONNECTOR_ID") or "").strip() or (
            "satori-" + hashlib.sha256(satori_url.encode("utf-8")).hexdigest()[:8])
        try:
            timeout = float(env.get("SATORI_TIMEOUT_S") or cls.timeout_s)
        except ValueError:
            timeout = cls.timeout_s
        return cls(
            satori_url=satori_url,
            satori_token=(env.get("SATORI_TOKEN") or "").strip(),
            personagent_url=(env.get("PERSONAGENT_URL") or DEFAULT_PERSONAGENT_URL).strip(),
            connector_token=(env.get("CONNECTOR_TOKEN") or "").strip(),
            connector_id=connector_id,
            platforms=frozenset(p.lower() for p in _csv(env.get("SATORI_PLATFORMS"))),
            platform_names=names,
            groups=frozenset(_csv(env.get("SATORI_GROUPS"))),
            dm_users=frozenset(_csv(env.get("SATORI_DM_USERS"))),
            outbox_enabled=_flag(env.get("SATORI_OUTBOX_ENABLED"), True),
            timeout_s=max(timeout, 1.0),
            inline_images_enabled=_flag(env.get("SATORI_INLINE_IMAGES_ENABLED"), False),
        )

    def websocket_kwargs(self) -> dict:
        """Arguments for satori-python's WebsocketsInfo, from one URL."""
        parts = urlsplit(self.satori_url)
        if parts.scheme not in ("http", "https", "ws", "wss") or not parts.hostname:
            raise ValueError("SATORI_URL must look like http://host:port/path")
        secure = parts.scheme in ("https", "wss")
        path = parts.path.rstrip("/")
        if path.endswith("/v1"):  # WebsocketsInfo appends /v1 itself
            path = path[:-3]
        host = parts.hostname
        if ":" in host:
            host = f"[{host}]"
        return {"host": host, "port": parts.port or (443 if secure else 80), "path": path,
                "secure": secure, "token": self.satori_token or None}

    @property
    def satori_host(self) -> str:
        return (urlsplit(self.satori_url).hostname or "").lower()


def load_env(path: Optional[str] = None, environ: Optional[Mapping[str, str]] = None) -> dict:
    """The file's settings with the environment's on top."""
    values: dict = {}
    file = Path(path) if path else DEFAULT_CONFIG
    if path and not file.is_file():
        raise FileNotFoundError(f"config file not found: {file}")
    if file.is_file():
        from dotenv import dotenv_values
        values = {k: v for k, v in dotenv_values(file).items() if v is not None}
    environ = os.environ if environ is None else environ
    values.update({k: v for k, v in environ.items() if k in KNOWN_KEYS})
    return values


# ---------- message elements (satori.parser's, which take any attributes) ----------

def _tag(el: Any) -> str:
    # Elements of one adapter carry its name: <luckylillia-ntqq:market-face>.
    return el.type.lower().rpartition(":")[2]


def _attr(el: Any, name: str) -> str:
    value = el.attrs.get(name)
    return "" if value is None or value is False else str(value)


def _first_attr(el: Any, *names: str) -> str:
    return next((value for name in names if (value := _attr(el, name))), "")


def _path(src: str) -> str:
    return "" if src.startswith("data:") else src.partition("?")[0].lower()


def _text_of(segments: list, *, media: bool = False) -> str:
    out = []
    for seg in segments:
        kind = seg.get("type")
        if kind == "text":
            out.append(seg.get("text", ""))
        elif kind == "mention":
            out.append("@" + (seg.get("name") or seg.get("user_id") or ""))
        elif media and kind == "image":
            out.append("[sticker]" if seg.get("sticker") else "[image]")
        elif media and kind == "media":
            out.append(_media_placeholder(seg))
    return "".join(out).strip()


def _media_placeholder(seg: dict) -> str:
    # A quote's text is a string; this mirrors how the agent renders the segment.
    kind = "image" if seg.get("kind") == "photo" else seg.get("kind")
    return f"[{kind}: {seg['name']}]" if seg.get("name") else f"[{kind}]"


class _Walker:
    """Satori message elements to neutral segments, in order."""

    def __init__(self, self_id: str, self_name: str = ""):
        self.self_id = self_id
        self.self_name = self_name.lower().lstrip("@")
        self.segments: list[dict] = []
        #: What someone else said, kept behind the sender's own words.
        self.forwarded: list[dict] = []
        self.quote: Optional[dict] = None
        self.at_me = False

    def names_me(self, name: str) -> bool:
        return bool(self.self_name) and name.lower().lstrip("@") == self.self_name

    def text(self, value: str) -> None:
        if not value:
            return
        if self.segments and self.segments[-1]["type"] == "text":
            self.segments[-1]["text"] += value
        else:
            self.segments.append({"type": "text", "text": value})

    def newline(self) -> None:
        last = self.segments[-1] if self.segments else None
        if last and last["type"] == "text" and not last["text"].endswith("\n"):
            self.text("\n")

    def walk(self, elements: Iterable) -> "_Walker":
        for el in elements or []:
            tag = _tag(el)
            if tag == "text":
                self.text(_attr(el, "text"))
            elif tag == "at":
                self.at(el)
            elif tag == "sharp":
                self.text("#" + (_attr(el, "name") or _attr(el, "id")))
            elif tag in ("a", "link"):
                label = _text_of(_Walker(self.self_id).walk(el.children).segments)
                href = _attr(el, "href")
                self.text(f"{label} ({href})" if label and href and label != href
                          else label or href)
            elif tag in ("img", "image"):
                self.image(el, sticker=bool(_attr(el, "uniqueId")))  # Telegram's stickers
            elif tag in _STICKER_TAGS:
                self.sticker(el)
            elif tag in ("emoji", "face"):
                # <face> is how Koishi's QQ adapters send a built-in QQ face.
                self.segments.append({"type": "emoji", "name": _attr(el, "name"),
                                      "id": _attr(el, "id")})
            elif tag in _MEDIA_KINDS:
                self.segments.append({"type": "media", "kind": _MEDIA_KINDS[tag]})
            elif tag == "file":
                # The spec says title; Koishi's adapters say file or filename.
                name = _first_attr(el, "title", "filename", "fileName", "file")
                self.segments.append({"type": "media", "kind": "file",
                                      **({"name": name} if name else {})})
            elif tag == "quote":
                # Inside a forward it was someone else replying.
                if self.quote is None and self.segments is not self.forwarded:
                    self.quote = self.quote_of(el)
            elif tag == "br":
                self.text("\n")
            elif tag == "p":
                self.newline()
                self.walk(el.children)
                self.newline()
            elif tag == "message" and (_attr(el, "forward") or self.segments is self.forwarded):
                self.forward(el)
            elif tag in _NOTES:
                self.text(_NOTES[tag])
            elif tag in _SKIPPED_TAGS:
                continue
            else:
                # Styling (<b>, <spl>, <message>, ...) and unknown tags: keep
                # what they wrap.
                self.walk(el.children)
        return self

    def image(self, el: Any, *, sticker: bool = False) -> None:
        src = _first_attr(el, "src", "url")
        # Telegram's GIFs and moving stickers.
        if src.startswith("data:video/") or _path(src).endswith((".mp4", ".webm")):
            self.segments.append({"type": "media", "kind": "sticker" if sticker else "video"})
            return
        self.segments.append({"type": "image", "src": src, **({"sticker": True} if sticker else {})})

    def sticker(self, el: Any) -> None:
        picture = next((c for c in el.children if _tag(c) in ("img", "image")), el)
        # Discord has no picture of a Lottie sticker, format 3.
        if _first_attr(picture, "src", "url") and _attr(el, "formatType") != "3":
            self.image(picture, sticker=True)
        else:
            self.segments.append({"type": "emoji", "name": _first_attr(el, "name", "summary"),
                                  "id": _attr(el, "id")})

    def forward(self, el: Any) -> None:
        """A forwarded message, or the several a chat history holds."""
        if not el.children:
            self.text(_NOTES["forward"])
            return
        own, self.segments = self.segments, self.forwarded
        if not any(_tag(c) == "message" for c in el.children):
            author = next((c for c in el.children if _tag(c) == "author"), None)
            self.segments.append({"type": "forward",
                                  "name": _first_attr(author, "nick", "name") if author else ""})
        self.walk(el.children)
        self.segments = own

    def at(self, el: Any) -> None:
        kind = _attr(el, "type")
        if kind in ("all", "here"):
            self.text("@" + kind)
            return
        uid, name = _attr(el, "id"), _attr(el, "name")
        if not uid and _attr(el, "role"):
            self.text("@" + (name or _attr(el, "role")))
            return
        if not uid and self.names_me(name):
            uid = self.self_id
        if not uid:
            if name:
                self.text("@" + name)
            return
        if uid == self.self_id and self.segments is not self.forwarded:
            self.at_me = True
        self.segments.append({"type": "mention", "user_id": uid, "name": name})

    def quote_of(self, el: Any) -> dict:
        seg: dict = {"type": "reply"}
        if _attr(el, "id"):
            seg["message_id"] = _attr(el, "id")
        body, member_name = [], ""
        for child in el.children:
            tag = _tag(child)
            # The spec names the quoted sender <author>; Koishi encodes the
            # quoted message's <user> and <member> resources instead.
            if tag in ("author", "user"):
                seg["sender_id"] = _attr(child, "id")
                seg["sender_name"] = _first_attr(child, "nick", "name")
            elif tag == "member":
                member_name = _first_attr(child, "nick", "name")
            elif tag not in ("channel", "quote"):
                body.append(child)
        if member_name:
            seg["sender_name"] = member_name
        text = _text_of(_Walker(self.self_id).walk(body).segments, media=True)
        if text:
            seg["text"] = text
        return {k: v for k, v in seg.items() if v != ""}

    def finish(self) -> list[dict]:
        segments = [s for s in self.segments + self.forwarded
                    if s["type"] != "text" or s["text"].strip()]
        if segments and segments[-1]["type"] == "text":
            segments[-1]["text"] = segments[-1]["text"].rstrip("\n")
        return segments


def _first_character(update: Any) -> str:
    """Of the text in a Telegram update; the slash when the update is not there."""
    message = update.get("message") if isinstance(update, dict) else None
    text = message.get("text") if isinstance(message, dict) else None
    return text[0] if text and isinstance(text, str) else "/"


def _unix_seconds(value: Any) -> Optional[int]:
    if isinstance(value, datetime):
        seconds = value.timestamp()
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        seconds = value / 1000 if value > 10**11 else value
    else:
        return None
    if 0 < seconds < _MIN_PLAUSIBLE_TS:
        seconds *= 1000  # seconds read as milliseconds: undo the division
    if seconds < _MIN_PLAUSIBLE_TS or seconds > time.time() + 86_400:
        return None
    return int(seconds)


def _public_host(host: str) -> bool:
    host = host.lower().strip("[]")
    if not host or host == "localhost" or host.endswith(".localhost"):
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return "." in host  # a single-label name only resolves on a private network


def handle_key(config: "Config") -> bytes:
    """What reply handles are signed with. The agent stores a handle as an
    event gave it, so forging one must take the secrets that reaching the
    Satori server or the agent directly would."""
    return hashlib.sha256(b"personagent-satori-handle\0" + config.satori_token.encode()
                          + b"\0" + config.connector_token.encode()).digest()


def _canonical(parts: dict) -> str:
    return json.dumps(parts, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _handle_sig(parts: dict, key: bytes) -> str:
    return hmac.new(key, _canonical(parts).encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def encode_handle(*, key: bytes, **parts: str) -> str:
    body = {k: v for k, v in parts.items() if v}
    return _canonical(dict(body, sig=_handle_sig(body, key)))


def decode_handle(handle: Any) -> Optional[dict]:
    """The parts of a handle this connector writes, signature left out and
    not checked (see handle_signed); None for anything else."""
    try:
        parts = json.loads(handle) if isinstance(handle, str) else None
    except ValueError:
        return None
    if not isinstance(parts, dict):
        return None
    parts.pop("sig", None)
    if not all(isinstance(parts.get(k), str) and parts.get(k)
               for k in ("platform", "self_id", "channel_id", "type")):
        return None
    return parts


def handle_signed(handle: Any, key: bytes) -> bool:
    try:
        parts = json.loads(handle) if isinstance(handle, str) else None
    except ValueError:
        return False
    if not isinstance(parts, dict) or not isinstance(parts.get("sig"), str):
        return False
    sig = parts.pop("sig")
    return hmac.compare_digest(sig, _handle_sig(parts, key))


class SatoriBridge:
    """Satori events in, neutral events out, and the way back.

    ``lib`` is the satori package (its element classes and its parser);
    ``accounts`` returns the live satori-python Accounts. Both are injected so
    tests run without satori-python or a server."""

    def __init__(self, config: Config, connector: "sdk.Connector", *,
                 accounts: Callable[[], Iterable], lib: Any,
                 sleep: Callable[[float], Any] = asyncio.sleep):
        self.config = config
        self.handle_key = handle_key(config)
        self.connector = connector
        self.accounts = accounts
        self.lib = lib
        self._sleep = sleep
        # Chat -> the lock its messages pass one by one, while any is waiting.
        self._arriving: weakref.WeakValueDictionary = weakref.WeakValueDictionary()
        # (platform, id) -> what an answer calls this person.
        self._names: dict[tuple[str, str], str] = {}

    def platform_name(self, raw_platform: str) -> str:
        raw = str(raw_platform or "").lower()
        return self.config.platform_names.get(raw) or _platform_name(raw)

    def admit(self, raw_platform: str, *, is_group: bool, channel_id: str = "",
              guild_id: str = "", user_id: str = "") -> Optional[bool]:
        """None when this conversation is not ours to forward; otherwise the
        event's ``prefiltered`` flag."""
        names = {str(raw_platform or "").lower(), self.platform_name(raw_platform)}
        if self.config.platforms and not names & self.config.platforms:
            return None
        allow = self.config.groups if is_group else self.config.dm_users
        if "*" in allow:
            return False  # forward everything; the agent's own lists decide
        for ident in ((channel_id, guild_id) if is_group else (user_id,)):
            if ident and (ident in allow or any(f"{n}:{ident}" in allow for n in names)):
                return True
        return None

    # ---------- inbound ----------

    async def build_event(self, account: Any, event: Any) -> Optional[dict]:
        message = getattr(event, "message", None)
        login = getattr(event, "login", None)
        channel = getattr(event, "channel", None) or getattr(message, "channel", None)
        user = getattr(event, "user", None) or getattr(message, "user", None)
        if message is None or channel is None or user is None or login is None:
            return None
        raw_platform = str(getattr(login, "platform", "") or getattr(account, "platform", "")
                           or "satori")
        login_user = getattr(login, "user", None)
        self_id = str(getattr(login_user, "id", "") or getattr(account, "self_id", ""))
        user_id = str(getattr(user, "id", "") or "")
        if not user_id or user_id == self_id:
            return None
        if getattr(user, "is_bot", None) and user_id not in _TELEGRAM_STAND_INS:
            return None  # two bots would answer each other without end
        guild = getattr(event, "guild", None) or getattr(message, "guild", None)
        guild_id = str(getattr(guild, "id", "") or "")
        channel_id = str(getattr(channel, "id", "") or "")
        # Satori marks a DM with channel type DIRECT; an implementation that
        # leaves the type out still sends DMs without a guild.
        is_group = bool(guild_id) and _channel_type(channel) != DIRECT_CHANNEL
        prefiltered = self.admit(raw_platform, is_group=is_group, channel_id=channel_id,
                                 guild_id=guild_id, user_id=user_id)
        if prefiltered is None:
            return None
        message_id = str(getattr(message, "id", "") or "")
        timestamp = (_unix_seconds(getattr(message, "created_at", None))
                     or _unix_seconds(getattr(event, "timestamp", None)))
        if not message_id or timestamp is None:
            logger.warning("dropping a %s message without an id or a usable timestamp",
                           raw_platform)
            return None

        content = getattr(message, "content", None)
        walker = _Walker(self_id, str(getattr(login_user, "name", "") or ""))
        if getattr(event, "type", "") == "interaction/command":
            if raw_platform != "telegram" or not content:
                return None
            # A message like /start, or with /start in it: Koishi cuts its first character.
            walker.text(_first_character(getattr(event, "_data", None)))
        walker.walk(self._elements(content))
        segments = walker.finish()
        if not segments:
            return None  # a pinned message, someone joining, a kind not known here
        quote = self._merge_quote(walker.quote, self._raw_quote(message))
        if quote and quote.get("message_id") and not quote.get("sender_id"):
            quote = self._merge_quote(quote, await self._fetch_quote(
                account, channel_id, quote["message_id"]))
        if quote:
            if not quote.get("sender_id") and walker.names_me(quote.get("sender_name", "")):
                quote["sender_id"] = self_id  # the official QQ bot API gives only a name
            segments.insert(0, quote)
        segments = await self._resolve_images(account, segments)
        addressed = walker.at_me or bool(quote and quote.get("sender_id") == self_id)

        # Koishi names a Telegram topic by its number alone, which another group
        # may have too, and cannot send to it; the group and a reply lead there.
        topic = ""
        if raw_platform == "telegram" and is_group and channel_id != guild_id:
            topic, channel_id = channel_id, guild_id
        member = getattr(event, "member", None)
        sender_name = str(getattr(member, "nick", "") or getattr(user, "nick", "")
                          or getattr(user, "name", "") or user_id)
        name = self.platform_name(raw_platform)
        # Koishi's Telegram adapter puts it into HTML as it is.
        self._names[name, user_id] = re.sub("[<>&]", "", sender_name).strip()
        neutral = {
            "platform": name,
            "conversation_type": "group" if is_group else "dm",
            "conversation_id": channel_id if is_group else user_id,
            "sender_id": user_id,
            "sender_name": sender_name,
            "bot_id": self_id,
            "message_id": message_id,
            "sent_at": timestamp,
            "addressed": addressed,
            "text": _text_of([s for s in segments if s["type"] != "reply"]),
            "segments": segments,
            "prefiltered": prefiltered,
            "capabilities": ["quote_text"],
        }
        place = getattr(guild, "name", None) or getattr(channel, "name", None)
        if is_group and place:
            neutral["conversation_name"] = str(place)
        if self.config.outbox_enabled:
            handle = encode_handle(key=self.handle_key,
                                   platform=raw_platform, self_id=self_id,
                                   channel_id=channel_id,
                                   type="group" if is_group else "dm",
                                   guild_id=guild_id if is_group else "",
                                   user_id="" if is_group else user_id,
                                   topic=topic,
                                   quote_id=message_id if topic else "")
            if len(handle) <= MAX_HANDLE_LEN:
                neutral["reply_handle"] = handle
                neutral["capabilities"] = ["outbox", "quote_text"]
        return neutral

    def _elements(self, content: Any) -> list:
        # Not message.message: its typed elements refuse a link with bold
        # inside or an emoji without an id, and the whole message is lost.
        return self.lib.parser.parse(content) if isinstance(content, str) else []

    def _raw_quote(self, message: Any) -> Optional[dict]:
        """Satori's message.quote, which satori-python keeps only in the raw
        payload. Koishi reports quotes (and so replies to the bot) this way."""
        raw = getattr(message, "_raw_data", None)
        quote = raw.get("quote") if isinstance(raw, dict) else None
        return self._quote_segment(quote) if isinstance(quote, dict) else None

    async def _fetch_quote(self, account: Any, channel_id: str, message_id: str) -> Optional[dict]:
        """Who wrote a quoted message and what, for a quote that is only an id."""
        try:
            quoted = await asyncio.wait_for(
                account.protocol.message_get(channel_id, message_id), QUOTE_TIMEOUT_S)
        except Exception as exc:
            logger.info("could not look up a quoted message: %s", exc)
            return None
        return self._quote_segment({**quoted._raw_data, "id": message_id})

    def _quote_segment(self, quote: dict) -> dict:
        seg: dict = {"type": "reply"}
        if quote.get("id"):
            seg["message_id"] = str(quote["id"])
        user = quote.get("user") if isinstance(quote.get("user"), dict) else {}
        member = quote.get("member") if isinstance(quote.get("member"), dict) else {}
        if user.get("id"):
            seg["sender_id"] = str(user["id"])
        name = member.get("nick") or user.get("nick") or user.get("name")
        if name:
            seg["sender_name"] = str(name)
        text = _text_of(_Walker("").walk(self._elements(quote.get("content"))).finish(),
                        media=True)
        if text:
            seg["text"] = text
        return seg

    @staticmethod
    def _merge_quote(element: Optional[dict], raw: Optional[dict]) -> Optional[dict]:
        if element is None or raw is None:
            return element or raw
        if element.get("message_id") and raw.get("message_id") \
                and element["message_id"] != raw["message_id"]:
            return element
        return {**raw, **element}

    def _image_route(self, account: Any, src: str) -> tuple[str, str]:
        """How an inbound image reaches the agent: ("b64", data),
        ("download", src), ("url", src), or ("", "") when it cannot."""
        if src.startswith("data:"):
            header, _, data = src.partition(",")
            return ("b64", data) if ";base64" in header and data else ("", "")
        if src.startswith("base64://"):
            return ("b64", src[len("base64://"):])
        if src.startswith("internal:"):
            return ("download", src)
        if any(p and src.startswith(p) for p in getattr(account, "proxy_urls", None) or []):
            return ("download", src)
        parts = urlsplit(src)
        if parts.scheme not in ("http", "https"):
            return ("", "")
        host = (parts.hostname or "").lower()
        satori_host = self.config.satori_host
        if host and (host == satori_host or (_loopback(host) and _loopback(satori_host))):
            return ("download", src)
        # The agent fetches URLs through an SSRF guard that refuses private
        # addresses, and this process must not fetch them for it either.
        if not _public_host(host):
            return ("", "")
        return ("download", src) if self.config.inline_images_enabled else ("url", src)

    async def _resolve_images(self, account: Any, segments: list) -> list:
        out, downloads, room = [], 0, MAX_INLINE_IMAGE_BYTES
        deadline = time.monotonic() + DOWNLOAD_TIMEOUT_S  # the chat waits meanwhile
        for seg in segments:
            if seg.get("type") != "image":
                out.append(seg)
                continue
            mark = {"sticker": True} if seg.get("sticker") else {}
            route, value = self._image_route(account, seg.get("src") or "")
            if route == "download" and downloads < MAX_INLINE_IMAGES:
                downloads += 1
                route, value = ("b64", await self._download(
                    account, value, deadline - time.monotonic()) or "")
            if route == "b64" and value and len(value) * 3 // 4 <= room:
                room -= len(value) * 3 // 4
                out.append({"type": "image", "b64": value, **mark})
            elif route == "url":
                out.append({"type": "image", "url": value, **mark})
            else:
                # The source stays here: it may be private, or fetchable only by us.
                out.append({"type": "media", "kind": "sticker" if mark else "photo"})
        return out

    async def _download(self, account: Any, src: str, timeout_s: float) -> Optional[str]:
        try:
            data = await asyncio.wait_for(self._fetch(account, src), timeout_s)
        except Exception as exc:
            logger.warning("could not fetch an image from the Satori server: %r", exc)
            return None
        if not data or len(data) > MAX_INLINE_IMAGE_BYTES:
            logger.info("skipping an image of %d bytes", len(data or b""))
            return None
        return base64.b64encode(data).decode("ascii")

    async def _fetch(self, account: Any, src: str) -> bytes:
        try:
            return await account.protocol.download(src)
        except Exception:
            if not src.startswith("internal:"):
                raise
            # satori-python asks the proxy route, as the spec has it; Koishi
            # refuses its own links there and serves them here.
            return await account.protocol.download(
                f"{account.config.api_base}/internal/{src[len('internal:'):]}")

    async def on_message(self, account: Any, event: Any) -> None:
        """satori-python's message-created callback."""
        message = getattr(event, "message", None)
        channel = getattr(event, "channel", None) or getattr(message, "channel", None)
        if channel is None:
            return
        # satori-python runs every event at once; a text waits for the picture
        # sent before it, until both are with the SDK, which keeps their order.
        async with self._arriving.setdefault(
                (account.platform, account.self_id, channel.id), asyncio.Lock()):
            neutral = await self.build_event(account, event)
        if neutral is None:
            return
        answer = await self._post(neutral)
        if not answer:
            return
        is_group = neutral["conversation_type"] == "group"
        # What makes a platform take an answer as one (the official QQ bot API
        # allows little else); satori-python's own send() passes it the same way.
        referrer = getattr(event, "referrer", None)
        channel_id = neutral["conversation_id"] if is_group else str(channel.id)
        in_topic = is_group and channel_id != str(channel.id)
        koishi_qq = referrer is None and account.platform in _QQ_BOT_PLATFORMS
        await self.send_items(account, channel_id, answer.get("replies") or [],
                              neutral["platform"], is_group, referrer=referrer,
                              quote_id=neutral["message_id"] if in_topic else "",
                              answers=neutral["message_id"] if koishi_qq else "")

    async def _post(self, neutral: dict) -> Optional[dict]:
        for attempt in range(2):
            try:
                return await self.connector.send_event(neutral)
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                if status == 429 and attempt == 0:
                    await self._sleep(_retry_after(exc.response))
                    continue
                logger.warning("agent refused the event (%s): %s", status,
                               _agent_error(exc.response) or "no detail")
                if status == 403:
                    logger.warning("403: check CONNECTOR_TOKEN, the agent's peer allowlist "
                                   "and this host's clock")
                return None
            except (httpx.ReadTimeout, httpx.WriteTimeout):
                logger.error(
                    "timed out waiting for the agent (SATORI_TIMEOUT_S=%.0f). It still "
                    "finishes the turn, so that reply is lost; keep 3 x LLM_TIMEOUT_S "
                    "under SATORI_TIMEOUT_S", self.config.timeout_s)
                return None
            except httpx.HTTPError as exc:
                logger.warning("agent request failed: %s", exc)
                return None
        return None

    # ---------- outbound ----------

    def render(self, item: dict, platform_name: str, is_group: bool) -> list:
        """One neutral reply item as Satori elements: at, img, text."""
        lib = self.lib
        head = []
        target = _mention_target(item.get("mention_user_id"), platform_name) if is_group else None
        if target:
            head = [lib.At(id=target, name=self._names.get((platform_name, target)) or None)]
        kind = item.get("type")
        if kind == "text":
            text = str(item.get("text") or "")
            return head + [lib.Text((" " if head else "") + text)] if text else []
        if kind == "image":
            return head + [self._image_element(item["b64"])]
        return []

    def messages(self, item: dict, platform_name: str, is_group: bool) -> list[list]:
        """The messages one reply item takes, each a list of elements."""
        parts = [item]
        if item.get("type") == "text":
            texts = split_text(str(item.get("text") or ""))
            parts = [{**item, "text": texts[0]}, *({"type": "text", "text": t} for t in texts[1:])]
        rendered = (self.render(part, platform_name, is_group) for part in parts)
        return [elements for elements in rendered if elements]

    def _image_element(self, b64: str) -> Any:
        data = base64.b64decode(b64)
        try:
            return self.lib.Image.of(raw=data)
        except ValueError:  # satori-python could not tell the format
            return self.lib.Image.of(raw=data, mime="image/png")

    async def send_items(self, account: Any, channel_id: str, items: list,
                         platform_name: str, is_group: bool, *,
                         referrer: Optional[dict] = None, quote_id: str = "",
                         answers: str = "") -> int:
        """Send items in order, each as its own message; stop at the first
        failure. Returns how many items are done (an empty one counts).

        ``quote_id``: the message every one of these replies to. ``answers``:
        the message Koishi's QQ adapter must be told they answer, since it
        does not read the referrer."""
        element = self.lib.parser.Element
        done = sent = 0
        for item in items:
            for elements in self.messages(item, platform_name, is_group):
                if sent:
                    await self._sleep(random.uniform(*self.config.reply_gap_s))
                sent += 1
                if quote_id:
                    elements.insert(0, element("quote", {"id": quote_id}))
                if answers:  # QQ takes each seq of an answered message once
                    elements.insert(0, element("passive", {"messageId": answers, "seq": sent}))
                try:
                    results = await account.protocol.send_message(channel_id, elements, referrer)
                except Exception as exc:
                    logger.warning("sending to %s channel %s failed: %s",
                                   platform_name, channel_id, exc)
                    return done
                # satori-python's QQ server counts its answers in there.
                referrer = next((r.referrer for r in reversed(results or [])
                                 if getattr(r, "referrer", None)), referrer)
            done += 1
        return done

    def find_account(self, raw_platform: str, self_id: str) -> Any:
        for account in self.accounts() or []:
            if str(account.platform) == raw_platform and str(account.self_id) == self_id:
                connected = getattr(account, "connected", None)
                if connected is None or connected.is_set():
                    return account
        return None

    async def deliver(self, delivery: dict) -> "sdk.DeliveryResult":
        """The outbox ``deliver``: send one delivery through its reply_handle."""
        raw = delivery.get("reply_handle")
        handle = decode_handle(raw)
        if handle is None:
            return "unsupported", 0
        if not handle_signed(raw, self.handle_key):
            logger.warning("refusing delivery %s: its reply_handle was not written "
                           "by this connector", delivery.get("delivery_id"))
            return "refused", 0
        is_group = handle["type"] == "group"
        if self.admit(handle["platform"], is_group=is_group,
                      channel_id=handle.get("topic") or handle["channel_id"],
                      guild_id=handle.get("guild_id", ""),
                      user_id=handle.get("user_id", "")) is None:
            return "refused", 0
        account = self.find_account(handle["platform"], handle["self_id"])
        if account is None:
            logger.warning("no online Satori login %s/%s for delivery %s",
                           handle["platform"], handle["self_id"], delivery.get("delivery_id"))
            return "failed", 0
        items = delivery.get("items") or []
        done = await self.send_items(account, handle["channel_id"], items,
                                     self.platform_name(handle["platform"]), is_group,
                                     quote_id=handle.get("quote_id", ""))
        if done == len(items):
            return "sent", done
        return ("partial" if done else "failed"), done


def _channel_type(channel: Any) -> Optional[int]:
    # satori-python defaults a missing type to TEXT, so ask the raw payload.
    raw = getattr(channel, "_raw_data", None)
    value = raw.get("type") if isinstance(raw, dict) and raw else getattr(channel, "type", None)
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def split_text(text: str) -> list[str]:
    """Pieces of at most MAX_TEXT characters, cut at a line break or a space
    when one is near the end."""
    pieces = []
    while (limit := _fitting(text)) < len(text):
        cut = max(text.rfind("\n", 0, limit), text.rfind(" ", 0, limit))
        if cut < limit // 2:
            cut = limit
        pieces.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    return [*pieces, text]


def _fitting(text: str) -> int:
    """How many characters from the start fit one message."""
    size = 0
    for index, character in enumerate(text):
        size += 2 if character in _ESCAPED else 1
        if size > MAX_TEXT:
            return index
    return len(text)


def _mention_target(mention_user_id: Any, platform_name: str) -> Optional[str]:
    """The raw id in a "<platform>:<id>" mention; another platform's id cannot
    be mentioned here."""
    target = str(mention_user_id or "")
    prefix = platform_name + ":"
    if not target.startswith(prefix):
        return None
    return target[len(prefix):] or None


def _agent_error(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return ""
    return str(payload.get("error") or "") if isinstance(payload, dict) else ""


def _retry_after(response: httpx.Response) -> float:
    try:
        return min(max(float(response.headers.get("Retry-After") or 3), 0.0), 10.0)
    except ValueError:
        return 3.0


def redacted_info(base: type) -> type:
    """satori-python's WebsocketsInfo with a repr that leaves the token out:
    the library logs the whole config when the server reports no login."""
    class WebsocketsInfo(base):
        def __repr__(self) -> str:
            return (f"WebsocketsInfo(host={self.host!r}, port={self.port!r}, "
                    f"path={self.path!r}, secure={self.secure!r})")
    return WebsocketsInfo


def steady_network(base: type) -> type:
    """satori-python's websocket, without three ways it leaves a chat unheard."""
    class Network(base):
        async def daemon(self, manager: Any, session: Any) -> None:
            # Over aiohttp's 4 MB the connection breaks, and the message is lost.
            roomy = SimpleNamespace(ws_connect=functools.partial(
                session.ws_connect, max_msg_size=MAX_EVENT_BYTES))
            # The library gives up for good after eleven minutes without the server.
            while True:
                await super().daemon(manager, roomy)
                if manager.status.exiting:
                    return
                logger.warning("no connection to the Satori server; trying again in %.0f s",
                               RECONNECT_PAUSE_S)
                try:
                    await asyncio.wait_for(manager.status.wait_for_sigexit(), RECONNECT_PAUSE_S)
                except asyncio.TimeoutError:
                    pass

        async def event_parse_task(self, raw: dict) -> None:
            # By the spec an event's login names no adapter, and the library
            # drops an event whose login it cannot match to the last detail.
            login = raw.get("login")
            if isinstance(login, dict) and "adapter" not in login:
                user_id = (login.get("user") or {}).get("id")
                for account in self.accounts.values():
                    if (account.platform, account.self_id) == (login.get("platform"), user_id):
                        login["adapter"] = account.self_info.adapter
            await super().event_parse_task(raw)
    return Network


async def serve(config: Config) -> None:
    import satori
    from satori.client import App, WebsocketsInfo
    from satori.client.network.websocket import WsNetwork
    from satori.model import Login, LoginPartial

    connector = sdk.Connector(config.personagent_url, config.connector_token,
                              connector_id=config.connector_id, timeout_s=config.timeout_s)
    info = config.websocket_kwargs()
    if info["token"] and not info["secure"] and not _loopback(config.satori_host):
        logger.warning("SATORI_TOKEN goes to %s in clear text; use https or a tunnel",
                       config.satori_host)
    safe_info = redacted_info(WebsocketsInfo)
    # Koishi lists a login without a user until its platform lets it in. The
    # library asks for the user's id and breaks the connection for every login.
    LoginPartial.identifier = property(
        lambda login: Login.identifier.fget(login) if login.user else "")
    # App picks the network by the config's exact class, not a subclass.
    App.register_config(safe_info, steady_network(WsNetwork))
    app = App(safe_info(**info))
    bridge = SatoriBridge(config, connector, accounts=lambda: list(app.accounts.values()),
                          lib=satori)
    app.register_on(satori.EventType.MESSAGE_CREATED)(bridge.on_message)
    app.register_on(satori.EventType.INTERACTION_COMMAND)(bridge.on_message)
    stop = asyncio.Event()
    online = asyncio.Event()

    async def on_status(account: Any, status: Any) -> None:
        # The platform name here is the one the allowlists and settings use.
        logger.info("Satori login %s:%s is %s", account.platform, account.self_id,
                    getattr(status, "name", status))
        if int(status) == 1:  # LoginStatus.ONLINE
            online.set()

    app.lifecycle(on_status)

    async def run_outbox() -> None:
        # Pulling before any login is online would hand deliveries to a
        # connector that can only fail them; until the first pull the agent
        # treats this connector as gone and queues nothing.
        await online.wait()
        await connector.run_outbox(bridge.deliver, stop=stop)

    outbox = asyncio.create_task(run_outbox()) if config.outbox_enabled else None
    logger.info("forwarding Satori at %s to %s as %s", config.satori_url,
                config.personagent_url, config.connector_id)
    try:
        await app.run_async()
    finally:
        stop.set()
        if outbox is not None:
            try:
                await asyncio.wait_for(outbox, 5)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                pass
        await connector.aclose()


def _loopback(host: str) -> bool:
    return host in ("localhost", "127.0.0.1", "::1")


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Forward a Satori server to personagent.")
    parser.add_argument("--config", help="dotenv-style settings file "
                                         "(default: .env next to this script)")
    args = parser.parse_args(argv)
    try:
        env = load_env(args.config)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 2
    level = getattr(logging, str(env.get("SATORI_LOG_LEVEL") or "INFO").upper(), None)
    logging.basicConfig(level=level if isinstance(level, int) else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = Config.from_env(env)
    if not sdk.endpoint_allowed(config.personagent_url, config.connector_token):
        print("PERSONAGENT_URL must be loopback, or HTTPS with CONNECTOR_TOKEN set",
              file=sys.stderr)
        return 2
    try:
        config.websocket_kwargs()
        import satori.client  # noqa: F401
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    except ImportError:
        print("satori-python is not installed: "
              "pip install -r integrations/satori/requirements.txt", file=sys.stderr)
        return 2
    asyncio.run(serve(config))
    return 0


if __name__ == "__main__":
    sys.exit(main())
