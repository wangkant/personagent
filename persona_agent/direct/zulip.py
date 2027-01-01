"""Zulip through its REST API (https://zulip.com/api/): an event queue
long-polled with GET /events in, POST /messages out, as a Generic bot."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from .base import (MAX_INLINE_IMAGE_BYTES, TYPING_CALL_MAX_S, Client, Platform, Refused, Unsupported,
                   backoff_sleep, has_content, media, plain_name, raw_id, send_failed, split_text)
from ..storage import load_rebuildable_json, save_state_text

logger = logging.getLogger("personagent.direct.zulip")

# Zulip's documented fallback when register does not say.
LONGPOLL_S = 90
# The server default; register's max_message_length overrides it.
MAX_TEXT = 10000
MAX_NAME = 100
MAX_IMAGES = 4
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
DEACTIVATED = {"USER_DEACTIVATED", "REALM_DEACTIVATED"}
# The place a reply goes no longer takes messages.
GONE = {"STREAM_DOES_NOT_EXIST"}
UPLOAD = re.compile(r"(!?)\[([^\]]*)\]\((/user_uploads/(\d+)/([^)\s]+))\)")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")
VIDEO_EXT = (".mp4", ".webm", ".mov", ".mkv")
# A quoted or forwarded message. Its header is a silent mention of the author and, on the same line,
# a link to the message; the words between them, and their order, follow the sender's language. Of
# several quoted at once, one by the author of the one before has no header.
QUOTE = re.compile(r"^(?:@_\*\*([^*|\n]*)\|(\d+)\*\*([^\n]*\]\([^\n]*)\n)?"
                   r"(`{3,}|~{3,})quote\n(.*?)\n\4[ \t]*(?:\n|$)", re.DOTALL | re.MULTILINE)
# Mentions of people, user groups and channels as they stand in a message's source.
PERSON = re.compile(r"@_?\*\*([^*|\n]+)(?:\|\d+)?\*\*")
GROUP = re.compile(r"@_?\*([^*\n]+)\*")
CHANNEL = re.compile(r"#\*\*([^*\n]+)\*\*")
# Mentions that notify a whole channel, topic or user group.
LOUD = re.compile(r"@(?=\*\*(?:all|everyone|channel|stream|topic)\*\*|\*[^*\s][^*\n]*\*(?!\*))")
# The realm of Zulip's own Notification Bot and its like.
SYSTEM_REALM = "zulipinternal"
# Zulip's documented start of the ![name](link) form, which shows the picture without its link.
IMAGE_SYNTAX_LEVEL = 437
# Clients keep the typing sign for 45 seconds; register says how often to repeat it.
TYPING_AGAIN_S = 10.0
# A queue ends ten minutes after the last poll. What came later is read from the
# history: how many messages are asked for, how many of them from channels are
# handed over, and how far back (the agent takes a day).
CATCH_UP = 1000
CATCH_UP_ROOMS = 100
CATCH_UP_S = 86_000


class QueueGone(Exception):
    """The server dropped the event queue; register a new one."""


class ApiError(ConnectionError):
    def __init__(self, path: str, status: int, code: str):
        super().__init__(f"{path}: {status} {code}")
        self.status, self.code = status, code


def site_url(raw: Any) -> str:
    parts = urlsplit(str(raw or "").strip())
    return f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/')}" if parts.netloc else ""


class Zulip(Platform):
    kind = "zulip"

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, state: Path | None = None):
        super().__init__(values)
        self.state_path = state
        # The last message read, kept between runs.
        self.read_upto = (load_rebuildable_json(state, lambda d: int(d["read_upto"])) if state else None) or 0
        self._saved = self.read_upto
        self.newest = 0
        self.site = site_url(values.get("zulip_site"))
        self.auth = httpx.BasicAuth(str(values.get("zulip_email") or "").strip(),
                                    str(values.get("zulip_api_key") or "").strip())
        self.client = client or Client(timeout=30)
        self.full_name = ""
        self.names: dict[str, str] = {}
        self.bots: dict[str, bool] = {}
        self.signs: dict[str, float] = {}
        self.typing_again_s = TYPING_AGAIN_S
        self.queue_id = ""
        self.longpoll_s = LONGPOLL_S
        self.max_text = MAX_TEXT
        self.feature_level: int | None = None

    async def call(self, method: str, path: str, *, timeout: float | None = None, **kwargs) -> dict:
        """One API call, waiting out rate limits; the key never reaches a log."""
        for _ in range(5):
            try:
                response = await self.client.request(
                    method, f"{self.site}/api/v1{path}", auth=self.auth,
                    headers={"User-Agent": "personagent"},
                    **({"timeout": timeout} if timeout else {}), **kwargs)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{path}: {type(exc).__name__}") from None
            try:
                answer = response.json()
            except ValueError:
                answer = None
            status = response.status_code
            if not isinstance(answer, dict):
                answer = {}
            code = str(answer.get("code") or "")
            if status == 429 or code == "RATE_LIMIT_HIT":
                await asyncio.sleep(_retry_after(answer, response))
                continue
            if "result" not in answer:
                if status >= 500:
                    raise ConnectionError(f"{path}: {status}")
                # Something answered, but not a Zulip server.
                raise Refused("not_zulip_site")
            if answer.get("result") == "success":
                return answer
            if code == "BAD_EVENT_QUEUE_ID":
                raise QueueGone()
            if code in DEACTIVATED:
                raise Refused("account_deactivated")
            if status == 401 or code in ("UNAUTHORIZED", "INVALID_API_KEY"):
                raise Refused("token_rejected")
            raise ApiError(path, status, code)
        raise ConnectionError(f"{path}: rate limited")

    async def check(self) -> str:
        parts = urlsplit(self.site)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            raise Refused("not_zulip_site")
        # Basic auth sends the key as it is, so only https off this computer.
        if parts.scheme != "https" and parts.hostname not in LOCAL_HOSTS:
            # Named as Stoat names it; the page's https_required is about model services.
            raise Refused("insecure_address")
        me = await self.call("GET", "/users/me")
        if not me.get("is_bot"):
            # A person's own key would make the character answer their private messages.
            raise Refused("not_a_bot")
        self.bot_id = str(me.get("user_id") or "")
        self.full_name = str(me.get("full_name") or "")
        if not self.bot_id:
            raise Refused("not_zulip_site")
        return plain_name(self.full_name, me.get("email"), self.bot_id)

    async def _register(self) -> int:
        try:
            answer = await self.call("POST", "/register", data={
                "event_types": json.dumps(["message"]),
                "fetch_event_types": json.dumps(["realm", "message"]),
                "all_public_streams": "false", "apply_markdown": "false",
                "client_gravatar": "true"})
        except ApiError as exc:
            if 400 <= exc.status < 500:
                # An incoming-webhook bot may send but not read.
                raise Refused("wrong_bot_type") from None
            raise
        self.queue_id = str(answer.get("queue_id") or "")
        if not self.queue_id:
            raise ConnectionError("register: no queue")
        self.longpoll_s = float(answer.get("event_queue_longpoll_timeout_seconds") or LONGPOLL_S)
        self.max_text = int(answer.get("max_message_length") or MAX_TEXT)
        self.feature_level = int(answer.get("zulip_feature_level") or 0)
        self.typing_again_s = float(answer.get("server_typing_started_wait_period_milliseconds")
                                    or TYPING_AGAIN_S * 1000) / 1000
        self.newest = int(answer.get("max_message_id") or 0)
        self.read_upto = self.read_upto or self.newest
        return int(answer.get("last_event_id", -1))

    async def run(self, on_event, connected) -> None:
        await self.check()
        last, failures, lost, pending = -1, 0, 0, True
        while True:
            try:
                if not self.queue_id:
                    last = await self._register()
                    if pending:
                        connected()
                        pending = False
                    with self.reading():
                        await self._catch_up(on_event)
                answer = await self.call("GET", "/events", timeout=self.longpoll_s + 15, params={
                    "queue_id": self.queue_id, "last_event_id": last})
            except QueueGone:
                self.queue_id = ""
                if lost:
                    await backoff_sleep(lost)   # a queue lost again at once: slow down
                lost += 1
                continue
            except ConnectionError as exc:
                if isinstance(exc, ApiError):
                    self.queue_id = ""      # a queue the server will not serve: start a new one
                failures = await self._drop(exc, failures)
                pending = True
                continue
            if pending:
                connected()     # back after a drop
                pending = False
            failures, lost = 0, 0
            with self.reading():
                for item in answer.get("events") or []:
                    last = max(last, int(item.get("id", last)))
                    if item.get("type") == "message" and isinstance(item.get("message"), dict):
                        await self._receive(item["message"], item.get("flags") or [], on_event)
                self._save()

    async def _receive(self, message: dict, flags: list, on_event) -> None:
        self.read_upto = max(self.read_upto, int(message.get("id") or 0))
        event = await self.digest(self.event(message, flags))
        if event:
            await on_event(event, event["reply_handle"])

    def _save(self) -> None:
        if self.state_path and self.read_upto != self._saved:
            save_state_text(self.state_path, json.dumps({"read_upto": self.read_upto}))
            self._saved = self.read_upto

    async def _catch_up(self, on_event) -> None:
        """Hand over what came while no queue was open: every direct message, and the latest in channels."""
        if self.read_upto >= self.newest:
            return
        try:
            answer = await self.call("GET", "/messages", params={
                "anchor": "newest", "num_before": CATCH_UP, "num_after": 0,
                "apply_markdown": "false", "client_gravatar": "true"})
        except ConnectionError as exc:
            logger.warning("zulip: missed messages were not read (%s)", exc)
            return
        oldest = time.time() - CATCH_UP_S
        # What came after `newest` is in the queue.
        missed = [m for m in answer.get("messages") or []
                  if self.read_upto < int(m.get("id") or 0) <= self.newest and int(m.get("timestamp") or 0) >= oldest]
        rooms = [m["id"] for m in missed if m.get("type") == "stream"]
        skipped = set(rooms[:-CATCH_UP_ROOMS])
        for message in missed:
            if message["id"] not in skipped:
                await self._receive(message, message.get("flags") or [], on_event)
        self._save()

    async def _drop(self, exc: Exception, failures: int) -> int:
        logger.warning("zulip: %s", exc)
        self.dropped(exc)
        await backoff_sleep(failures)
        return failures + 1

    async def event(self, message: dict, flags: list) -> dict | None:
        uid = str(message.get("sender_id") or "")
        if not uid or uid == self.bot_id or message.get("sender_realm_str") == SYSTEM_REALM \
                or await self._is_bot(uid):
            return None
        name = plain_name(message.get("sender_full_name"), message.get("sender_email"), uid)
        self.names[uid] = name
        text, quotes = _quotes(str(message.get("content") or ""))
        segments: list[dict] = []
        addressed = "mentioned" in flags
        called = False
        if self.bot_id:
            mine = re.compile(r"@_?\*\*" + re.escape(self.full_name) + r"(\|" + self.bot_id + r")?\*\*"
                              if self.full_name else r"@_?\*\*[^*|]*\|" + self.bot_id + r"\*\*")
            called = addressed and bool(mine.search(text))
            text = mine.sub("", text)
        if quotes and text.strip():
            # An answer to the first message quoted, or to the bot's own among them.
            answered = next((q for q in quotes if q["sender_id"] == self.bot_id), quotes[0])
            quotes.remove(answered)
            addressed = addressed or answered["sender_id"] == self.bot_id
            said = _readable(UPLOAD.sub(r"[\2]", answered["text"])).strip()
            segments.append({"type": "reply", **answered, "text": said})
        if called:
            segments.append({"type": "mention", "user_id": self.bot_id, "name": self.full_name})
        text, held, room = await self._content(text, MAX_INLINE_IMAGE_BYTES)
        segments += held
        # The other quotes, or all of them without a word of the sender's own, are passed on.
        passed_on = []
        for quote in quotes:
            said, held, room = await self._content(quote["text"], room)
            segments += [{"type": "forward", "name": quote["sender_name"]}, *held]
            passed_on.append(said)
        text = text or "\n".join(filter(None, passed_on))
        if not has_content(segments, self.bot_id):
            return None
        if message.get("type") == "stream":
            stream = str(message.get("stream_id") or "")
            if not stream:
                return None
            topic = str(message.get("subject") or message.get("topic") or "")
            conversation, handle, is_dm = stream, f"stream/{stream}/{topic}", False
            place = f"#{message.get('display_recipient') or stream}"
        else:
            people = message.get("display_recipient")
            ids = sorted({str(p.get("id")) for p in people if isinstance(p, dict) and p.get("id") is not None}
                         if isinstance(people, list) else set()) or [uid]
            others = [i for i in ids if i != self.bot_id] or [uid]
            is_dm = len(others) == 1
            conversation = ",".join(ids)
            handle = "dm/" + ",".join(others)
            place = ", ".join(str(p.get("full_name")) for p in people or []
                              if isinstance(p, dict) and str(p.get("id")) in others and p.get("full_name"))
            addressed = addressed or is_dm
        return {"conversation_type": "dm" if is_dm else "group",
                **({} if is_dm else {"conversation_id": conversation, "conversation_name": place}),
                "sender_id": uid, "sender_name": name, "message_id": str(message.get("id")),
                "sent_at": int(message.get("timestamp") or 0), "addressed": addressed,
                "text": text, "segments": segments, "reply_handle": handle}

    async def _content(self, text: str, room: int) -> tuple[str, list[dict], int]:
        """A text as it reads, its segments with the files linked in it, and what they left of `room`."""
        images, files = [], []
        for _, label, _, realm, rest in UPLOAD.findall(text):
            if rest.lower().endswith(IMAGE_EXT) and len(images) < MAX_IMAGES:
                images.append((realm, rest))
            else:
                files.append((label or rest.rsplit("/", 1)[-1], rest.lower()))
        # An upload's link is dropped: the model reads it as the media below.
        text = re.sub(r"[ \t]+", " ", _readable(UPLOAD.sub("", text))).strip()
        segments: list[dict] = [{"type": "text", "text": text}] if text else []
        for realm, rest in images:
            data = await self._image(realm, rest, room)
            room -= len(data)
            segments.append({"type": "image", "b64": base64.b64encode(data).decode()} if data else media("photo"))
        for label, kind in files:
            segments.append(media("photo") if kind.endswith(IMAGE_EXT) else media("video")
                            if kind.endswith(VIDEO_EXT) else media("file", name=label))
        return text, segments, room

    async def _is_bot(self, uid: str) -> bool:
        """Message events do not say; two bots answering each other would never stop."""
        if uid not in self.bots:
            try:
                user = (await self.call("GET", f"/users/{uid}")).get("user") or {}
            except (ConnectionError, Refused, QueueGone):
                return False
            self.bots[uid] = bool(user.get("is_bot"))
        return self.bots[uid]

    async def _image(self, realm: str, rest: str, room: int) -> bytes:
        """The picture, or nothing when it cannot be fetched or is over `room` bytes."""
        data = bytearray()
        try:
            # A short-lived link that needs no key, fetched at once and never passed on.
            answer = await self.call("GET", f"/user_uploads/{realm}/{rest}")
            link = str(answer.get("url") or "")
            if not link:
                return b""
            if link.startswith("/"):
                link = self.site + link
            async with self.client.stream("GET", link, follow_redirects=True) as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > room:
                        return b""
        except (ConnectionError, Refused, QueueGone, httpx.HTTPError):
            return b""
        return bytes(data)

    def target(self, delivery: dict) -> str:
        handle = str(delivery.get("reply_handle") or "")
        if not handle.startswith(("stream/", "dm/")):
            raise Unsupported()
        return handle

    def _where(self, target: str) -> dict:
        kind, _, rest = target.partition("/")
        if kind == "stream":
            stream, _, topic = rest.partition("/")
            return {"type": "stream", "to": stream, "topic": topic}
        ids = [int(i) for i in rest.split(",") if i.strip().isdigit()]
        legacy = self.feature_level is not None and self.feature_level < 174
        return {"type": "private" if legacy else "direct", "to": json.dumps(ids)}

    async def _sign(self, target: str, op: str) -> None:
        where = self._where(target)
        if where["type"] == "stream":
            where = {"type": "stream", "stream_id": where["to"], "topic": where["topic"]}
        await self.call("POST", "/typing", data={**where, "op": op})

    async def typing(self, target: str) -> None:
        now = time.monotonic()
        if now - self.signs.get(target, float("-inf")) < self.typing_again_s:
            return
        self.signs[target] = now
        await self._sign(target, "start")

    async def typing_done(self, target: str) -> None:
        # A message does not take the sign down; without this it stays for 45 seconds.
        if self.signs.pop(target, None) is not None:
            await self._sign(target, "stop")

    async def send(self, target: str, items: list) -> int:
        try:
            return await self._send(target, items)
        finally:
            try:
                await asyncio.wait_for(self.typing_done(target), TYPING_CALL_MAX_S)
            except (ConnectionError, Refused, QueueGone, asyncio.TimeoutError):
                logger.debug("zulip: the typing sign was left to fade")

    async def _send(self, target: str, items: list) -> int:
        where = self._where(target)
        sent = 0
        for item in items:
            await self.pace(target, item)
            try:
                if item.get("type") == "image" and item.get("b64"):
                    data = base64.b64decode(item["b64"])
                    name, mime = _image_name(data)
                    uploaded = await self.call("POST", "/user_uploads", files={"filename": (name, data, mime)})
                    link = str(uploaded.get("url") or uploaded.get("uri") or "")
                    if not link:
                        raise ConnectionError("user_uploads: no url")
                    mark = "!" if (self.feature_level or 0) >= IMAGE_SYNTAX_LEVEL else ""
                    await self.call("POST", "/messages", data={**where, "content": f"{mark}[{name}]({link})"})
                elif item.get("type") == "text" and str(item.get("text") or "").strip():
                    mention = raw_id(item.get("mention_user_id"), self.kind)
                    name = re.sub(r"[*|]", "", self.names.get(mention, ""))[:MAX_NAME]
                    lead = f"@**{name}|{mention}** " if mention.isdigit() and name else ""
                    # Silent, so a channel is never notified as a whole, nor the message refused for trying.
                    text = LOUD.sub("@_", str(item["text"]))
                    for i, piece in enumerate(split_text(text, self.max_text - MAX_NAME - 20)):
                        await self.call("POST", "/messages", data={
                            **where, "content": (lead if i == 0 else "") + piece})
                else:
                    continue
            except (ConnectionError, Refused, QueueGone, ValueError) as exc:
                if not send_failed(self.kind, item, exc, sent,
                                   final=isinstance(exc, ApiError) and exc.code in GONE):
                    break
                continue
            sent += 1
        return sent

    async def close(self) -> None:
        if self.queue_id:
            try:
                await self.call("DELETE", "/events", timeout=5, data={"queue_id": self.queue_id})
            except (ConnectionError, Refused, QueueGone):
                logger.debug("zulip: the event queue was left to expire")
            self.queue_id = ""
        await self.client.aclose()


def _quotes(text: str) -> tuple[str, list[dict]]:
    """The sender's own words, and the messages quoted among them."""
    own, quotes, at = "", [], 0
    for match in QUOTE.finditer(text):
        name, uid, header, _, said = match.groups()
        between = text[at:match.start()]
        if uid is None:
            if not quotes or between.strip():
                continue        # a block the sender typed
            name, uid, header = quotes[-1]["sender_name"], quotes[-1]["sender_id"], ""
        near = re.search(r"/near/(\d+)", header)
        quotes.append({"message_id": near.group(1) if near else "", "text": said,
                       "sender_id": uid, "sender_name": name})
        own += between
        at = match.end()
    return own + text[at:], quotes


def _readable(text: str) -> str:
    """Mentions and channel links the way Zulip shows them."""
    text = PERSON.sub(r"@\1", text)
    return CHANNEL.sub(lambda m: "#" + m.group(1).replace(">", " > "), GROUP.sub(r"@\1", text))


def _retry_after(answer: dict, response: httpx.Response) -> float:
    try:
        wait = float(answer.get("retry-after") or response.headers.get("retry-after") or 5)
    except ValueError:
        wait = 5.0
    return min(max(wait, 0.0), 300.0)


def _image_name(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\x89PNG"):
        return "image.png", "image/png"
    if data.startswith(b"\xff\xd8"):
        return "image.jpg", "image/jpeg"
    if data.startswith(b"GIF8"):
        return "image.gif", "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image.webp", "image/webp"
    return "image.png", "image/png"
