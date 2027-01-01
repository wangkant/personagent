"""VK community bots through the Bots Long Poll API
(https://dev.vk.ru/ru/api/bots-long-poll/getting-started): message_new in,
messages.send out, with a community access token."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import random
import re
from pathlib import Path
from typing import Any

import httpx

from .base import (MAX_INLINE_IMAGE_BYTES, Client, Platform, Refused, Unsupported, backoff_sleep, send_failed,
                   has_content, media, plain_name, poll_note, raw_id, split_text)
from ..storage import load_rebuildable_json, save_state_text

logger = logging.getLogger("personagent.direct.vk")

API = "https://api.vk.ru/method"
VERSION = "5.199"
WAIT_S = 25
# peer_id of a group chat is 2000000000 + its chat id.
CHAT_PEER = 2_000_000_000
MAX_TEXT = 4096
MAX_NAME = 60
# Too many requests per second / flood control / rate limit reached.
RATE_LIMITED = {6: 1.0, 9: 5.0, 29: 10.0}
# Unknown error / internal server error: worth another try later.
TRANSIENT = {1, 10}
# Permission denied / access denied / method unavailable with this token.
NO_RIGHTS = {7, 15, 27}
# The chat no longer takes the community's messages (blocked, removed, closed, moved, the
# messages or the bot switched off): the rest of a reply cannot go either.
CANNOT_SEND = {7, 15, 900, 901, 902, 912, 917, 922, 932, 936, 945, 946, 983, 984, 993, 996, 1012, 1017, 1021}
MAX_FORWARDED = 5
MAX_NOTE = 500
# Message text arrives escaped; these are all VK escapes.
ESCAPED = {"&lt;": "<", "&gt;": ">", "&quot;": '"', "&amp;": "&", "<br>": "\n"}
# Written in a chat, these call everybody in it, with either sign (https://vk.ru/@live-mentions).
LOUD = re.compile(r"([@*])(?=(?:all|everyone|online|here|все|онлайн|тут|здесь)\b)", re.IGNORECASE)
DOC_PICTURES = {3, 4}       # a doc's type: gif, image


class ApiError(Exception):
    """An error answer from the API; the message never carries the token."""

    def __init__(self, method: str, code: int, text: str = ""):
        super().__init__(f"{method}: {code}")
        self.code = code
        self.text = text


class VK(Platform):
    kind = "vk"

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, state: Path | None = None):
        super().__init__(values)
        # The place in VK's event history, kept between runs so nothing sent meanwhile is missed.
        self.state_path = state
        self.token = str(values.get("vk_token") or "").strip()
        self.client = client or Client(timeout=WAIT_S + 20)
        self.group_id = 0
        self.screen_name = ""
        self.names: dict[str, str] = {}
        self.titles: dict[int, str] = {}

    async def call(self, method: str, **params) -> Any:
        """One API call; the token goes in the POST body, never in a URL or a log."""
        body = {k: v for k, v in params.items() if v is not None}
        body.update(access_token=self.token, v=VERSION)
        for _ in range(5):
            try:
                response = await self.client.post(f"{API}/{method}", data=body)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{method}: {type(exc).__name__}") from None
            if response.status_code >= 500 or response.status_code == 429:
                raise ConnectionError(f"{method}: {response.status_code}")
            try:
                answer = response.json()
            except ValueError:
                raise ConnectionError(f"{method}: not json") from None
            error = answer.get("error") if isinstance(answer, dict) else None
            if not error:
                return answer.get("response") if isinstance(answer, dict) else None
            code = int(error.get("error_code") or 0)
            if code in RATE_LIMITED:
                await asyncio.sleep(RATE_LIMITED[code])
                continue
            if code in (5, 28):
                raise Refused("token_rejected")
            if code in TRANSIENT:
                raise ConnectionError(f"{method}: {code}")
            raise ApiError(method, code, str(error.get("error_msg") or ""))
        raise ConnectionError(f"{method}: rate limited")

    async def check(self) -> str:
        try:
            # With a community token and no ids this answers with the community itself.
            found = await self.call("groups.getById")
        except ApiError:
            raise Refused("token_rejected") from None
        groups = found.get("groups") if isinstance(found, dict) else found
        if not groups:
            raise Refused("token_rejected")
        group = groups[0]
        if group.get("deactivated"):
            raise Refused("bot_banned")
        self.group_id = int(group["id"])
        # A community writes as -id; users have positive ids that may equal the group's.
        self.bot_id = str(-self.group_id)
        self.screen_name = str(group.get("screen_name") or "")
        try:
            settings = await self.call("groups.getLongPollSettings", group_id=self.group_id)
        except ApiError as exc:
            raise _refusal(exc) from None
        if not settings.get("is_enabled"):
            raise Refused("long_poll_off")
        if not int((settings.get("events") or {}).get("message_new") or 0):
            raise Refused("message_events_off")
        return plain_name(group.get("name"), self.screen_name, str(self.group_id))

    async def _server(self) -> dict:
        try:
            server = await self.call("groups.getLongPollServer", group_id=self.group_id)
        except ApiError as exc:
            raise _refusal(exc) from None
        url = str(server.get("server") or "")
        if not url.startswith("http"):
            url = "https://" + url
        return {"server": url, "key": str(server.get("key") or ""), "ts": str(server.get("ts") or "")}

    async def _poll(self, session: dict) -> dict:
        try:
            # The key sits in the query string; httpx's own log is kept at WARNING.
            response = await self.client.get(session["server"], params={
                "act": "a_check", "key": session["key"], "ts": session["ts"], "wait": WAIT_S})
        except httpx.HTTPError as exc:
            raise ConnectionError(f"poll: {type(exc).__name__}") from None
        if response.status_code >= 400:
            raise ConnectionError(f"poll: {response.status_code}")
        try:
            return response.json()
        except ValueError:
            raise ConnectionError("poll: not json") from None

    async def run(self, on_event, connected) -> None:
        await self.check()
        session = await self._server()
        # Events too old to be kept are answered with `failed: 1` and the place to go on from.
        session["ts"] = self._load() or session["ts"]
        connected()
        failures = 0
        while True:
            try:
                if not session.get("key"):
                    kept = {"ts": session["ts"]} if session.get("ts") else {}
                    session = {**await self._server(), **kept}
                answer = await self._poll(session)
                if failures:
                    connected()     # back after a drop
                failures = 0
            except ConnectionError as exc:
                logger.warning("vk: %s", exc)
                self.dropped(exc)
                await backoff_sleep(failures)
                failures += 1
                continue
            failed = answer.get("failed")
            if failed == 1:
                session["ts"] = str(answer.get("ts") or session["ts"])
                continue
            if failed == 2:
                session["key"] = ""     # only the key expired; keep reading from ts
                continue
            if failed == 3:
                session = {}            # key and ts are both lost
                continue
            if failed:
                raise ConnectionError(f"poll: failed {failed}")
            session["ts"] = str(answer.get("ts") or session["ts"])
            with self.reading():
                for update in answer.get("updates") or []:
                    if update.get("type") != "message_new":
                        continue
                    payload = update.get("object") or {}
                    message = payload.get("message") if isinstance(payload.get("message"), dict) else payload
                    event = await self.digest(self.event(message))
                    if event:
                        await on_event(event, event["reply_handle"])
                self._save(session["ts"])

    def _load(self) -> str:
        saved = load_rebuildable_json(self.state_path, dict) if self.state_path else None
        return str(saved.get("ts") or "") if saved and saved.get("group") == self.group_id else ""

    def _save(self, ts: str) -> None:
        if self.state_path and ts != self._load():
            save_state_text(self.state_path, json.dumps({"group": self.group_id, "ts": ts}))

    async def event(self, message: dict) -> dict | None:
        sender = int(message.get("from_id") or 0)
        peer = int(message.get("peer_id") or 0)
        action = message.get("action")
        if isinstance(action, dict) and action.get("type") == "chat_title_update":
            self.titles[peer] = str(action.get("text") or "")
        # Other communities and the bot itself write with negative ids.
        if sender <= 0 or message.get("out") or action:
            return None
        if message.get("is_cropped"):
            message = await self._whole(peer, message)
        uid = str(sender)
        name = await self._name(uid)
        is_dm = peer < CHAT_PEER
        raw = str(message.get("text") or "")
        mentioned = bool(self._mention_re().search(raw))
        text = _readable(self._mention_re().sub("", raw)).strip()
        addressed = is_dm or mentioned
        segments: list[dict] = []
        quoted = message.get("reply_message")
        if isinstance(quoted, dict):
            author = int(quoted.get("from_id") or 0)
            if self.group_id and author == -self.group_id:
                addressed = True
            segments.append({"type": "reply", "message_id": str(quoted.get("id") or quoted.get("conversation_message_id") or ""),
                             "text": _readable(str(quoted.get("text") or "")),
                             "sender_id": str(author or ""),
                             "sender_name": await self._name(str(author)) if author > 0 else ""})
        if mentioned and not is_dm:
            segments.append({"type": "mention", "user_id": self.bot_id, "name": self.screen_name})
        if text:
            segments.append({"type": "text", "text": text})
        room = MAX_INLINE_IMAGE_BYTES
        for attachment in _attached(message):
            segment, used = await self._attachment(attachment, room)
            segments.append(segment)
            room -= used
        forwarded = await self._forwarded(message.get("fwd_messages"), room)
        segments.extend(forwarded)
        if not text:
            text = "\n".join(s["text"] for s in forwarded if s["type"] == "text")
        if not has_content(segments, self.bot_id):
            return None
        return {"conversation_type": "dm" if is_dm else "group",
                **({} if is_dm else {"conversation_id": str(peer), "conversation_name": await self._title(peer)}),
                "sender_id": uid, "sender_name": name,
                "message_id": str(message.get("id") or message.get("conversation_message_id") or ""),
                "sent_at": int(message.get("date") or 0),
                "addressed": addressed, "text": text, "segments": segments,
                "reply_handle": str(peer)}

    async def _whole(self, peer: int, message: dict) -> dict:
        """A message VK cut down for the bot, read again in full."""
        try:
            found = await self.call("messages.getByConversationMessageId", peer_id=peer, group_id=self.group_id,
                                    conversation_message_ids=message.get("conversation_message_id"))
            return found["items"][0]
        except (ApiError, ConnectionError, KeyError, IndexError, TypeError):
            return message

    async def _title(self, peer: int) -> str:
        """A chat's name, which VK tells only a community that is the chat's administrator."""
        if peer not in self.titles:
            try:
                found = await self.call("messages.getConversationsById", peer_ids=peer, group_id=self.group_id)
                self.titles[peer] = str(found["items"][0]["chat_settings"]["title"])
            except (ApiError, KeyError, IndexError, TypeError):
                self.titles[peer] = ""
            except ConnectionError:
                return ""
        return self.titles[peer]

    async def _forwarded(self, messages: Any, room: int) -> list[dict]:
        """Forwarded messages as the protocol's `forward` segments, each
        followed by what that message held; never as the sender's own words."""
        segments: list[dict] = []
        for message in (messages if isinstance(messages, list) else [])[:MAX_FORWARDED]:
            if not isinstance(message, dict):
                continue
            author = int(message.get("from_id") or 0)
            segments.append({"type": "forward", "name": await self._name(str(author)) if author > 0 else ""})
            # A mention of the bot inside a forward was someone else's call, long ago.
            text = _readable(self._mention_re().sub("", str(message.get("text") or ""))).strip()
            if text:
                segments.append({"type": "text", "text": text})
            for attachment in _attached(message):
                segment, used = await self._attachment(attachment, room)
                segments.append(segment)
                room -= used
        return segments

    def _mention_re(self) -> re.Pattern:
        names = [f"club{self.group_id}", f"public{self.group_id}"]
        if self.screen_name:
            names.append(re.escape(self.screen_name))
        alt = "|".join(names)
        return re.compile(rf"\[(?:{alt})\|[^\]]*\]|@(?:{alt})\b(?:\s*\([^)]*\))?", re.IGNORECASE)

    async def _name(self, uid: str) -> str:
        if uid in self.names:
            return self.names[uid]
        try:
            users = await self.call("users.get", user_ids=uid)
            user = (users or [{}])[0]
            name = plain_name(" ".join(filter(None, (user.get("first_name"), user.get("last_name")))), uid)
        except (ApiError, ConnectionError, Refused, IndexError, AttributeError):
            name = uid
        self.names[uid] = name
        return name

    async def _attachment(self, attachment: dict, room: int) -> tuple[dict, int]:
        """The segment for one attachment, and how much of `room` its picture took."""
        kind = str(attachment.get("type") or "")
        body = attachment.get(kind) if isinstance(attachment.get(kind), dict) else {}
        if kind in ("photo", "graffiti", "sticker") or kind == "doc" and body.get("type") in DOC_PICTURES:
            data = await self._picture(_picture_url(kind, body), room)
            if data:
                return {"type": "image", "b64": base64.b64encode(data).decode(),
                        **({"sticker": True} if kind == "sticker" else {})}, len(data)
            return media("sticker" if kind == "sticker" else "photo"), 0
        if kind == "audio_message":
            return media("voice", transcript=body.get("transcript")), 0
        if kind == "video":
            return media("video"), 0
        if kind == "doc":
            return media("file", name=body.get("title")), 0
        if kind == "audio":
            return media("file", name=" - ".join(filter(None, (body.get("artist"), body.get("title"))))), 0
        if kind == "poll":
            return poll_note(body.get("question"), [a.get("text") for a in body.get("answers") or []]), 0
        notes = {"wall": ("shared a post", "text"), "wall_reply": ("shared a comment", "text"),
                 "link": ("sent a link", "title", "url"), "market": ("shared a product", "title"),
                 "geo": ("shared a location", "title"), "gift": ("sent a gift",)}
        what, *fields = notes.get(kind) or ("sent an attachment",)
        said = ", ".join(_readable(str(body[f])) for f in fields if body.get(f))[:MAX_NOTE]
        return {"type": "text", "text": f"({what}{': ' + said if said else ''})"}, 0

    async def _picture(self, url: str, room: int) -> bytes:
        """The picture, or nothing when it cannot be fetched or is over `room` bytes."""
        data = bytearray()
        if not url:
            return b""
        try:
            async with self.client.stream("GET", url, follow_redirects=True) as response:
                # A file VK does not hand out is answered with a page.
                if response.status_code >= 400 or response.headers.get("content-type", "").startswith("text/"):
                    return b""
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > room:
                        return b""
        except httpx.HTTPError:
            return b""
        return bytes(data)

    def target(self, delivery: dict) -> str:
        handle = str(delivery.get("reply_handle") or delivery.get("conversation_id") or "")
        if not handle.lstrip("-").isdigit():
            raise Unsupported()
        return handle

    async def typing(self, target: str) -> None:
        await self.call("messages.setActivity", peer_id=target, type="typing")

    async def send(self, target: str, items: list) -> int:
        sent = 0
        for item in items:
            await self.pace(target, item)
            try:
                if item.get("type") == "image" and item.get("b64"):
                    attachment = await self._upload(target, base64.b64decode(item["b64"]))
                    await self.call("messages.send", peer_id=target, random_id=_random_id(),
                                    attachment=attachment)
                elif item.get("type") == "text" and str(item.get("text") or "").strip():
                    mention = raw_id(item.get("mention_user_id"), self.kind)
                    text = str(item["text"])
                    if int(target) >= CHAT_PEER:
                        # A word joiner inside keeps "@all" and "*all*" readable and calls nobody.
                        text = LOUD.sub("\\1\u2060", text)
                    for i, piece in enumerate(split_text(text, MAX_TEXT - MAX_NAME - 20)):
                        if i == 0 and mention.isdigit():
                            name = re.sub(r"[\[\]|]", "", self.names.get(mention, "") or f"id{mention}")
                            piece = f"[id{mention}|{name[:MAX_NAME]}] {piece}"
                        await self.call("messages.send", peer_id=target, random_id=_random_id(),
                                        message=piece)
                else:
                    continue
            except (ConnectionError, Refused, ApiError, ValueError) as exc:
                if not send_failed(self.kind, item, exc, sent,
                                   final=isinstance(exc, ApiError) and exc.code in CANNOT_SEND):
                    break
                continue
            sent += 1
        return sent

    async def _upload(self, peer: str, data: bytes) -> str:
        server = await self.call("photos.getMessagesUploadServer", peer_id=peer)
        try:
            response = await self.client.post(str(server["upload_url"]),
                                              files={"photo": (_filename(data), data)})
            uploaded = response.json()
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise ConnectionError("photo upload failed") from None
        if not uploaded.get("photo") or uploaded.get("photo") == "[]":
            raise ConnectionError("photo upload failed")
        saved = await self.call("photos.saveMessagesPhoto", photo=uploaded["photo"],
                                server=uploaded.get("server"), hash=uploaded.get("hash"))
        try:
            photo = saved[0]
            key = f"_{photo['access_key']}" if photo.get("access_key") else ""
            return f"photo{photo['owner_id']}_{photo['id']}{key}"
        except (IndexError, KeyError, TypeError):
            raise ConnectionError("photo save failed") from None

    async def close(self) -> None:
        await self.client.aclose()


