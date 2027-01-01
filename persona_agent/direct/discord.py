"""Discord through Gateway v10 and the REST API
(https://docs.discord.com/developers/events/gateway): MESSAGE_CREATE in,
POST /channels/{id}/messages out."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import random
import re
import secrets
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from .. import __version__
from ..storage import load_rebuildable_json, save_state_text
from .base import (MAX_INLINE_IMAGE_BYTES, PERMISSION_MISSING, RECONNECT_S, Client, Denied, Platform, Refused,
                   Unsupported, backoff_sleep, has_content, media, plain_name, poll_note, raw_id, send_failed,
                   split_text, tagged_segments)

logger = logging.getLogger("personagent.direct.discord")

API = "https://discord.com/api/v10"
# Discord asks for this form and may block another.
USER_AGENT = f"DiscordBot (https://github.com/wangkant/personagent, {__version__})"
MAX_TEXT = 2000
# GUILDS | GUILD_MESSAGES | DIRECT_MESSAGES | MESSAGE_CONTENT
INTENTS = (1 << 0) | (1 << 9) | (1 << 12) | (1 << 15)
# Close codes after which reconnecting with the same settings cannot work.
FATAL = {4004: "token_rejected", 4010: "invalid_shard", 4011: "sharding_required",
         4012: "invalid_api_version", 4013: "invalid_intents", 4014: "message_content_intent_off"}
# The message flag Discord sets on a voice message.
VOICE_FLAG = 1 << 13
# Close codes after which the session cannot be resumed.
FRESH = {4007, 4009}
# The longest a connection may stay open without the greeting that starts it.
HELLO_S = 30
# The message types a person writes: an ordinary message and a reply. The text
# of any other is Discord's own, such as the title of a new thread.
WRITTEN = {0, 19}
THREADS = {10, 11, 12}
# Set on a channel the bot cannot see, whose name is then a placeholder.
OBFUSCATED = 1 << 17
# REST error code: the bot lacks a permission in this channel.
LACKS_PERMISSION = 50013
# A new session is not told what it missed, so the private chats spoken in last
# are asked: how many of them, and how far back (the agent takes a day).
CATCH_UP_CHATS = 50
CATCH_UP_S = 86_000
DISCORD_EPOCH_MS = 1_420_070_400_000
# The next message of the chat waits meanwhile.
PICTURE_S = 20


class Discord(Platform):
    kind = "discord"
    # Message Content Intent is refused only when the gateway session opens.
    refuses_in_session = True

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, connect=None,
                 state: Path | None = None):
        super().__init__(values)
        self.token = str(values.get("discord_token") or "")
        self.state_path = state
        # Private channel -> the last message read there, the latest chat last.
        self.read_upto: dict[str, int] = (load_rebuildable_json(state, dict) if state else None) or {}
        # Channel -> its message handed over last, while a picture is fetched.
        self._handing: dict[str, asyncio.Task] = {}
        self.client = client or Client(timeout=30)
        self._connect = connect
        self.session_id = ""
        self.resume_url = ""
        self.own_roles: set[str] = set()
        self.seq = None
        self.guilds: dict[str, str] = {}
        self.roles: dict[str, str] = {}
        # Channel or thread -> its "name", its "guild", and for a thread the channel it is in, "parent".
        self.channels: dict[str, dict] = {}

    def _headers(self) -> dict:
        return {"Authorization": f"Bot {self.token}", "User-Agent": USER_AGENT}

    async def rest(self, method: str, path: str, **kwargs) -> Any:
        """One API call, waiting out a 429 and tried once more after a fault on Discord's side."""
        faulted = False
        for _ in range(5):
            try:
                response = await self.client.request(method, API + path, headers=self._headers(), **kwargs)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{path}: {type(exc).__name__}") from None
            if response.status_code == 429:
                try:
                    wait = float(response.json().get("retry_after") or 2)
                except ValueError:      # Cloudflare's own limit answers in HTML
                    wait = float(response.headers.get("retry-after") or 5)
                await asyncio.sleep(wait)
                continue
            if response.status_code == 401:
                raise Refused("token_rejected")
            if response.status_code >= 500 and not faulted:
                faulted = True
                await asyncio.sleep(RECONNECT_S)
                continue
            if response.status_code == 403 and _error_code(response) == LACKS_PERMISSION:
                raise Denied(PERMISSION_MISSING)
            if response.status_code >= 400:
                raise ConnectionError(f"{path}: {response.status_code}")
            return response.json() if response.content else None
        raise ConnectionError(f"{path}: rate limited")

    async def check(self) -> str:
        me = await self.rest("GET", "/users/@me")
        self.bot_id = str(me["id"])
        self.account = plain_name(me.get("username"), self.bot_id)
        self.link = f"https://discord.com/users/{self.bot_id}"
        return self.account

    async def _open(self, url: str):
        if self._connect is not None:
            return await self._connect(url)
        import websockets

        return await websockets.connect(url, max_size=None, open_timeout=30)

    async def run(self, on_event, connected) -> None:
        await self.check()
        gateway = (await self.rest("GET", "/gateway/bot"))["url"]
        failures, astray = 0, False

        def up() -> None:
            nonlocal failures, astray
            failures, astray = 0, False
            connected()
        while True:
            resuming = bool(self.session_id and self.resume_url)
            # A resume host that leads nowhere takes turns with the main gateway.
            url = (self.resume_url if resuming and not astray else gateway) + "/?v=10&encoding=json"
            astray = resuming and not astray
            try:
                await self._session(url, resuming, on_event, up)
            except Refused:
                raise
            except Exception as exc:
                logger.warning("discord: gateway dropped (%s)", type(exc).__name__)
                self.dropped(exc)
                await backoff_sleep(failures)
                failures += 1

    async def _session(self, url: str, resuming: bool, on_event, connected) -> None:
        socket = await self._open(url)
        heartbeat = None
        try:
            hello = json.loads(await asyncio.wait_for(socket.recv(), HELLO_S))
            interval = hello["d"]["heartbeat_interval"] / 1000
            acked = asyncio.Event()
            acked.set()

            async def beat() -> None:
                await asyncio.sleep(interval * random.random())
                while True:
                    if not acked.is_set():
                        await socket.close(4000)    # a zombie connection: start over
                        return
                    acked.clear()
                    await socket.send(json.dumps({"op": 1, "d": self.seq}))
                    await asyncio.sleep(interval)

            heartbeat = asyncio.create_task(beat())
            if resuming:
                await socket.send(json.dumps({"op": 6, "d": {
                    "token": self.token, "session_id": self.session_id, "seq": self.seq}}))
            else:
                await socket.send(json.dumps({"op": 2, "d": {
                    "token": self.token, "intents": INTENTS,
                    "properties": {"os": "personagent", "browser": "personagent", "device": "personagent"}}}))
            async for raw in socket:
                frame = json.loads(raw)
                op = frame.get("op")
                if frame.get("s") is not None:
                    self.seq = frame["s"]
                if op == 11:
                    acked.set()
                elif op == 1:
                    await socket.send(json.dumps({"op": 1, "d": self.seq}))
                elif op == 7:
                    return                  # asked to reconnect; resume next
                elif op == 9:
                    if not frame.get("d"):
                        self.session_id, self.resume_url, self.seq = "", "", None
                    await asyncio.sleep(1 + 4 * random.random())
                    return
                elif op == 0:
                    with self.reading():
                        await self._dispatch(frame.get("t"), frame.get("d") or {}, on_event, connected)
        finally:
            if heartbeat is not None:
                heartbeat.cancel()
            code = getattr(socket, "close_code", None)
            # Closing with 1000 or 1001 would end the session; 4000 keeps it resumable.
            await socket.close(4000)
            if code in FATAL:
                raise Refused(FATAL[code])
            if code in FRESH:
                self.session_id, self.resume_url, self.seq = "", "", None

    async def _dispatch(self, name: str, data: dict, on_event, connected) -> None:
        if name == "READY":
            self.session_id = str(data.get("session_id") or "")
            self.resume_url = str(data.get("resume_gateway_url") or "")
            self.bot_id = str((data.get("user") or {}).get("id") or self.bot_id)
            connected()
            await self._catch_up(on_event)
        elif name == "RESUMED":
            connected()
        elif name in ("GUILD_CREATE", "GUILD_UPDATE"):
            self.guilds[str(data.get("id"))] = str(data.get("name") or "")
            self._learn_roles(data.get("roles"))
            for channel in (*(data.get("channels") or []), *(data.get("threads") or [])):
                self._learn_channel({"guild_id": data.get("id"), **channel})
        elif name in ("GUILD_ROLE_CREATE", "GUILD_ROLE_UPDATE"):
            self._learn_roles([data.get("role")])
        elif name in ("CHANNEL_CREATE", "CHANNEL_UPDATE", "THREAD_CREATE", "THREAD_UPDATE"):
            self._learn_channel(data)
        elif name == "THREAD_LIST_SYNC":
            for thread in data.get("threads") or []:
                self._learn_channel(thread)
        elif name == "MESSAGE_CREATE":
            await self._receive(data, on_event)

    async def _receive(self, data: dict, on_event) -> None:
        if data.get("guild_id") and str(data.get("channel_id")) not in self.channels:
            await self._ask_channel(str(data.get("channel_id")))
        event = self.event(data)
        if not event:
            return
        channel = event["reply_handle"]
        if event["conversation_type"] == "dm":
            self.read_upto[channel] = max(int(event["message_id"]), self.read_upto.pop(channel, 0))
            while len(self.read_upto) > CATCH_UP_CHATS:
                del self.read_upto[next(iter(self.read_upto))]
            if self.state_path:
                save_state_text(self.state_path, json.dumps(self.read_upto))
        before = self._handing.get(channel)
        if before is None and not any(s["type"] == "image" for s in event["segments"]):
            await on_event(event, channel)
            return
        # Beside the gateway: other chats do not wait for a picture.
        task = self._handing[channel] = asyncio.create_task(self._hand_over(event, before, on_event))
        task.add_done_callback(
            lambda _: self._handing.pop(channel) if self._handing.get(channel) is task else None)

    async def _hand_over(self, event: dict, before: asyncio.Task | None, on_event) -> None:
        try:
            await asyncio.wait_for(self._inline_pictures(event["segments"]), PICTURE_S)
        except asyncio.TimeoutError:
            logger.info("discord: a picture took too long and stays a link")
        if before is not None:
            await asyncio.wait({before})
        await on_event(event, event["reply_handle"])

    async def _catch_up(self, on_event) -> None:
        """Hand over the private messages that came while no session was open."""
        oldest = (int((time.time() - CATCH_UP_S) * 1000) - DISCORD_EPOCH_MS) << 22
        for channel, last in list(self.read_upto.items()):
            try:
                missed = await self.rest("GET", f"/channels/{channel}/messages",
                                         params={"after": str(max(last, oldest)), "limit": 100})
            except ConnectionError as exc:
                logger.warning("discord: missed messages were not read (%s)", exc)
                continue
            for message in sorted(missed, key=lambda m: int(m["id"])):
                await self._receive(message, on_event)

    async def _inline_pictures(self, segments: list[dict]) -> None:
        """Fetch pictures here, through the proxy Discord itself is reached by;
        one that fails or does not fit stays a link for the agent to try."""
        room = MAX_INLINE_IMAGE_BYTES
        for segment in segments:
            if segment["type"] != "image":
                continue
            try:
                data = await self._download(segment["url"], room)
            except httpx.HTTPError:
                continue
            if 0 < len(data) <= room:
                room -= len(data)
                del segment["url"]
                segment["b64"] = base64.b64encode(data).decode()

    async def _download(self, url: str, room: int) -> bytes:
        """At most a chunk over `room` bytes; nothing for an error page."""
        data = bytearray()
        async with self.client.stream("GET", url) as response:
            if response.status_code < 400:
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > room:
                        break
        return bytes(data)

    def _learn_roles(self, roles) -> None:
        """The role Discord makes for the bot in each server, which people mention as if it were the bot."""
        for role in roles if isinstance(roles, list) else []:
            tags = (role or {}).get("tags") if isinstance(role, dict) else None
            if isinstance(tags, dict) and str(tags.get("bot_id") or "") == self.bot_id and self.bot_id:
                self.own_roles.add(str(role.get("id")))
            if isinstance(role, dict) and role.get("name"):
                self.roles[str(role.get("id"))] = str(role["name"])

    def _learn_channel(self, channel: dict) -> None:
        hidden = int(channel.get("flags") or 0) & OBFUSCATED
        self.channels[str(channel.get("id"))] = {
            "name": "" if hidden else str(channel.get("name") or ""), "guild": str(channel.get("guild_id") or ""),
            "parent": str(channel.get("parent_id") or "") if channel.get("type") in THREADS else ""}

    async def _ask_channel(self, channel: str) -> None:
        """One no event has told of, such as an archived thread written in again."""
        try:
            self._learn_channel({**await self.rest("GET", f"/channels/{channel}"), "id": channel})
        except (ConnectionError, TypeError) as exc:
            # Asked again with the next message: a thread must not stay without its channel.
            logger.info("discord: a channel's name was not read (%s)", type(exc).__name__)

    def _channel_title(self, channel: str) -> str:
        """The channel as the owner knows it: "Server #channel"."""
        own = self.channels.get(channel) or {}
        return f"{self.guilds.get(own.get('guild', ''), '')} #{own['name']}".strip() if own.get("name") else ""

    def _named(self, text: str) -> str:
        """Tags of roles and channels in the words a person sees. A thread
        keeps the general word, since any member can title one."""
        def word(match: re.Match) -> str:
            sigil, ident = match.groups()
            if sigil == "@&":
                return f"@{self.roles[ident]}" if ident in self.roles else match[0]
            channel = self.channels.get(ident) or {}
            return f"#{channel['name']}" if channel.get("name") and not channel["parent"] else match[0]
        return re.sub(r"<(@&|#)([0-9]+)>", word, text)

    def event(self, data: dict) -> dict | None:
        author = data.get("author") or {}
        if not author or author.get("bot") or data.get("webhook_id") or int(data.get("type") or 0) not in WRITTEN:
            return None
        uid = str(author.get("id"))
        is_dm = not data.get("guild_id")
        name = plain_name((data.get("member") or {}).get("nick"), author.get("global_name"),
                          author.get("username"), uid)
        text = str(data.get("content") or "")
        snapshots = data.get("message_snapshots") or []
        forward = not text and not data.get("attachments") and bool(snapshots)
        # A forwarded call was someone else's, long ago.
        roles = [str(r) for r in data.get("mention_roles") or [] if str(r) in self.own_roles]
        mentioned = not forward and (any(str(m.get("id")) == self.bot_id for m in data.get("mentions") or [])
                                     or bool(roles))
        quoted = data.get("referenced_message") or {}
        quoted_author = quoted.get("author") or {}
        addressed = is_dm or mentioned or str(quoted_author.get("id")) == self.bot_id
        for token in (f"<@{self.bot_id}>", f"<@!{self.bot_id}>", *(f"<@&{r}>" for r in roles)):
            text = text.replace(token, "").strip()
        segments: list[dict] = []
        if quoted:
            quoted_id = str(quoted_author.get("id") or "")
            segments.append({"type": "reply", "message_id": str(quoted.get("id")),
                             "text": _words(tagged_segments(self._named(str(quoted.get("content") or "")),
                                                            _member_names(quoted.get("mentions")))),
                             "sender_id": quoted_id,
                             "sender_name": plain_name(_member_names(data.get("mentions")).get(quoted_id),
                                                       quoted_author.get("global_name"),
                                                       quoted_author.get("username"))})
        if mentioned:
            segments.append({"type": "mention", "user_id": self.bot_id, "name": ""})
        body = data
        if forward:
            # A forward carries no author; what it says is in the snapshot.
            body = (snapshots[0] or {}).get("message") or {}
            text = str(body.get("content") or "")
            segments.append({"type": "forward", "name": ""})
        segments.extend(tagged_segments(self._named(text), _member_names(body.get("mentions"))))
        for attachment in body.get("attachments") or []:
            segments.append(_attachment(attachment, voice=bool(int(body.get("flags") or 0) & VOICE_FLAG)))
        for sticker in body.get("sticker_items") or []:
            segments.append({"type": "emoji", "name": str(sticker.get("name") or ""), "id": str(sticker.get("id"))})
        poll = body.get("poll")
        if poll:
            segments.append(poll_note((poll.get("question") or {}).get("text"),
                                      [(a.get("poll_media") or {}).get("text") for a in poll.get("answers") or []]))
        if not has_content(segments, self.bot_id):
            return None
        try:
            sent_at = int(datetime.fromisoformat(str(data.get("timestamp")).replace("Z", "+00:00")).timestamp())
        except ValueError:
            sent_at = 0
        channel = str(data.get("channel_id"))
        # A thread is let in as its channel is, but stays a conversation of its own: not everyone sees a private one.
        parent = (self.channels.get(channel) or {}).get("parent")
        return {"conversation_type": "dm" if is_dm else "group",
                **({} if is_dm else {"conversation_id": channel, **({"parent_id": parent} if parent else {}),
                                     "conversation_name": self._channel_title(parent or channel),
                                     **({"thread_name": self.channels[channel]["name"]} if parent else {}),
                                     "conversation_link": f"https://discord.com/channels/{data['guild_id']}/{channel}"}),
                "sender_id": uid, "sender_name": name, "message_id": str(data.get("id")),
                "sent_at": sent_at, "addressed": addressed, "text": text, "segments": segments,
                "reply_handle": channel}

    def target(self, delivery: dict) -> str:
        handle = str(delivery.get("reply_handle") or "")
        if not handle:
            raise Unsupported()
        return handle

    async def typing(self, target: str) -> None:
        await self.rest("POST", f"/channels/{target}/typing")

    async def _post(self, target: str, message: dict, picture: bytes | None = None) -> None:
        # With the nonce Discord drops the second copy of a message it had taken after all.
        message = {**message, "nonce": secrets.token_hex(12), "enforce_nonce": True}
        await self.rest("POST", f"/channels/{target}/messages", **({"json": message} if picture is None else {
            "data": {"payload_json": json.dumps(message)}, "files": {"files[0]": (_file_name(picture), picture)}}))

    async def send(self, target: str, items: list) -> int:
        sent = 0
        for item in items:
            await self.pace(target, item)
            try:
                if item.get("type") == "image" and item.get("b64"):
                    await self._post(target, {}, base64.b64decode(item["b64"]))
                elif item.get("type") == "text" and str(item.get("text") or "").strip():
                    mention = raw_id(item.get("mention_user_id"), self.kind)
                    for i, piece in enumerate(split_text(str(item["text"]), MAX_TEXT - 40)):
                        lead = f"<@{mention}> " if i == 0 and mention else ""
                        await self._post(target, {
                            "content": lead + piece,
                            "allowed_mentions": {"parse": [], "users": [mention] if lead else []}})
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


