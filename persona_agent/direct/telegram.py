"""Telegram through the Bot API (https://core.telegram.org/bots/api):
long-polled getUpdates in, sendMessage, sendPhoto and sendAnimation out."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Any

import httpx

from ..storage import atomic_write_text
from .base import (MAX_INLINE_IMAGE_BYTES, PERMISSION_MISSING, Client, Denied, Platform, Refused, Unsupported,
                   backoff_sleep, has_content, media, plain_name, poll_note, raw_id, send_failed, split_text)

logger = logging.getLogger("personagent.direct.telegram")

API = "https://api.telegram.org"
POLL_S = 50
# sendMessage takes 4096 characters after entity parsing; plain text is sent.
MAX_TEXT = 4096
# A mention prefix is cut to this, so the first piece still fits MAX_TEXT.
MAX_NAME = 60
# The next message of the chat waits meanwhile.
PICTURE_S = 20
# How the API words a permission the bot does not have in a chat.
FORBIDDEN = re.compile(r"not enough rights|no write access|CHAT_(WRITE|SEND_\w+)_FORBIDDEN", re.I)
# Kinds of message with nothing else to read, in words.
OTHER_KINDS = {"story": "shared a story", "game": "shared a game", "paid_media": "sent paid media",
               "giveaway": "started a giveaway", "invoice": "sent an invoice", "widget": "sent a widget"}


def utf16_len(text: str) -> int:
    """Entity offsets and lengths count UTF-16 code units."""
    return len(text.encode("utf-16-le")) // 2


class Telegram(Platform):
    kind = "telegram"

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, state: Path | None = None):
        super().__init__(values)
        self.token = str(values.get("telegram_token") or "")
        self.client = client or Client(timeout=POLL_S + 15)
        self.username = ""
        self.usernames: list[str] = []
        self.names: dict[str, str] = {}
        # Chat -> its message handed over last, while a picture is fetched.
        self._handing: dict[str, asyncio.Task] = {}
        self.state_path = state
        self.offset = 0
        # Supergroup -> the group it was before the upgrade, whose place in memory it keeps.
        self.moved: dict[str, str] = {}
        self._load_state()

    @property
    def owner(self) -> str:
        """Which bot the saved state belongs to: a digest of its token, never the token."""
        return hashlib.sha256(self.token.encode("utf-8")).hexdigest()[:16]

    def _load_state(self) -> None:
        try:
            saved = json.loads(self.state_path.read_text(encoding="utf-8")) if self.state_path else {}
        except (OSError, ValueError):
            return
        if not isinstance(saved, dict) or saved.get("owner") != self.owner:
            return
        offset, moved = saved.get("offset"), saved.get("moved")
        self.offset = offset if isinstance(offset, int) and offset > 0 else 0
        self.moved = moved if isinstance(moved, dict) else {}

    def _save_state(self) -> None:
        # Telegram drops what came before the offset, so a restart picks up where this one stopped.
        if self.state_path is None:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_text(self.state_path, json.dumps(
                {"owner": self.owner, "offset": self.offset, **({"moved": self.moved} if self.moved else {})}))
        except OSError as exc:
            logger.warning("telegram: the update offset was not saved (%s)", type(exc).__name__)

    def _upgraded(self, group: Any, supergroup: Any) -> None:
        """A group became a supergroup, which Telegram gives a new id."""
        if self.moved.get(str(supergroup)) != str(group):
            self.moved[str(supergroup)] = str(group)
            self._save_state()

    def _url(self, method: str) -> str:
        return f"{API}/bot{self.token}/{method}"

    async def call(self, method: str, **kwargs) -> Any:
        """One API call, waiting out a 429; the token never reaches a log."""
        for _ in range(5):
            try:
                response = await self.client.post(self._url(method), **kwargs)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{method}: {type(exc).__name__}") from None
            try:
                answer = response.json()
            except ValueError:
                answer = {}
            if answer.get("ok"):
                return answer.get("result")
            code = answer.get("error_code") or response.status_code
            extra = answer.get("parameters") or {}
            if code == 429:
                await asyncio.sleep(float(extra.get("retry_after") or 3))
                continue
            where = kwargs.get("json") or kwargs.get("data") or {}
            if extra.get("migrate_to_chat_id") and "chat_id" in where:
                self._upgraded(where["chat_id"], extra["migrate_to_chat_id"])
                where["chat_id"] = str(extra["migrate_to_chat_id"])
                continue
            if code in (401, 404):
                raise Refused("token_rejected")
            if code == 409:
                # Another getUpdates poller or a webhook holds this bot.
                raise Refused("bot_in_use")
            if FORBIDDEN.search(str(answer.get("description") or "")):
                raise Denied(PERMISSION_MISSING)
            raise ConnectionError(f"{method}: {code}")
        raise ConnectionError(f"{method}: rate limited")

    async def check(self) -> str:
        me = await self.call("getMe")
        self.bot_id = str(me["id"])
        self.username = str(me.get("username") or "")
        self.usernames = me.get("active_usernames") or []
        if self.username:
            self.account, self.link = f"@{self.username}", f"https://t.me/{self.username}"
        return self.username or self.bot_id

    async def run(self, on_event, connected) -> None:
        await self.check()
        # A webhook left by another tool makes getUpdates fail with 409.
        await self.call("deleteWebhook", json={"drop_pending_updates": False})
        connected()
        failures = 0
        while True:
            try:
                updates = await self.call("getUpdates", json={
                    "offset": self.offset, "timeout": POLL_S, "allowed_updates": ["message"]})
                if failures:
                    connected()     # back after a drop
                failures = 0
            except ConnectionError as exc:
                logger.warning("telegram: %s", exc)
                self.dropped(exc)
                await backoff_sleep(failures)
                failures += 1
                continue
            before = self.offset
            with self.reading():
                for update in updates or []:
                    # Not the highest seen: after a week without updates Telegram numbers them anew.
                    self.offset = int(update.get("update_id", 0)) + 1
                    message = update.get("message")
                    if isinstance(message, dict):
                        await self._receive(message, on_event)
                if self.offset != before:
                    self._save_state()

    async def _receive(self, message: dict, on_event) -> None:
        chat = str((message.get("chat") or {}).get("id"))
        before = self._handing.get(chat)
        if before is None and not _photo_sizes(message):
            await self._hand_over(message, None, on_event)
            return
        # Beside the polling: other chats do not wait for a picture.
        task = self._handing[chat] = asyncio.create_task(self._hand_over(message, before, on_event))
        task.add_done_callback(
            lambda _: self._handing.pop(chat) if self._handing.get(chat) is task else None)

    async def _hand_over(self, message: dict, before: asyncio.Task | None, on_event) -> None:
        event = await self.event(message)
        if before is not None:
            await asyncio.wait({before})
        if event:
            await on_event(event, event["reply_handle"])

    async def event(self, message: dict) -> dict | None:
        chat = message.get("chat") or {}
        chat_id = str(chat.get("id"))
        if message.get("migrate_to_chat_id"):
            self._upgraded(chat_id, message["migrate_to_chat_id"])
        if message.get("migrate_from_chat_id"):
            self._upgraded(message["migrate_from_chat_id"], chat_id)
        uid, name = _author(message)
        as_chat = bool(message.get("sender_chat"))
        # Writing as a group or a channel goes through a bot of Telegram's.
        if not uid or (message.get("from") or {}).get("is_bot") and not as_chat:
            return None
        name = name or uid
        if not as_chat:     # a chat cannot be mentioned like a person
            self.names[uid] = name
        is_dm = chat.get("type") == "private"
        rich = message.get("rich_message") or {}
        text = str(message.get("text") or message.get("caption") or "") or _rich_text(rich)
        addressed = is_dm
        segments: list[dict] = []
        # A post of the linked channel arrives as a forward, but the channel is the one speaking.
        origin = None if message.get("is_automatic_forward") else message.get("forward_origin")
        if isinstance(origin, dict):
            segments.append({"type": "forward", "name": _origin_name(origin)})
        elif self._called(text, message, rich):     # a forwarded call was someone else's, long ago
            addressed = True
        # The mention goes in front where the message begins with it, as a memory command does.
        lead = re.match(rf"\s*@(?:{'|'.join(filter(None, (self.username, *self.usernames)))})(?!\w)\s*(?=\S)",
                        text, re.IGNORECASE) if addressed and not is_dm else None
        if text:
            segments.append({"type": "text", "text": text[lead.end():] if lead else text})
        if addressed and not is_dm:
            segments.insert(-1 if lead else len(segments),
                            {"type": "mention", "user_id": self.bot_id, "name": self.username})
        sizes = _photo_sizes(message)
        if sizes:
            segments.append(await self._photo(sizes) or media("photo"))
        for part in (message, *_parts(rich)):
            segments.extend(_media(part))
        # An upgraded group numbers its messages anew, and the old numbers are taken.
        mid = (lambda i: f"{chat_id}/{i}") if chat_id in self.moved else str
        quoted = _quote(message, mid)
        if quoted:
            segments.insert(0, quoted)
            addressed = addressed or quoted["sender_id"] == self.bot_id
        if not has_content(segments, self.bot_id):
            return None
        return {"conversation_type": "dm" if is_dm else "group",
                **({} if is_dm else {"conversation_id": self.moved.get(chat_id, chat_id),
                                     "conversation_name": plain_name(chat.get("title")),
                                     "conversation_link": _link(chat)}),
                "sender_id": uid, "sender_name": name,
                "message_id": mid(message.get("message_id")), "sent_at": int(message.get("date") or 0),
                "addressed": addressed, "text": text, "segments": segments,
                "reply_handle": _handle(chat.get("id"), message)}

    def _called(self, text: str, message: dict, rich: dict) -> bool:
        """Whether a message mentions the bot, or gives it a command by name (/ask@bot)."""
        handles = {f"@{name}".lower() for name in (self.username, *self.usernames) if name}
        for entity in message.get("entities") or message.get("caption_entities") or []:
            kind, piece = entity.get("type"), _entity_text(text, entity).lower()
            if (kind == "mention" and piece in handles
                    or kind == "bot_command" and any(piece.endswith(handle) for handle in handles)
                    or kind == "text_mention" and str((entity.get("user") or {}).get("id")) == self.bot_id):
                return True
        return any(part.get("type") == "mention" and f"@{part.get('username')}".lower() in handles
                   or part.get("type") == "text_mention" and str((part.get("user") or {}).get("id")) == self.bot_id
                   for part in _parts(rich))

    async def _photo(self, sizes: list) -> dict | None:
        fitting = [s for s in sizes if int(s.get("file_size") or 0) <= MAX_INLINE_IMAGE_BYTES]
        if not fitting:
            return None
        try:
            data = await asyncio.wait_for(self._download(fitting[-1]["file_id"]), PICTURE_S)
        except (ConnectionError, httpx.HTTPError, KeyError, Refused, asyncio.TimeoutError):
            return None
        if len(data) > MAX_INLINE_IMAGE_BYTES:
            return None
        return {"type": "image", "b64": base64.b64encode(data).decode()}

    async def _download(self, file_id: str) -> bytes:
        info = await self.call("getFile", json={"file_id": file_id})
        # The file URL carries the token, so the bytes go inline instead.
        response = await self.client.get(f"{API}/file/bot{self.token}/{info['file_path']}")
        response.raise_for_status()
        return response.content

    def target(self, delivery: dict) -> str:
        handle = str(delivery.get("reply_handle") or delivery.get("conversation_id") or "")
        if not handle:
            raise Unsupported()
        return handle

    async def typing(self, target: str) -> None:
        chat, _, thread = target.partition("/")
        await self.call("sendChatAction", json={
            "chat_id": chat, "action": "typing", **({"message_thread_id": int(thread)} if thread else {})})

    async def send(self, target: str, items: list) -> int:
        chat, _, thread = target.partition("/")
        # A handle kept from before an upgrade still names the group.
        chat = next((new for new, old in self.moved.items() if old == chat), chat)
        where: dict = {"chat_id": chat, **({"message_thread_id": int(thread)} if thread else {})}
        sent = 0
        for item in items:
            await self.pace(target, item)
            try:
                if item.get("type") == "image" and item.get("b64"):
                    data = base64.b64decode(item["b64"])
                    # sendPhoto would stop a GIF at its first frame.
                    if data.startswith(b"GIF8"):
                        await self.call("sendAnimation", data=where, files={"animation": ("image.gif", data)})
                    else:
                        await self.call("sendPhoto", data=where, files={"photo": ("image", data)})
                elif item.get("type") == "text" and str(item.get("text") or "").strip():
                    pieces = split_text(str(item["text"]), MAX_TEXT - MAX_NAME - 20)
                    mention = raw_id(item.get("mention_user_id"), self.kind)
                    for i, piece in enumerate(pieces):
                        payload: dict = {**where, "text": piece}
                        name = self.names.get(mention, "")[:MAX_NAME]
                        if i == 0 and mention and name:
                            payload["text"] = f"{name} {piece}"
                            payload["entities"] = [{"type": "text_mention", "offset": 0,
                                                    "length": utf16_len(name), "user": {"id": int(mention)}}]
                        await self.call("sendMessage", json=payload)
                else:
                    continue
            except (ConnectionError, Refused) as exc:
                if str(exc) == PERMISSION_MISSING:
                    self.permission(target, item, missing=True)
                if not send_failed(self.kind, item, exc, sent):
                    break
                continue
            self.permission(target, item, missing=False)
            sent += 1
        return sent

    async def close(self) -> None:
        await self.client.aclose()


def _handle(chat_id: Any, message: dict) -> str:
    """Where replies go: the chat, and the forum topic the message was in."""
    thread = message.get("message_thread_id") if message.get("is_topic_message") else None
    return f"{chat_id}/{thread}" if thread else str(chat_id)


def _link(chat: dict) -> str:
    """The address that opens this group; a small group has none."""
    if chat.get("username"):
        return f"https://t.me/{chat['username']}"
    inner = str(chat.get("id")).removeprefix("-100")
    return f"https://t.me/c/{inner}/1" if chat.get("type") == "supergroup" else ""


def _author(message: dict) -> tuple[str, str]:
    """Id and name of whom a message is shown under: a person, or the group or
    channel it was written as."""
    chat, user = message.get("sender_chat") or {}, message.get("from") or {}
    if chat:
        return str(chat.get("id")), plain_name(chat.get("title"))
    return str(user.get("id") or ""), _person(user)


def _person(user: dict) -> str:
    return plain_name(" ".join(filter(None, (user.get("first_name"), user.get("last_name")))), user.get("username"))


def _quote(message: dict, mid) -> dict | None:
    """The message this one answers; the part of it, where one was picked."""
    picked = message.get("quote") or {}
    # The text is empty where the part was picked from a rich message.
    part = str(picked.get("text") or "") or _rich_words(picked.get("rich_texts"))
    quoted, elsewhere = message.get("reply_to_message") or {}, message.get("external_reply") or {}
    # In a forum topic every message that answers nothing carries the topic's first one.
    if quoted and not quoted.get("forum_topic_created"):
        uid, name = _author(quoted)
        return {"type": "reply",
                # By its id the agent would show its record of the whole message.
                "message_id": "" if picked.get("is_manual") else mid(quoted.get("message_id")),
                "text": part or str(quoted.get("text") or quoted.get("caption") or "")
                or _rich_text(quoted.get("rich_message") or {}),
                "sender_id": uid, "sender_name": name}
    if elsewhere and part:      # from another chat or topic
        origin = elsewhere.get("origin") or {}
        author = origin.get("sender_user") or {}
        return {"type": "reply", "message_id": "", "text": part, "sender_id": str(author.get("id") or ""),
                "sender_name": _origin_name(origin)}
    return None


def _photo_sizes(message: dict) -> list:
    """The sizes of a message's picture: its photo, or the first one of a rich message."""
    if message.get("photo"):
        return message["photo"]
    return next((part["photo"] for part in _parts(message.get("rich_message") or {})
                 if part.get("type") == "photo" and part.get("photo")), [])


