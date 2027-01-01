"""Stoat, formerly Revolt (https://developers.stoat.chat): Bonfire events over
a WebSocket in, POST /channels/{id}/messages out, images through Autumn."""
from __future__ import annotations

import asyncio
import base64
import collections
import json
import logging
import re
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from .base import (MAX_INLINE_IMAGE_BYTES, Client, Platform, Refused, Unsupported, backoff_sleep, send_failed,
                   has_content, media, plain_name, raw_id, split_text, tagged_segments)
from ..storage import load_rebuildable_json, save_state_text

logger = logging.getLogger("personagent.direct.stoat")

API = "https://api.stoat.chat"
MAX_TEXT = 2000
# The docs ask for a Ping every 10 to 30 seconds.
PING_S = 20
# How long a server's "the owner is a member here" answer is trusted.
ROOM_TTL_S = 600
# Bonfire errors and REST error types that mean the token is no good.
BAD_TOKEN = {"InvalidSession", "InvalidToken", "NotAuthenticated", "OnboardingNotFinished"}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
ULID_DIGITS = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
# A custom emoji, a channel and a person as they stand in a message's text.
EMOJI = re.compile(rf":([{ULID_DIGITS}]{{26}}):")
CHANNEL = re.compile(r"<#(\w+)>")
PERSON = re.compile(r"<@(\w+)>")
# Without the right to call everybody the server refuses the whole message.
LOUD = re.compile(r"@(?=everyone|online)")
# The longest slowmode wait before the rest of a reply is given up.
SLOWMODE_MAX_S = 30
# Unknown names looked up for one message.
MAX_LOOKUPS = 5
# A new connection is not told what it missed, so the chats with something new are read:
# how many, how many messages of each, and how far back (the agent takes a day).
CATCH_UP_CHATS = 50
CATCH_UP_DM, CATCH_UP_ROOM = 100, 30
CATCH_UP_S = 86_000
# The server records a channel's last message up to 30 s late, so the chats
# spoken in last are read whatever it says.
RECENT_CHATS = 10


class HTTPStatus(ConnectionError):
    def __init__(self, label: str, status: int):
        super().__init__(f"{label}: {status}")
        self.status = status


class Slowmode(ConnectionError):
    """The channel lets each member write only so often."""

    def __init__(self, seconds: float):
        super().__init__(f"slowmode: {seconds:.0f} s left")
        self.seconds = seconds


def ulid_at(seconds: float) -> str:
    """The lowest id a message written at that time can have."""
    ms, digits = int(seconds * 1000), ""
    for _ in range(10):
        ms, digit = divmod(ms, 32)
        digits = ULID_DIGITS[digit] + digits
    return digits + "0" * 16


