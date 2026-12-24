"""What each AstrBot adapter can and cannot do, read from AstrBot 4.25.5
and checked again against 4.30.5.

Everything here is plain data or a pure function over an adapter's raw
message object, so it can be tested without AstrBot. main.py applies it.
Raw objects differ per adapter and between AstrBot versions, so every read
goes through _get and tolerates a missing field.
"""
from __future__ import annotations

import io
import ipaddress
import json
import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Rules:
    """How one adapter renders what the plugin sends."""

    # context.send_message reaches a conversation with no incoming message.
    outbox: bool = False
    # How a reply names someone: "at" (At component, then a space),
    # "at_spaced" (the adapter adds the space), "telegram", "slack", "kook",
    # "lark", "name" (At with a username the plugin has seen), or "none".
    mention: str = "at"
    # A Reply component makes the adapter quote the message.
    quote: bool = False
    # Longest text one message may carry, as the platform counts it: the
    # mention and the escapes included. 0 is no limit.
    max_chars: int = 0
    max_bytes: int = 0
    # Text escaping the adapter's renderer needs to show the text as typed.
    escape: str = ""
    # The escapes count toward max_chars (not so for markup the platform
    # parses away).
    escape_counts: bool = True
    # The adapter delivers one message per turn: send the turn as one.
    merge: bool = False
    # The adapter sends up to this many components as one API call.
    batch: int = 0
    # Ask for plain text instead of the adapter's default markdown.
    plain_text: bool = False


RULES: dict[str, Rules] = {
    # Long texts become a merged-forward card above forward_threshold; main.py
    # reads that limit from AstrBot's config.
    "aiocqhttp": Rules(outbox=True, mention="at_spaced", quote=True),
    # Telegram counts the text its markdown shows, so the escapes are free;
    # the adapter splits at 4096 counting them, and 2000 keeps a chunk whole.
    "telegram": Rules(outbox=True, mention="telegram", quote=True,
                      max_chars=2000, escape="telegram", escape_counts=False),
    # The adapter cuts at 2000.
    "discord": Rules(outbox=True, mention="at", quote=True,
                     max_chars=2000, escape="discord"),
    # Slack advises at most 4000 characters in a message; the escapes count.
    "slack": Rules(outbox=True, mention="slack", max_chars=4000, escape="slack"),
    "mattermost": Rules(outbox=True, mention="name", max_chars=4000, escape="mattermost"),
    # Misskey refuses a chat message over 2000.
    "misskey": Rules(outbox=True, mention="name", max_chars=2000, escape="misskey"),
    "kook": Rules(outbox=True, mention="kook", quote=True,
                  max_chars=4000, escape="kook"),
    # A text is a Markdown paragraph of a post. Feishu refuses a post over
    # 30 KB, and in its JSON a Chinese character takes seven bytes.
    "lark": Rules(outbox=True, mention="lark", max_chars=4000, escape="lark"),
    # The adapter's default is a Markdown card titled "AstrBot".
    "dingtalk": Rules(outbox=True, mention="none", plain_text=True),
    "line": Rules(outbox=True, mention="none", max_chars=5000, batch=5),
    "satori": Rules(outbox=True, mention="at"),
    "webchat": Rules(outbox=True, mention="none"),
    # App mode only; main.py refuses customer-service (KF) mode.
    "wecom": Rules(outbox=True, mention="none", max_bytes=2048),
    "weixin_oc": Rules(outbox=True, mention="none", max_chars=2000),
    # Replies only inside a 5-minute passive window.
    "qq_official": Rules(mention="none", max_chars=2000, plain_text=True),
    "qq_official_webhook": Rules(mention="none", max_chars=2000, plain_text=True),
    # One streamed answer per message, finished by its first send.
    "wecom_ai_bot": Rules(mention="none", merge=True),
    # Passive mode keeps only the last send of a turn.
    "weixin_official_account": Rules(mention="none", merge=True),
}

# An adapter this table does not know: mention as AstrBot does, and never
# claim it can speak first.
DEFAULT_RULES = Rules()


def rules_for(platform: str) -> Rules:
    return RULES.get(platform, DEFAULT_RULES)