def _refusal(exc: ApiError) -> Exception:
    if exc.code == 100 and "longpoll" in exc.text.replace(" ", "").lower():
        return Refused("long_poll_off")
    if exc.code in NO_RIGHTS:
        return Refused("token_rights_missing")
    return ConnectionError(str(exc))


def _readable(text: str) -> str:
    """[id42|Alex] and [club7|@shop] become @Alex and @shop, and escaped signs themselves."""
    text = re.sub(r"\[(?:id|club|public)\d+\|@?([^\]]*)\]", r"@\1", text)
    return re.sub(r"&(?:lt|gt|quot|amp);|<br>", lambda m: ESCAPED[m.group()], text)


def _attached(message: dict) -> list[dict]:
    """The attachments, and a location, which VK puts beside them."""
    geo = message.get("geo")
    place = (geo.get("place") if isinstance(geo.get("place"), dict) else {}) if isinstance(geo, dict) else None
    return [*(message.get("attachments") or []), *([{"type": "geo", "geo": place}] if place is not None else [])]


def _picture_url(kind: str, body: dict) -> str:
    """The largest copy; a sticker's on a plain background, which any model reads."""
    if kind == "doc":
        sizes = (((body.get("preview") or {}).get("photo") or {}).get("sizes")) or []
        sizes = [{**size, "url": size.get("src")} for size in sizes]
    else:
        sizes = body.get("images_with_background") or body.get("images") or body.get("sizes") or []
    best = max((s for s in sizes if s.get("url")), default={},
               key=lambda s: int(s.get("width") or 0) * int(s.get("height") or 0))
    return str(best.get("url") or body.get("url") or "")


def _random_id() -> int:
    # Lets VK drop a duplicate if a request is retried.
    return random.randint(1, 2**31 - 1)


def _filename(data: bytes) -> str:
    if data.startswith(b"\x89PNG"):
        return "image.png"
    if data.startswith(b"GIF8"):
        return "image.gif"
    return "image.jpg"