def split_utf8(text: str, limit: int) -> list[str]:
    """`split_text` by UTF-8 bytes, which is how the server counts a message's length."""
    todo, pieces = split_text(text, limit)[::-1], []
    while todo:
        piece = todo.pop()
        size = len(piece.encode("utf-8", "replace"))
        if size <= limit:
            pieces.append(piece)
        else:
            todo += split_text(piece, limit * len(piece) // size)[::-1]
    return pieces


def ulid_seconds(ulid: str) -> int:
    """Stoat ids are ULIDs: the first ten digits are the creation time in ms."""
    ms = 0
    try:
        for char in str(ulid)[:10].upper():
            ms = ms * 32 + ULID_DIGITS.index(char)
    except ValueError:
        return 0
    return ms // 1000 if len(str(ulid)) >= 10 else 0


def image_type(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\xff\xd8"):
        return "image.jpg", "image/jpeg"
    if data.startswith(b"GIF8"):
        return "image.gif", "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image.webp", "image/webp"
    return "image.png", "image/png"


class Stoat(Platform):
    kind = "stoat"

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, connect=None,
                 state: Path | None = None):
        super().__init__(values)
        self.state_path = state
        # The last message read and the chats spoken in last, kept between runs.
        saved = (load_rebuildable_json(state, dict) if state else None) or {}
        self.read_upto = str(saved.get("read_upto") or "")
        self.recent = [str(chat) for chat in saved.get("chats") or []]
        self.token = str(values.get("stoat_token") or "")
        self.api = str(values.get("stoat_api") or API).rstrip("/")
        self.client = client or Client(timeout=30)
        self._connect = connect
        self.owner_id = ""
        self.own_names: list[str] = []
        self.max_text = MAX_TEXT
        self.root: dict | None = None
        self.channels: dict[str, dict] = {}
        self.users: dict[str, dict] = {}
        self.servers: dict[str, str] = {}
        self.emoji: dict[str, str] = {}
        self.socket: Any = None
        self.rooms: dict[str, tuple[bool, float]] = {}
        self.mine: collections.deque = collections.deque(maxlen=500)

    # ------------------------------------------------------------ rest

    def _headers(self) -> dict:
        return {"X-Bot-Token": self.token}

    async def request(self, method: str, url: str, label: str, **kwargs) -> Any:
        """One call, waiting out a 429 and an empty bucket; the token never reaches a log."""
        for _ in range(5):
            try:
                response = await self.client.request(method, url, headers={
                    **self._headers(), **kwargs.get("headers", {})},
                    **{k: v for k, v in kwargs.items() if k != "headers"})
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{label}: {type(exc).__name__}") from None
            try:
                answer = response.json() if response.content else None
            except ValueError:
                answer = None
            error = answer.get("type") if isinstance(answer, dict) else None
            if error == "InSlowmode":
                raise Slowmode(float(answer.get("retry_after") or 1))
            if response.status_code == 429:
                wait = answer.get("retry_after") if isinstance(answer, dict) else None
                wait = wait if wait is not None else response.headers.get("x-ratelimit-reset-after") or 3000
                await asyncio.sleep(float(wait) / 1000)
                continue
            if response.status_code == 401 or error in BAD_TOKEN:
                raise Refused("token_rejected")
            if response.status_code >= 400:
                raise HTTPStatus(f"{label} {error or ''}".strip(), response.status_code)
            if response.headers.get("x-ratelimit-remaining") == "0":
                # The bucket is empty: wait for it rather than earn a 429.
                await asyncio.sleep(float(response.headers.get("x-ratelimit-reset-after") or 0) / 1000)
            return answer
        raise ConnectionError(f"{label}: rate limited")

    async def rest(self, method: str, path: str, **kwargs) -> Any:
        return await self.request(method, self.api + path, path.split("/")[1], **kwargs)

    async def _root(self) -> dict:
        """The API root names the events and file servers, so self-hosted instances work."""
        if self.root is not None:
            return self.root
        parts = urlsplit(self.api)
        if parts.scheme != "https" and (parts.hostname or "") not in LOCAL_HOSTS:
            raise Refused("insecure_address")
        try:
            response = await self.client.get(self.api + "/")
            root = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ConnectionError(f"root: {type(exc).__name__}") from None
        if response.status_code >= 400 or not isinstance(root, dict) or not root.get("ws"):
            raise ConnectionError(f"root: {response.status_code}")
        limits = ((root.get("features") or {}).get("limits") or {}).get("default") or {}
        if isinstance(limits.get("message_length"), int) and limits["message_length"] > 100:
            self.max_text = limits["message_length"]
        self.root = root
        return root

    def _autumn(self) -> str:
        autumn = ((self.root or {}).get("features") or {}).get("autumn") or {}
        return str(autumn.get("url") or "").rstrip("/") if autumn.get("enabled") else ""

    async def check(self) -> str:
        await self._root()
        me = await self.rest("GET", "/users/@me")
        if not isinstance(me, dict) or not me.get("bot"):
            # A person's session token: this connects bots only.
            raise Refused("token_rejected")
        self.bot_id = str(me["_id"])
        self.users[self.bot_id] = me
        self.owner_id = str((me.get("bot") or {}).get("owner") or "")
        self.own_names = [n.lower() for n in (me.get("display_name"), me.get("username")) if n]
        return plain_name(me.get("display_name"), me.get("username"), self.bot_id)

    # ------------------------------------------------------------ events

    async def _open(self, url: str):
        if self._connect is not None:
            return await self._connect(url)
        import websockets

        return await websockets.connect(url, max_size=None, open_timeout=30)

    async def run(self, on_event, connected) -> None:
        await self.check()
        ws = str(self.root["ws"])
        url = ws + ("&" if "?" in ws else "?") + "version=1&format=json"
        failures = 0
        while True:
            cause = None
            try:
                if await self._session(url, on_event, connected):
                    failures = 0
                logger.warning("stoat: the events connection closed")
            except Refused:
                raise
            except Exception as exc:
                logger.warning("stoat: events connection dropped (%s)", type(exc).__name__)
                cause = exc
            self.dropped(cause)
            await backoff_sleep(failures)
            failures += 1

    async def _session(self, url: str, on_event, connected) -> bool:
        """One connection until it closes; True if it got as far as Ready."""
        socket = self.socket = await self._open(url)
        state = {"ready": False}
        inbox: asyncio.Queue = asyncio.Queue()
        ponged = asyncio.Event()
        ponged.set()

        async def ping() -> None:
            while True:
                await asyncio.sleep(PING_S)
                if not ponged.is_set():
                    await socket.close()        # no Pong: a dead connection
                    return
                ponged.clear()
                await socket.send(json.dumps({"type": "Ping", "data": int(time.time() * 1000)}))

        async def work() -> None:
            # Beside the reading: a slow picture or a limit waited out must not cost the connection its Pong.
            try:
                while (frame := await inbox.get()) is not None:
                    with self.reading():
                        await self._frame(frame, state, ponged, on_event, connected)
            except Exception:
                await socket.close()
                raise

        pinger, worker = None, asyncio.create_task(work())
        try:
            # Sent as a frame, not in the URL, so the token is never part of an address.
            await socket.send(json.dumps({"type": "Authenticate", "token": self.token}))
            pinger = asyncio.create_task(ping())
            async for raw in socket:
                frame = json.loads(raw)
                for item in (frame.get("v") or []) if frame.get("type") == "Bulk" else [frame]:
                    if not isinstance(item, dict):
                        continue
                    if item.get("type") in ("Pong", "Error", "Logout"):
                        await self._frame(item, state, ponged, on_event, connected)
                    else:
                        inbox.put_nowait(item)
            inbox.put_nowait(None)
            await worker
        finally:
            self.socket = None
            worker.cancel()
            if pinger is not None:
                pinger.cancel()
            await socket.close()
        return state["ready"]

    async def _frame(self, frame: dict, state: dict, ponged, on_event, connected) -> None:
        kind = frame.get("type")
        if kind == "Pong":
            ponged.set()
        elif kind == "Error":
            # The server sends {"data": {"type": ...}}; its documentation still says {"error": ...}.
            data = frame.get("data")
            error = str((data.get("type") if isinstance(data, dict) else data) or frame.get("error") or "")
            if error in BAD_TOKEN:
                raise Refused("token_rejected")
            if error != "AlreadyAuthenticated":
                raise ConnectionError(f"bonfire: {error}")
        elif kind == "Logout":
            raise Refused("token_rejected")
        elif kind == "Ready":
            for user in frame.get("users") or []:
                self.users[str(user.get("_id"))] = user
            for channel in frame.get("channels") or []:
                self.channels[str(channel.get("_id"))] = channel
            for server in frame.get("servers") or []:
                self.servers[str(server.get("_id"))] = str(server.get("name") or "")
            self._learn_emoji(frame.get("emojis"))
            state["ready"] = True
            connected()
            await self._catch_up(on_event)
        elif kind == "ServerCreate":
            self.servers[str(frame.get("id"))] = str((frame.get("server") or {}).get("name") or "")
            self._learn_emoji(frame.get("emojis"))
        elif kind == "EmojiCreate":
            self._learn_emoji([frame])
        elif kind == "ChannelCreate":
            self.channels[str(frame.get("_id"))] = frame
        elif kind in ("ChannelUpdate", "ChannelDelete"):
            self.channels.pop(str(frame.get("id")), None)   # fetched again when next needed
        elif kind in ("ChannelGroupJoin", "ChannelGroupLeave"):
            channel = self.channels.get(str(frame.get("id")))
            if channel is not None:
                people = set(channel.get("recipients") or [])
                (people.add if kind == "ChannelGroupJoin" else people.discard)(str(frame.get("user")))
                channel["recipients"] = sorted(people)
        elif kind in ("ServerMemberJoin", "ServerMemberLeave"):
            if str(frame.get("user")) == self.owner_id:
                self.rooms[str(frame.get("id"))] = (kind == "ServerMemberJoin", time.monotonic() + ROOM_TTL_S)
        elif kind == "Message":
            found = await self._receive(frame, on_event)
            self.read_upto = max(self.read_upto, str(frame.get("_id") or ""))
            if found:
                self._save()

    async def _receive(self, message: dict, on_event) -> bool:
        found = await self.digest(self.event(message))
        if found:
            await on_event(*found)
            chat = found[0]["reply_handle"]
            self.recent = [*(c for c in self.recent if c != chat), chat][-RECENT_CHATS:]
        return bool(found)

    def _save(self) -> None:
        if self.state_path:
            save_state_text(self.state_path, json.dumps({"read_upto": self.read_upto, "chats": self.recent}))

    def _learn_emoji(self, emojis: Any) -> None:
        for emoji in emojis if isinstance(emojis, list) else []:
            self.emoji[str(emoji.get("_id"))] = str(emoji.get("name") or "")

    async def _catch_up(self, on_event) -> None:
        """Hand over what was written while no connection was open."""
        last = {cid: str(channel.get("last_message_id") or "") for cid, channel in self.channels.items()}
        if self.read_upto:
            after = max(self.read_upto, ulid_at(time.time() - CATCH_UP_S))
            behind = sorted((cid for cid in last if last[cid] > after or cid in self.recent), reverse=True,
                            key=lambda c: (self.channels[c].get("channel_type") == "DirectMessage", last[c]))
            for cid in behind[:CATCH_UP_CHATS]:
                for message in await self._missed(cid, after):
                    await self._receive(message, on_event)
        self.read_upto = max(self.read_upto, *last.values(), "") or ulid_at(time.time())
        self._save()

    async def _missed(self, cid: str, after: str) -> list[dict]:
        """What a channel holds since `after`, oldest first, with its writers as a Message event has them."""
        dm = self.channels[cid].get("channel_type") == "DirectMessage"
        if not dm and not await self.room_allowed(self.channels[cid]):
            return []
        try:
            found = await self.rest("GET", f"/channels/{cid}/messages", params={
                "after": after, "sort": "Latest", "limit": CATCH_UP_DM if dm else CATCH_UP_ROOM,
                "include_users": "true"})
        except ConnectionError as exc:
            logger.warning("stoat: missed messages were not read (%s)", exc)
            return []
        self.users.update({str(user.get("_id")): user for user in found.get("users") or []})
        members = {str((m.get("_id") or {}).get("user")): m for m in found.get("members") or []}
        return [{**m, "member": members.get(str(m.get("author")))} for m in reversed(found.get("messages") or [])]

    async def _channel(self, cid: str) -> dict | None:
        if cid not in self.channels:
            try:
                self.channels[cid] = await self.rest("GET", f"/channels/{cid}")
            except ConnectionError:
                return None
        return self.channels[cid]

    async def _user(self, uid: str, given: Any) -> dict:
        if isinstance(given, dict) and given.get("_id"):
            self.users[uid] = given
        if uid not in self.users:
            try:
                self.users[uid] = await self.rest("GET", f"/users/{uid}") or {}
            except ConnectionError:
                return {}
        return self.users[uid]

    async def room_allowed(self, channel: dict) -> bool:
        """Only rooms the owner is in: a stranger cannot pull the bot in to spend the owner's budget."""
        if not self.owner_id:
            return False
        if channel.get("channel_type") == "Group":
            return self.owner_id in (channel.get("recipients") or [])
        server = str(channel.get("server") or "")
        if not server:
            return False
        known = self.rooms.get(server)
        if known and known[1] > time.monotonic():
            return known[0]
        try:
            await self.rest("GET", f"/servers/{server}/members/{self.owner_id}")
            answer, ttl = True, ROOM_TTL_S
        except HTTPStatus as exc:
            answer, ttl = False, ROOM_TTL_S if exc.status == 404 else 60
        except ConnectionError:
            answer, ttl = False, 60
        self.rooms[server] = (answer, time.monotonic() + ttl)
        return answer

    async def event(self, message: dict) -> tuple[dict, str] | None:
        author = str(message.get("author") or "")
        mid = str(message.get("_id") or "")
        if author and author == self.bot_id:
            self.mine.append(mid)
            return None
        if not author or message.get("webhook") or message.get("system"):
            return None
        cid = str(message.get("channel") or "")
        channel = await self._channel(cid)
        if not channel or channel.get("channel_type") == "SavedMessages":
            return None
        is_dm = channel.get("channel_type") == "DirectMessage"
        user = await self._user(author, message.get("user"))
        if user.get("bot"):
            return None
        if not is_dm and not await self.room_allowed(channel):
            return None
        name = plain_name((message.get("member") or {}).get("nickname"), user.get("display_name"),
                          user.get("username"), author)
        text = await self._named(str(message.get("content") or ""))
        tag = f"<@{self.bot_id}>"
        mentioned = self.bot_id in (message.get("mentions") or []) or tag in text
        lowered = text.lower()
        called = any(lowered.startswith(n) and not lowered[len(n):len(n) + 1].isalnum()
                     for n in self.own_names)
        text = text.replace(tag, "").strip()
        for uid in (message.get("mentions") or [])[:MAX_LOOKUPS]:
            await self._user(str(uid), None)
        names = {uid: plain_name(user.get("display_name"), user.get("username"))
                 for uid, user in self.users.items() if isinstance(user, dict)}
        segments: list[dict] = []
        # One message can answer several; the one of the bot's own counts.
        quotes = [(rid, await self._quoted(cid, rid)) for rid in map(str, (message.get("replies") or [])[:MAX_LOOKUPS])]
        own = [q for q in quotes if q[0] in self.mine or str(q[1].get("author") or "") == self.bot_id]
        to_bot = bool(own)
        if quotes:
            rid, quoted = (own or quotes)[0]
            quoted_author = str(quoted.get("author") or "")
            quoted_user = await self._user(quoted_author, None) if quoted_author else {}
            said = PERSON.sub(lambda m: "@" + (names.get(m[1]) or "someone"),
                              await self._named(str(quoted.get("content") or "")))
            segments.append({"type": "reply", "message_id": rid, "text": said, "sender_id": quoted_author,
                             "sender_name": plain_name(quoted_user.get("display_name"),
                                                       quoted_user.get("username"))})
        if mentioned:
            segments.append({"type": "mention", "user_id": self.bot_id, "name": ""})
        segments.extend(tagged_segments(text, names))
        room = MAX_INLINE_IMAGE_BYTES
        for attachment in message.get("attachments") or []:
            kind = str(attachment.get("content_type") or "")
            if kind.startswith("image/"):
                data = await self._image(attachment, room)
                room -= len(data)
                segments.append({"type": "image", "b64": base64.b64encode(data).decode()} if data
                                else media("photo"))
            elif kind.startswith("video/"):
                segments.append(media("video"))
            else:
                segments.append(media("file", name=attachment.get("filename")))
        if not has_content(segments, self.bot_id):
            return None
        event = {"conversation_type": "dm" if is_dm else "group",
                 **({} if is_dm else {"conversation_id": cid, "conversation_name": self._place_name(channel)}),
                 "sender_id": author, "sender_name": name, "message_id": mid,
                 "sent_at": ulid_seconds(mid) or int(time.time()),
                 "addressed": is_dm or mentioned or to_bot or called,
                 "text": text, "segments": segments, "reply_handle": cid}
        return event, f"{cid}/{mid}"

    def _place_name(self, channel: dict) -> str:
        name = str(channel.get("name") or "")
        server = self.servers.get(str(channel.get("server") or ""))
        return name if server is None else f"{server} #{name}".strip()

    async def _named(self, text: str) -> str:
        """Custom emoji and channels by name; the text holds only their ids."""
        for eid in list(dict.fromkeys(e for e in EMOJI.findall(text) if e not in self.emoji))[:MAX_LOOKUPS]:
            try:
                self._learn_emoji([await self.rest("GET", f"/custom/emoji/{eid}")])
            except ConnectionError:
                self.emoji[eid] = ""        # deleted, or not to be seen
        text = EMOJI.sub(lambda m: f":{self.emoji.get(m[1]) or 'emoji'}:", text)
        return CHANNEL.sub(lambda m: f"#{(self.channels.get(m[1]) or {}).get('name') or 'channel'}", text)

    async def _quoted(self, cid: str, rid: str) -> dict:
        try:
            return await self.rest("GET", f"/channels/{cid}/messages/{rid}") or {}
        except ConnectionError:
            return {}

    async def _image(self, attachment: dict, room: int) -> bytes:
        """The picture, or nothing when it cannot be fetched or is over `room` bytes. The file
        server answers with a smaller copy, so the size of the original says nothing."""
        autumn = self._autumn()
        data = bytearray()
        if not autumn:
            return b""
        try:
            # File reads need no token, so none is sent to the file server.
            async with self.client.stream("GET", f"{autumn}/{attachment.get('tag') or 'attachments'}/"
                                                 f"{attachment.get('_id')}", follow_redirects=True) as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > room:
                        return b""
        except httpx.HTTPError:
            return b""
        return bytes(data)

    # ------------------------------------------------------------ out

    def target(self, delivery: dict) -> str:
        handle = str(delivery.get("reply_handle") or delivery.get("conversation_id") or "")
        if not handle:
            raise Unsupported()
        return handle

    async def _post(self, channel: str, body: dict, reply: str) -> None:
        if reply:
            body["replies"] = [{"id": reply, "mention": False, "fail_if_not_exists": False}]
        while True:
            try:
                # The same key on a retried request keeps it from being posted twice; a
                # message slowmode turned down has used its key up.
                sent = await self.rest("POST", f"/channels/{channel}/messages", json=body,
                                       headers={"Idempotency-Key": uuid.uuid4().hex})
                break
            except Slowmode as exc:
                if exc.seconds > SLOWMODE_MAX_S:
                    raise
                await asyncio.sleep(exc.seconds)
        if isinstance(sent, dict) and sent.get("_id"):
            self.mine.append(str(sent["_id"]))
        try:
            # A message does not take the sign down.
            await self.typing_done(channel)
        except Exception as exc:
            logger.debug("stoat: the typing sign was left to fade (%s)", type(exc).__name__)

    def place(self, target: str) -> str:
        return target.partition("/")[0]

    async def _signal(self, kind: str, target: str) -> None:
        if self.socket is not None:
            await self.socket.send(json.dumps({"type": kind, "channel": self.place(target)}))

    async def typing(self, target: str) -> None:
        # The app takes the sign down after four seconds and ignores a second start before that.
        await self._signal("EndTyping", target)
        await self._signal("BeginTyping", target)

    async def typing_done(self, target: str) -> None:
        await self._signal("EndTyping", target)

    async def send(self, target: str, items: list) -> int:
        channel, _, reply = target.partition("/")
        sent = 0
        for item in items:
            await self.pace(target, item)
            try:
                if item.get("type") == "image" and item.get("b64"):
                    if self.root is None:
                        await self._root()
                    autumn = self._autumn()
                    if not autumn:
                        continue            # this instance has no file server
                    data = base64.b64decode(item["b64"])
                    filename, mime = image_type(data)
                    uploaded = await self.request("POST", f"{autumn}/attachments", "autumn",
                                                  files={"file": (filename, data, mime)})
                    await self._post(channel, {"attachments": [str(uploaded["id"])]}, reply)
                elif item.get("type") == "text" and str(item.get("text") or "").strip():
                    mention = raw_id(item.get("mention_user_id"), self.kind)
                    # A word joiner, as a backslash fails after another one: the server pairs them up.
                    text = LOUD.sub("@\u2060", str(item["text"]))
                    for i, piece in enumerate(split_utf8(text, self.max_text - 40)):
                        lead = f"<@{mention}> " if i == 0 and mention else ""
                        await self._post(channel, {"content": lead + piece}, reply)
                        reply = ""
                else:
                    continue
            except (ConnectionError, Refused, KeyError, TypeError, ValueError) as exc:
                if item.get("type") == "image" and isinstance(exc, HTTPStatus) and exc.status == 403:
                    exc = ConnectionError("no permission to send files")    # words may still go
                if not send_failed(self.kind, item, exc, sent, final=isinstance(exc, Slowmode)):
                    break
                continue
            reply = ""
            sent += 1
        return sent

    async def close(self) -> None:
        await self.client.aclose()