def _get(obj, *path):
    """obj[a][b]... or obj.a.b..., None as soon as a step is missing."""
    for key in path:
        if obj is None:
            return None
        if isinstance(obj, dict):
            obj = obj.get(key)
        else:
            try:
                obj = getattr(obj, key, None)
            except Exception:
                return None
    return obj


# ---------- timestamps ----------

def _iso_seconds(value) -> int | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def _datetime_seconds(value) -> int | None:
    try:
        return int(value.timestamp())
    except Exception:
        return None


def sent_at(platform: str, raw) -> int | None:
    """When the platform stamped the message, where the adapter left it as
    the time AstrBot received it (aiocqhttp, telegram, discord, kook, QQ
    official, misskey, WeCom customer service)."""
    if raw is None:
        return None
    ts = None
    if platform == "aiocqhttp":
        ts = _get(raw, "time")
    elif platform == "telegram":
        ts = _datetime_seconds(_get(raw, "message", "date"))
    elif platform == "discord":
        ts = _datetime_seconds(_get(raw, "created_at"))
    elif platform == "kook":
        ms = _get(raw, "msg_timestamp")
        ts = ms // 1000 if isinstance(ms, int) else None
    elif platform in ("qq_official", "qq_official_webhook"):
        ts = _iso_seconds(_get(raw, "timestamp"))
    elif platform == "misskey":
        ts = _iso_seconds(_get(raw, "createdAt"))
    elif platform == "wecom" and isinstance(raw, dict):
        ts = raw.get("send_time")
    try:
        ts = int(ts) if ts is not None else None
    except (TypeError, ValueError, OverflowError):
        return None
    return ts if ts and ts > 0 else None


def seconds(ts: int) -> int:
    """Satori and some bridges stamp in milliseconds."""
    return ts // 1000 if ts > 10**11 else ts


# ---------- ids ----------

def native_message_id(platform: str, raw) -> str | None:
    """The platform's own message id where the adapter mints a random one."""
    if platform == "slack":
        ts = _get(raw, "ts")
        return str(ts) if ts else None
    if platform == "wecom_ai_bot":
        mid = _get(raw, "message_data", "msgid")
        return str(mid) if mid else None
    return None


# ---------- text: inbound ----------

_KOOK_EMOJI = re.compile(r"\(emj\)(.*?)\(emj\)\[([^\]]*)\]")
_KOOK_CHANNEL = re.compile(r"\(chn\)(\d+)\(chn\)")
_KOOK_WRAP = re.compile(r"\((spl|ins|del|u)\)(.*?)\(\1\)", re.S)
_KOOK_ESCAPE = re.compile(r"\\([\\*~\[\]()>\-_`:])")


def kook_segments(text: str) -> list[dict]:
    """KOOK Plain text is the KMarkdown source: turn (emj) tags into emoji
    segments and unwrap the rest, so the agent reads what people see."""
    text = _KOOK_WRAP.sub(lambda m: m.group(2), text)
    text = _KOOK_CHANNEL.sub("#channel", text)
    out: list[dict] = []
    pos = 0
    for m in _KOOK_EMOJI.finditer(text):
        before = _KOOK_ESCAPE.sub(r"\1", text[pos:m.start()])
        if before:
            out.append({"type": "text", "text": before})
        out.append({"type": "emoji", "name": m.group(1), "id": m.group(2)})
        pos = m.end()
    tail = _KOOK_ESCAPE.sub(r"\1", text[pos:])
    if tail or not out:
        out.append({"type": "text", "text": tail})
    return out


_SLACK_TOKEN = re.compile(r"<([^<>|][^<>]*)>")


def slack_segments(text: str, names: dict) -> list[dict]:
    """A Slack text as segments. Slack writes people, channels and links as
    <...> and escapes &, < and >; `names` has the names of the ids."""
    out: list[dict] = []

    def say(chunk: str) -> None:
        chunk = chunk.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
        if out and out[-1]["type"] == "text":
            out[-1]["text"] += chunk
        elif chunk:
            out.append({"type": "text", "text": chunk})

    pos = 0
    for m in _SLACK_TOKEN.finditer(text):
        say(text[pos:m.start()])
        pos = m.end()
        target, _, label = m.group(1).partition("|")
        if target[0] == "@":
            out.append({"type": "mention", "user_id": target[1:],
                        "name": names.get(target[1:]) or label})
        elif target[0] == "#":
            say("#" + (names.get(target[1:]) or label or "channel"))
        elif target.startswith("!subteam^"):
            say(label or "@group")
        elif target.startswith("!date^"):
            say(label)
        elif target[0] == "!":
            say("@" + target[1:])
        elif not label or target.endswith(("/" + label, ":" + label)):
            # Slack links a typed "example.com" as <http://example.com|example.com>.
            say(label or target)
        else:
            say(f"{label} ({target})")
    say(text[pos:])
    return out