def _parts(value: Any):
    """Every object inside a rich message, in reading order."""
    for part in value if isinstance(value, list) else value.values() if isinstance(value, dict) else ():
        if isinstance(part, dict):
            yield part
        yield from _parts(part)


def _rich_words(value: Any) -> str:
    """A RichText as plain text: a string, a list of them, or an object around one."""
    if isinstance(value, list):
        return "".join(map(_rich_words, value))
    if isinstance(value, dict):
        return _rich_words(next((value[key] for key in ("text", "button", "alternative_text", "expression")
                                 if key in value), ""))
    return value if isinstance(value, str) else ""


def _rich_text(block: Any) -> str:
    """The blocks of a rich message as lines of plain text."""
    if isinstance(block, list):
        return "\n".join(filter(None, map(_rich_text, block)))
    if not isinstance(block, dict):
        return ""
    if "label" in block:
        return f"{block['label']} {_rich_text(block.get('blocks'))}".strip()
    caption = block.get("caption")      # a table's is plain rich text
    return "\n".join(filter(None, (
        _rich_words(block.get("summary")), _rich_words(block), _rich_text(block.get("blocks")),
        _rich_text(block.get("items")), *(" | ".join(map(_rich_words, row)) for row in block.get("cells") or []),
        " | ".join(map(_rich_words, block.get("buttons") or [])),
        _rich_text(caption) if isinstance(caption, dict) else _rich_words(caption),
        _rich_words(block.get("credit")))))