def _error_code(response: httpx.Response) -> int:
    try:
        return int(response.json().get("code") or 0)
    except (ValueError, AttributeError):
        return 0


def _file_name(picture: bytes) -> str:
    """Discord goes by the ending: a GIF named .png stands still."""
    kinds = {b"GIF8": "gif", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}
    return "image." + next((ending for head, ending in kinds.items() if picture.startswith(head)), "png")


def _member_names(people: Any) -> dict[str, str]:
    """Id -> the name a server shows, for the people a message mentions."""
    return {str(p.get("id")): plain_name((p.get("member") or {}).get("nick"), p.get("global_name"), p.get("username"))
            for p in people or [] if isinstance(p, dict)}


def _words(segments: list[dict]) -> str:
    """Tagged text in one line, for a quote, which carries words only."""
    return "".join(s["text"] if s["type"] == "text" else f":{s['name']}:" if s["type"] == "emoji"
                   else f"@{s['name'] or 'someone'}" for s in segments)


def _attachment(attachment: dict, voice: bool) -> dict:
    kind = str(attachment.get("content_type") or "")
    if kind.startswith("image/") and attachment.get("url"):
        return {"type": "image", "url": attachment["url"]}
    if voice and kind.startswith("audio/"):
        return media("voice")
    if kind.startswith("video/"):
        return media("video")
    return media("file", name=attachment.get("filename"))