def dingtalk_quote(raw) -> tuple | None:
    """(message id, text, sender id) of the message a DingTalk message quotes.
    dingtalk-stream keeps the fields it has no name for in `extensions`."""
    for place in (_get(raw, "text", "extensions"), _get(raw, "extensions", "content")):
        quoted = _get(place, "repliedMsg")
        if isinstance(quoted, dict):
            break
    else:
        return None
    content = _content(quoted.get("content"))
    text = content.get("text") or quoted.get("text") or content.get("recognition") or "".join(
        str(part.get("text") or "") for part in content.get("richText") or []
        if isinstance(part, dict))
    kind = {"picture": "[image]", "audio": "[voice]", "video": "[video]",
            "file": "[file]"}.get(str(quoted.get("msgType") or ""), "")
    # Ids as the adapter spells them.
    sender = str(quoted.get("senderId") or "").removeprefix("$:LWCP_v1:$")
    return quoted.get("msgId"), text or kind, sender


def _content(value) -> dict:
    """A message's content, which some payloads carry as JSON text."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


# Feishu messages the adapter has no component for: what each is, and the
# field of its content that names it.
_LARK_NOTES = {
    "location": ("location", "name"),
    "share_chat": ("group card", ""),
    "share_user": ("contact card", ""),
    "share_calendar_event": ("calendar event", "summary"),
    "calendar": ("calendar event", "summary"),
    "general_calendar": ("calendar event", "summary"),
    "video_chat": ("video call", "topic"),
    "vote": ("poll", "topic"),
    "todo": ("task", "summary"),
    "hongbao": ("red packet", ""),
    "interactive": ("card", "title"),
}
_LARK_MEDIA = {"image": "photo", "audio": "voice", "media": "video",
               "file": "file", "folder": "file"}


def sent_note(what: str, name="") -> dict:
    """A text for something the protocol has no segment for."""
    name = " ".join(str(name or "").split())[:200]
    return {"type": "text", "text": f"(sent a {what}: {name})" if name else f"(sent a {what})"}


def _lark_note(kind: str, content: dict) -> dict:
    what, field = _LARK_NOTES[kind]
    name = content.get(field)
    return sent_note(what, _lark_post(name) if isinstance(name, dict) else name)


def lark_unmapped(raw) -> list[dict]:
    """Segments for a Feishu message the adapter hands over empty."""
    kind = _get(raw, "message_type")
    if kind == "sticker":
        return [{"type": "emoji", "name": "sticker"}]
    content = _content(_get(raw, "content"))
    if kind == "folder":
        name = str(content.get("file_name") or "")
        return [{"type": "media", "kind": "file", **({"name": name} if name else {})}]
    return [_lark_note(kind, content)] if kind in _LARK_NOTES else []


def _lark_post(content: dict) -> str:
    """The words of a rich-text message."""
    lines = [str(content.get("title") or "")]
    for row in content.get("content") or []:
        lines.append("".join(
            " ".join(str(part[key]) for key in ("text", "href", "user_id") if part.get(key))
            for part in row if isinstance(part, dict)))
    return "\n".join(lines).strip()


def _in_order(items) -> list:
    """The messages of a forward by time, a forward inside it in its place."""
    ids = {_get(item, "message_id") for item in items}
    inside: dict = {}
    for item in items:
        outer = _get(item, "upper_message_id")
        inside.setdefault(outer if outer in ids else None, []).append(item)

    def walk(outer):
        for item in sorted(inside.pop(outer, []), key=lambda i: int(_get(i, "create_time") or 0)):
            yield item
            yield from walk(_get(item, "message_id"))
    return list(walk(None))


def lark_forwarded(items) -> list[dict]:
    """The messages of a merged forward, as Feishu's API lists them. They
    carry ids, not names, so the speakers are numbered."""
    out: list[dict] = []
    people: dict[str, int] = {}
    for item in _in_order(items or []):
        kind = str(_get(item, "msg_type") or "")
        content = _content(_get(item, "body", "content"))
        text, seen = "", None
        if kind == "text":
            text = str(content.get("text") or "")
        elif kind == "post":
            text = _lark_post(content)
        elif kind in _LARK_NOTES:
            text = _lark_note(kind, content)["text"]
        elif kind in _LARK_MEDIA:
            seen = {"type": "media", "kind": _LARK_MEDIA[kind]}
        elif kind == "sticker":
            seen = {"type": "emoji", "name": "sticker"}
        if not text and seen is None:
            continue  # the forward itself, or nothing to read
        names = {_get(m, "key"): _get(m, "name") for m in _get(item, "mentions") or []}
        text = re.sub(r"@_(?:user_\d+|all)",
                      lambda m: "@" + str(names.get(m.group()) or "someone"), text)
        who = people.setdefault(str(_get(item, "sender", "id") or ""), len(people) + 1)
        out.append({"type": "text", "text": f"person {who}: {text}" + ("" if seen else "\n")})
        if seen:
            out += [seen, {"type": "text", "text": "\n"}]
    return out


def wecom_ai_quote(quote) -> str:
    """What the message a WeCom smart bot was quoted at said."""
    kind = str(_get(quote, "msgtype") or "")
    if kind == "mixed":
        parts = [wecom_ai_quote(item) for item in _get(quote, "mixed", "msg_item") or []]
        return " ".join(part for part in parts if part)
    said = _get(quote, kind, "content")
    if said:
        return str(said)
    return {"image": "[image]", "voice": "[voice]", "video": "[video]",
            "file": "[file]"}.get(kind, "")


# Long-connection WeCom smart bots turn media into these texts; the values
# are the protocol's media kinds.
WECOM_AI_MEDIA_KINDS = {
    "[voice消息]": "voice",
    "[video消息]": "video",
    "[file消息]": "file",
    "[image消息]": "photo",
}

# LINE writes "[<type>]" when it cannot fetch a message's content.
LINE_MEDIA_KINDS = {
    "audio": "voice",
    "video": "video",
    "file": "file",
    "image": "photo",
}


def media_kind(mime: str) -> str | None:
    """Voice and video that an adapter hands over as a generic File."""
    mime = (mime or "").lower()
    if mime.startswith("audio/"):
        return "voice"
    if mime.startswith("video/"):
        return "video"
    return None


# ---------- text: outbound ----------

# Backslashes inside an address would break the link. A sign at its end is not
# part of it.
_ADDRESS = re.compile(r"https?://[^\s<>()\[\]`（）【】，。！？；、]*[^\s<>()\[\]`（）【】，。！？；、*_~.,:;!?'\"]")
# KOOK shows a backslash it did not need, so only what would be markup.
_KOOK_INLINE = re.compile(r"[*`]|~(?=~)|(?<=~)~|\[(?=[^\]\n]*\]\()|\\(?=[\\`*~\[\]()>:_-])")
_KOOK_BLOCK = re.compile(r"(?m)^([ \t]*)(>|-(?=--))")
# A sign only opens anything where the same one comes again. <https://...> is
# left as it is: it shows the address and links it.
_LARK_INLINE = re.compile(r"([*_~])(?=\S.*\1)|`(?=.*`)|\[(?=[^\]\n]*\]\()|<(?!https?://)(?=[A-Za-z/])"
                          r"|&(?=#?\w+;)|\\(?=[!-/:-@\[-`{-~])", re.S)
_LARK_BLOCK = re.compile(r"(?m)^([ \t]*|[ \t]*\d{1,9})"
                         r"(>|\||#(?=#{0,5}(?:\s|$))|[-+*](?=\s|$)|-(?=--)|(?<=\d)[.)](?=\s|$))")
_TELEGRAM_SPECIAL = re.compile(r"([\\`*_{}\[\]()#+\-.!|~<>=])")
_ZWSP = "\u200b"


def escape(text: str, kind: str) -> str:
    """Make the adapter's renderer show the text as typed.

    telegram: the adapter runs every Plain through a Markdown converter, so
      '*sighs*' turned italic and '2*3*4' lost its stars; a backslash keeps
      each one literal.
    slack: '&', '<' and '>' are mrkdwn control characters ('<!channel>').
    kook: KMarkdown tags like (met)all(met) would ping or render, and Markdown
      signs would format.
    lark: the same Markdown, where <at user_id="all"></at> would ping; a line
      break needs two spaces before it to stay one.
    discord/mattermost/misskey: keep channel-wide or federated pings inert.
    """
    if not text or not kind:
        return text
    if kind == "telegram":
        return _TELEGRAM_SPECIAL.sub(r"\\\1", text)
    if kind == "slack":
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if kind == "kook":
        text = _literal(text, _KOOK_INLINE, _KOOK_BLOCK)
        return re.sub(r"\((met|rol|chn|emj|spl|ins|del|u)\)", r"\\(\1\\)", text)
    if kind == "lark":
        text = _literal(text, _LARK_INLINE, _LARK_BLOCK)
        return text.replace("\n", "  \n")
    if kind == "discord":
        return re.sub(r"@(everyone|here)\b", "@" + _ZWSP + r"\1", text)
    if kind == "mattermost":
        return re.sub(r"@(channel|all|here)\b", "@" + _ZWSP + r"\1", text, flags=re.I)
    if kind == "misskey":
        return re.sub(r"@(?=\w)", "@" + _ZWSP, text)
    return text


def _literal(text: str, inline: re.Pattern, block: re.Pattern) -> str:
    """Backslash what Markdown would read as markup, leaving addresses whole."""
    whole = [m.span() for m in _ADDRESS.finditer(text)]
    text = inline.sub(lambda m: m.group() if any(a <= m.start() < b for a, b in whole)
                      else "\\" + m.group(), text)
    return block.sub(lambda m: m.group(1) + "\\" + m.group(2), text)


_SPLIT_AT = (re.compile(r"\n\s*\n"), re.compile(r"\n"),
             re.compile(r"(?<=[.!?。！？…])\s*"), re.compile(r"\s+"))


def split_text(text: str, max_chars: int = 0, max_bytes: int = 0,
               kind: str = "", reserve: int = 0) -> list[str]:
    """Cut text into pieces that fit one message once escaped for `kind`,
    with `reserve` to spare, preferring paragraph, line, sentence and word
    boundaries over a hard cut. The pieces come back unescaped."""
    def size(s: str) -> int:
        s = escape(s, kind)
        return len(s.encode("utf-8")) if max_bytes else len(s)

    if not text:
        return []
    limit = max_bytes or max_chars
    if limit:
        limit = max(1, limit - reserve)
    if not limit or size(text) <= limit:
        return [text]
    out: list[str] = []
    rest = text
    while size(rest) > limit:
        lo, hi = 1, len(rest)  # the longest prefix that fits
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if size(rest[:mid]) <= limit:
                lo = mid
            else:
                hi = mid - 1
        cut = lo
        window = rest[:lo]
        for pattern in _SPLIT_AT:
            ends = [m.end() for m in pattern.finditer(window) if m.start() > 0]
            if ends and ends[-1] >= lo // 3:
                cut = ends[-1]
                break
        piece = rest[:cut].rstrip()
        if piece:
            out.append(piece)
        rest = rest[cut:].lstrip()
    if rest:
        out.append(rest)
    return out


# ---------- images ----------

def is_private_url(url: str) -> bool:
    """A URL the agent could not fetch: a loopback or private-network host
    (the agent's fetcher refuses those too)."""
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return True
    if not host or host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved


def smaller_image(data: bytes, limit: int) -> bytes | None:
    """A picture over the size limit as a JPEG within it, or None."""
    from PIL import Image, ImageOps  # one of AstrBot's own dependencies

    with Image.open(io.BytesIO(data)) as im:
        im.draft("RGB", (1600, 1600))  # a JPEG need not be decoded at full size
        picture = ImageOps.exif_transpose(im).convert("RGBA")
    for side in (1600, 1024, 640):
        picture.thumbnail((side, side))
        # JPEG has no transparency, and dark writing would vanish on black.
        page = Image.new("RGB", picture.size, "white")
        page.paste(picture, mask=picture)
        out = io.BytesIO()
        page.save(out, "JPEG", quality=85)
        if out.tell() <= limit:
            return out.getvalue()
    return None


def image_suffix(data: bytes) -> str:
    if data.startswith(b"\x89PNG"):
        return ".png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".jpg"