def _media(message: dict) -> list[dict]:
    found = []
    if message.get("voice") or message.get("voice_note"):
        found.append(media("voice"))
    if message.get("video") or message.get("video_note") or message.get("animation"):
        found.append(media("video"))
    if isinstance(message.get("sticker"), dict):
        found.append(media("sticker", emoji=message["sticker"].get("emoji")))
    document = message.get("document")
    # An animation also arrives as a document.
    if isinstance(document, dict) and not message.get("animation"):
        found.append(media("file", name=document.get("file_name")))
    audio = message.get("audio")
    if isinstance(audio, dict):
        found.append(media("file", name=audio.get("file_name") or audio.get("title")))
    # A venue also arrives as a location.
    venue, contact, dice = message.get("venue"), message.get("contact"), message.get("dice")
    if isinstance(venue, dict):
        found.append(_note(f"shared a place: {venue.get('title')}, {venue.get('address')}"))
    elif message.get("location"):
        found.append(_note("shared a location"))
    if isinstance(contact, dict):
        found.append(_note("shared a contact: " + _person(contact)))
    if isinstance(dice, dict):
        found.append(_note(f"sent {dice.get('emoji')}, which landed on {dice.get('value')}"))
    if isinstance(message.get("poll"), dict):
        poll = message["poll"]
        found.append(poll_note(poll.get("question"), [o.get("text") for o in poll.get("options") or []]))
    checklist = message.get("checklist")
    if isinstance(checklist, dict):
        tasks = " / ".join(str(task.get("text")) for task in checklist.get("tasks") or [])
        found.append(_note(f"sent a checklist: {checklist.get('title')} [{tasks}]"))
    found.extend(_note(words) for kind, words in OTHER_KINDS.items() if message.get(kind))
    return found


def _note(text: str) -> dict:
    return {"type": "text", "text": f"({text})"}


def _origin_name(origin: dict) -> str:
    """Who a forwarded message came from, as far as the platform tells."""
    chat = origin.get("sender_chat") or origin.get("chat") or {}
    return plain_name(_person(origin.get("sender_user") or {}), chat.get("title"), origin.get("sender_user_name"))


def _entity_text(text: str, entity: dict) -> str:
    units = text.encode("utf-16-le")
    start, length = int(entity.get("offset", 0)) * 2, int(entity.get("length", 0)) * 2
    return units[start:start + length].decode("utf-16-le", "ignore")
