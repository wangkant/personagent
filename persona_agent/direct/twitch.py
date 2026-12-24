"""Twitch chat through EventSub over WebSocket and the Twitch API
(https://dev.twitch.tv/docs/chat/): channel.chat.message in, Send Chat
Message out, with a user token from the device code flow of a public app.

The bot sits only in the channels the owner listed; Twitch whispers are
not used, so there are no DMs."""
from __future__ import annotations

import asyncio
import collections
import hashlib
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

import httpx

from .base import (Client, Denied, Platform, Refused, Unsupported, _budget, backoff_sleep, plain_name, raw_id,
                   send_failed, split_text)
from ..storage import atomic_write_text

logger = logging.getLogger("personagent.direct.twitch")

API = "https://api.twitch.tv/helix"
ID = "https://id.twitch.tv/oauth2"
WS_URL = "wss://eventsub.wss.twitch.tv/ws?keepalive_timeout_seconds=30"
SCOPES = ("user:read:chat", "user:write:chat")
DEVICE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
MAX_TEXT = 500
# Room for "@login " in front of the first piece; logins are at most 25 characters.
MENTION_ROOM = 30
MAX_CHANNELS = 20
# Twitch asks apps to validate their token at start and hourly after.
VALIDATE_S = 3600
# Refresh this long before the access token runs out.
REFRESH_EARLY_S = 300
# Sending limits for an account that is not a moderator or VIP there;
# going over makes Twitch ignore the bot for an hour.
SEND_WINDOW_S = 30.0
SEND_PER_WINDOW = 20
CHANNEL_GAP_S = 1.1
DEVICE_REFRESHES = 3
# Shortest and longest wait after a 429, whatever Ratelimit-Reset says.
RATE_WAIT_S = (1.0, 60.0)
# The longest slow mode a reply waits out before each message; above it the rest is dropped.
SLOW_MAX_S = 30
# After a move to a new connection, quiet this long means the old one is empty.
DRAIN_S = 0.5
# Drop reasons after which the chat takes no text from this account for now.
CHAT_CLOSED = {"user_banned", "user_warned", "user_timed_out", "followers_only_mode", "subs_only_mode",
               "emote_only_mode", "verified_account", "verified_phone_number", "banned_email_alias",
               "banned_phone_alias", "channel_suspended"}
# The status code for a channel the character cannot read or write in.
CHANNEL_REFUSED = "channel_refused"
# How a message sent with /me begins; it ends with \x01.
ACTION = "\x01ACTION "
LOGIN = re.compile(r"[a-z0-9_]{1,25}")
# Links whose first part is a page of Twitch's, not a channel.
LINK_PAGES = {"popout", "moderator", "embed", "u"}


class LoginFailed(Exception):
    """The device login ended without a token; the message is a code."""


class Dropped(ConnectionError):
    """Twitch took the request but did not post the message."""

    def __init__(self, reason: str):
        super().__init__(f"send: {reason}")
        self.reason = reason


def channel_names(raw: Any) -> list[str]:
    """Logins from what a person typed: names, #names or channel links. What
    cannot be a login stays in the list, for `check` to refuse."""
    names: list[str] = []
    for part in re.split(r"[\s,;，、；]+", str(raw or "")):
        if "/" in part:
            path = urlsplit(part if "//" in part else f"//{part}").path.split("/")
            part = next((p for p in path if p and p not in LINK_PAGES), part)
        part = part.lstrip("#@").lower()
        if part and part not in names:
            names.append(part)
    return names


def _error(response: httpx.Response) -> str:
    try:
        return str(response.json().get("message") or "").lower()
    except (ValueError, AttributeError):
        return ""


async def login(client: httpx.AsyncClient, show: Callable[[str, float], None], values: dict | None = None) -> dict:
    """Show a Twitch activation link (it carries the code) and the seconds it lasts
    until someone approves it; returns the values to store, tokens included."""
    values = dict(values or {})
    client_id = str(values.get("twitch_client_id") or "").strip()
    if not client_id:
        raise LoginFailed("app_rejected")
    scopes = " ".join(SCOPES)
    loop = asyncio.get_running_loop()
    for _ in range(DEVICE_REFRESHES + 1):
        response = await client.post(f"{ID}/device", data={"client_id": client_id, "scopes": scopes}, timeout=15)
        if response.status_code in (400, 401, 403, 404):
            raise LoginFailed("app_rejected")
        response.raise_for_status()
        issued = response.json()
        device, uri = str(issued.get("device_code") or ""), str(issued.get("verification_uri") or "")
        if not device or not uri:
            raise LoginFailed("no_code")
        lasts = int(issued.get("expires_in") or 1800)
        show(uri, lasts)
        interval = max(1, int(issued.get("interval") or 5))
        deadline = loop.time() + lasts
        while loop.time() < deadline:
            await asyncio.sleep(interval)
            try:
                answer = await client.post(f"{ID}/token", data={
                    "client_id": client_id, "scopes": scopes, "device_code": device,
                    "grant_type": DEVICE_GRANT}, timeout=15)
            except httpx.HTTPError:
                continue        # one lost poll; the deadline still holds
            if answer.status_code == 200:
                tokens = answer.json()
                if not tokens.get("access_token") or not tokens.get("refresh_token"):
                    raise LoginFailed("no_token")
                return {**values, "twitch_client_id": client_id,
                        "twitch_access_token": str(tokens["access_token"]),
                        "twitch_refresh_token": str(tokens["refresh_token"])}
            message = _error(answer)
            if "pending" in message:
                continue
            if "slow" in message:
                interval += 5
                continue
            if "device code" in message or "expired" in message:
                break       # used up or timed out: show a new code
            if "denied" in message:
                raise LoginFailed("login_denied")
            if "client" in message:
                # A confidential app needs a secret this flow never has.
                raise LoginFailed("app_rejected")
            if answer.status_code >= 500:
                continue
            raise LoginFailed("rejected")
    raise LoginFailed("expired")


class Twitch(Platform):
    kind = "twitch"
    capabilities = ("outbox", "quote_text", "text_only")

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, connect=None,
                 state: Path | None = None):
        super().__init__(values)
        self.client_id = str(values.get("twitch_client_id") or "").strip()
        self.channels = channel_names(values.get("twitch_channels"))[:MAX_CHANNELS]
        self.client = client or Client(timeout=30)
        self._connect = connect
        self.state_path = state
        given = str(values.get("twitch_refresh_token") or "")
        self.seed = hashlib.sha256(given.encode()).hexdigest()[:16]
        self.access = str(values.get("twitch_access_token") or "")
        self.refresh_token = given
        self.expires_at = 0.0
        saved = self._load()
        # Refresh tokens are single-use, so the newest pair on disk wins
        # unless it belongs to an earlier login.
        if saved.get("seed") == self.seed and saved.get("refresh_token"):
            self.access = str(saved.get("access_token") or "")
            self.refresh_token = str(saved["refresh_token"])
            self.expires_at = float(saved.get("expires_at") or 0)
        self.login_name = ""
        self.channel_ids: dict[str, str] = {}      # broadcaster id -> login
        # Channels Twitch does not find, does not let the character read, and drops its messages in.
        self.missing: set[str] = set()
        self.unread: set[str] = set()
        self.muted: set[str] = set()
        self.logins: dict[str, str] = {}           # chatter id -> login, for mentions
        self.seen: collections.deque[str] = collections.deque(maxlen=512)
        self.sent_times: collections.deque[float] = collections.deque()
        self.last_sent: dict[str, float] = {}
        self.next_validate = 0.0
        self._refreshing = asyncio.Lock()
        self._sending = asyncio.Lock()

    # ---- tokens

    def _load(self) -> dict:
        if not self.state_path or not self.state_path.exists():
            return {}
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except ValueError:
            return {}

    def _save(self) -> None:
        if not self.state_path:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(self.state_path, json.dumps({
            "seed": self.seed, "access_token": self.access, "refresh_token": self.refresh_token,
            "expires_at": self.expires_at}))

    async def _refresh(self, stale: str) -> None:
        async with self._refreshing:
            if self.access != stale:
                return      # another caller already refreshed
            if not self.refresh_token or not self.client_id:
                raise Refused("session_expired")
            try:
                response = await self.client.post(f"{ID}/token", data={
                    "client_id": self.client_id, "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token})
            except httpx.HTTPError as exc:
                raise ConnectionError(f"refresh: {type(exc).__name__}") from None
            if response.status_code in (400, 401, 403):
                raise Refused("session_expired")
            if response.status_code >= 400:
                raise ConnectionError(f"refresh: {response.status_code}")
            try:
                tokens = response.json()
                self.access = str(tokens["access_token"])
            except (ValueError, KeyError):
                raise ConnectionError("refresh: not JSON") from None
            self.refresh_token = str(tokens.get("refresh_token") or self.refresh_token)
            self.expires_at = time.time() + int(tokens.get("expires_in") or 0)
            self._save()

    async def token(self) -> str:
        if not self.access or (self.expires_at and time.time() > self.expires_at - REFRESH_EARLY_S):
            await self._refresh(self.access)
        return self.access

    async def validate(self) -> dict:
        """Who the token belongs to; Twitch wants this at start and hourly."""
        for attempt in range(2):
            access = await self.token()
            try:
                response = await self.client.get(f"{ID}/validate", headers={"Authorization": f"OAuth {access}"})
            except httpx.HTTPError as exc:
                raise ConnectionError(f"validate: {type(exc).__name__}") from None
            if response.status_code == 401 and attempt == 0:
                await self._refresh(access)
                continue
            if response.status_code == 401:
                raise Refused("session_expired")
            if response.status_code >= 400:
                raise ConnectionError(f"validate: {response.status_code}")
            info = response.json()
            if self.client_id and str(info.get("client_id") or "") != self.client_id:
                raise Refused("app_rejected")
            if not set(SCOPES) <= set(info.get("scopes") or []):
                raise Refused("token_rejected")
            if info.get("expires_in"):
                self.expires_at = time.time() + int(info["expires_in"])
            self.next_validate = time.monotonic() + VALIDATE_S
            return info
        raise Refused("session_expired")

    async def helix(self, method: str, path: str, **kwargs) -> httpx.Response:
        """One API call: refreshes once on 401 and waits out 429."""
        refreshed = False
        for _ in range(5):
            access = await self.token()
            headers = {"Authorization": f"Bearer {access}", "Client-Id": self.client_id}
            try:
                response = await self.client.request(method, API + path, headers=headers, **kwargs)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{path}: {type(exc).__name__}") from None
            if response.status_code == 401 and not refreshed:
                refreshed = True
                await self._refresh(access)
                continue
            if response.status_code == 401:
                raise Refused("session_expired")
            if response.status_code == 429:
                try:
                    wait = float(response.headers.get("ratelimit-reset") or 0) - time.time()
                except ValueError:
                    wait = 0
                await asyncio.sleep(min(max(wait, RATE_WAIT_S[0]), RATE_WAIT_S[1]))
                continue
            return response
        raise ConnectionError(f"{path}: rate limited")

    # ---- platform

    async def check(self) -> str:
        name = await self._identify()
        if self.missing:
            raise Refused("channel_not_found")
        return name

    async def _identify(self) -> str:
        """Learn the bot's own account and the ids of the channels that exist."""
        if not self.client_id or not (self.access or self.refresh_token):
            raise Refused("session_expired")
        info = await self.validate()
        self.bot_id = str(info.get("user_id") or "")
        self.login_name = str(info.get("login") or "").lower()
        await self._find_channels()
        if not self.channel_ids:
            raise Refused("channel_not_found")
        return plain_name(self.login_name, self.bot_id)

    async def _find_channels(self) -> None:
        logins = [c for c in self.channels if LOGIN.fullmatch(c)]
        users: list[dict] = []
        if logins:
            response = await self.helix("GET", "/users", params=[("login", c) for c in logins])
            if response.status_code >= 400:
                raise ConnectionError(f"/users: {response.status_code}")
            users = response.json().get("data") or []
        self.channel_ids = {str(u["id"]): str(u.get("login") or "").lower() for u in users if u.get("id")}
        self.missing = set(self.channels) - set(self.channel_ids.values())
        self.unread &= set(self.channel_ids)
        self.muted &= set(self.channel_ids)

    def _tell(self) -> None:
        """Say on the page that a listed channel is closed to the character, or no longer is."""
        self.notice(CHANNEL_REFUSED if self.missing or self.unread or self.muted else "")

    async def _open(self, url: str):
        if self._connect is not None:
            return await self._connect(url)
        import websockets

        # Twitch closes a connection that sends anything but a pong, and shows
        # that the link lives with keepalive messages of its own.
        return await websockets.connect(url, max_size=2 ** 20, open_timeout=30, ping_interval=None)

    async def run(self, on_event, connected) -> None:
        failures = 0

        def up() -> None:
            nonlocal failures
            failures = 0
            connected()
        # A channel that is gone since the setup must not stop the others.
        await self._identify()
        if self.missing:
            logger.warning("twitch: channel not found: %s", ", ".join(sorted(self.missing)))
        while True:
            try:
                await self._session(on_event, up)
            except Refused:
                raise
            except Exception as exc:
                logger.warning("twitch: chat connection dropped (%s)", type(exc).__name__)
                self.dropped(exc)
                await backoff_sleep(failures)
                failures += 1

    async def _welcome(self, socket) -> tuple[str, float]:
        frame = json.loads(await asyncio.wait_for(socket.recv(), 30))
        if (frame.get("metadata") or {}).get("message_type") != "session_welcome":
            raise ConnectionError("no welcome")
        session = (frame.get("payload") or {}).get("session") or {}
        return str(session.get("id") or ""), float(session.get("keepalive_timeout_seconds") or 30)

    async def _subscribe(self, session_id: str) -> None:
        if self.missing:
            await self._find_channels()
        for broadcaster in self.channel_ids:
            response = await self.helix("POST", "/eventsub/subscriptions", json={
                "type": "channel.chat.message", "version": "1",
                "condition": {"broadcaster_user_id": broadcaster, "user_id": self.bot_id},
                "transport": {"method": "websocket", "session_id": session_id}})
            if response.status_code in (202, 409):
                self.unread.discard(broadcaster)
                continue
            if response.status_code != 403:
                raise ConnectionError(f"subscribe: {response.status_code}")
            # `validate` has seen the scopes, so this is a ban, a suspension or the join limit.
            self._closed_to_read(broadcaster)
        self._any_open()

    def _closed_to_read(self, broadcaster: str) -> None:
        self.unread.add(broadcaster)
        logger.warning("twitch: %s does not let the character read its chat",
                       self.channel_ids.get(broadcaster, broadcaster))

    def _any_open(self) -> None:
        """Twitch closes a connection without a subscription; a ban may be lifted, so it is tried again."""
        if self.unread >= set(self.channel_ids):
            raise Denied(CHANNEL_REFUSED)

    async def _session(self, on_event, connected) -> None:
        socket = await self._open(WS_URL)
        try:
            session_id, keepalive = await self._welcome(socket)
            await self._subscribe(session_id)
            connected()
            self._tell()
            while True:
                if time.monotonic() > self.next_validate:
                    await self.validate()
                    # A channel that was closed to the bot may be open again.
                    await self._subscribe(session_id)
                    self._tell()
                # No message or keepalive within the timeout means the link is dead.
                raw = await asyncio.wait_for(socket.recv(), keepalive + 10)
                url = await self._frame(json.loads(raw), on_event)
                if not url:
                    continue
                # Subscriptions move with the session, and until the new
                # connection is welcomed the chat still arrives on the old one.
                old = socket
                try:
                    socket = await self._open(url)
                    session_id, keepalive = await self._welcome(socket)
                finally:
                    await self._drain(old, on_event)
        finally:
            code = getattr(socket, "close_code", None)
            await socket.close()
            if code:
                logger.warning("twitch: chat socket closed with %s", code)

    async def _drain(self, socket, on_event) -> None:
        """Hand over what still waits on a connection, then close it."""
        try:
            while True:
                try:
                    raw = await asyncio.wait_for(socket.recv(), DRAIN_S)
                except Exception:
                    return          # quiet, or closed already
                await self._frame(json.loads(raw), on_event)
        finally:
            await socket.close()

    async def _frame(self, frame: dict, on_event) -> str:
        """Handle one message of the connection; the address to move to, if it names one."""
        meta = frame.get("metadata") or {}
        kind = meta.get("message_type")
        payload = frame.get("payload") or {}
        subscription = payload.get("subscription") or {}
        if kind == "notification":
            mid = str(meta.get("message_id") or "")
            if mid and mid in self.seen:
                return ""
            if mid:
                self.seen.append(mid)
            if subscription.get("type") == "channel.chat.message":
                event = self.event(payload.get("event") or {}, meta.get("message_timestamp"))
                if event:
                    await on_event(event, event["reply_handle"])
        elif kind == "session_reconnect":
            url = str((payload.get("session") or {}).get("reconnect_url") or "")
            if not url:
                raise ConnectionError("reconnect without url")
            return url
        elif kind == "revocation":
            status = str(subscription.get("status") or "")
            logger.warning("twitch: a chat subscription was revoked (%s)", status)
            if status == "authorization_revoked":
                raise Refused("session_expired")
            if status == "version_removed":
                raise Refused("platform_rejected")
            # The character was banned there, or the channel's account is gone.
            channel = str((subscription.get("condition") or {}).get("broadcaster_user_id") or "")
            if channel in self.channel_ids:
                self._closed_to_read(channel)
                self._any_open()
                self._tell()
        return ""

    def event(self, data: dict, stamp: Any = None) -> dict | None:
        uid = str(data.get("chatter_user_id") or "")
        channel = str(data.get("broadcaster_user_id") or "")
        if not uid or uid == self.bot_id or channel not in self.channel_ids:
            return None
        source = data.get("source_broadcaster_user_id")
        if source and str(source) != channel:
            return None     # shared chat from a channel the owner did not list
        login = str(data.get("chatter_user_login") or "").lower()
        if login:
            self.logins[uid] = login
        name = plain_name(data.get("chatter_user_name"), login, uid)
        reply = data.get("reply") or {}
        text, body = self._body(data.get("message") or {}, reply, name)
        if not body:
            return None
        addressed = (any(s["type"] == "mention" and s["user_id"] == self.bot_id for s in body)
                     or (bool(reply) and str(reply.get("parent_user_id")) == self.bot_id))
        segments: list[dict] = []
        if reply:
            segments.append({"type": "reply", "message_id": str(reply.get("parent_message_id") or ""),
                             "text": _spoken(reply.get("parent_message_body"))[0],
                             "sender_id": str(reply.get("parent_user_id") or ""),
                             "sender_name": plain_name(reply.get("parent_user_name"), reply.get("parent_user_login"))})
        return {"conversation_type": "group", "conversation_id": channel,
                "conversation_name": plain_name(data.get("broadcaster_user_name"), self.channel_ids[channel]),
                "sender_id": uid, "sender_name": name,
                "message_id": str(data.get("message_id") or ""), "sent_at": _stamp(stamp),
                "addressed": addressed, "text": text, "segments": segments + body, "reply_handle": channel}

    def _body(self, message: dict, reply: dict, name: str) -> tuple[str, list[dict]]:
        """What a message says, as text and as segments: without the "@name "
        Twitch writes in front of a reply, and with /me as "* name does so"."""
        text, action = _spoken(message.get("text"))
        fragments = [f for f in message.get("fragments") or [] if isinstance(f, dict)] or [
            {"type": "text", "text": text}]
        parts = [(str(f.get("type")), str(f.get("text") or ""), f) for f in fragments]
        lead = "@" + str(reply.get("parent_user_name") or "").casefold()
        if reply and len(lead) > 1 and parts[0][1].casefold().startswith(lead):
            parts[0] = ("text", parts[0][1][len(lead):], {})
        said, words, segments = "", f"* {name} " if action else "", []

        def flush() -> None:
            nonlocal words
            if words.strip():
                segments.append({"type": "text", "text": words if segments else words.lstrip()})
            words = ""
        for kind, part, fragment in parts:
            said += part
            about = fragment.get(kind) or {}
            if kind == "mention":
                flush()
                segments.append({"type": "mention", "user_id": str(about.get("user_id") or ""),
                                 "name": plain_name(about.get("user_name"), about.get("user_login"),
                                                    part.lstrip("@"))})
            elif kind in ("emote", "gif"):
                # A GIF's text is its title in brackets.
                flush()
                segments.append({"type": "emoji", "name": part.strip("[] "), "id": str(about.get("id") or "")})
            else:
                words += part
        flush()
        return (f"* {name} {said.strip()}" if action else said.strip()), segments if said.strip() else []

    def target(self, delivery: dict) -> str:
        handle = str(delivery.get("reply_handle") or "")
        if not handle or (self.channel_ids and handle not in self.channel_ids):
            raise Unsupported()
        return handle

    async def _pace(self, channel: str) -> None:
        """Stay under Twitch's chat limits, which silence a bot for an hour."""
        while True:
            now = time.monotonic()
            while self.sent_times and now - self.sent_times[0] > SEND_WINDOW_S:
                self.sent_times.popleft()
            wait = 0.0
            if len(self.sent_times) >= SEND_PER_WINDOW:
                wait = SEND_WINDOW_S - (now - self.sent_times[0])
            wait = max(wait, CHANNEL_GAP_S - (now - self.last_sent.get(channel, -1e9)))
            if wait <= 0:
                self.sent_times.append(now)
                self.last_sent[channel] = now
                return
            await asyncio.sleep(wait)

    async def _post(self, channel: str, text: str) -> None:
        reason = await self._try_post(channel, text)
        if reason == "slow_mode":
            wait, left = await self._slow_mode(channel), _budget.get()
            # A long wait here would make the agent's outbox take this connector for gone.
            if wait <= (SLOW_MAX_S if left is None else left):
                if left is not None:
                    _budget.set(left - wait)
                await asyncio.sleep(wait)
                reason = await self._try_post(channel, text)
        shut = reason in CHAT_CLOSED
        if shut != (channel in self.muted):
            (self.muted.add if shut else self.muted.discard)(channel)
            self._tell()
        if shut:
            logger.warning("twitch: %s does not let the character write (%s)",
                           self.channel_ids.get(channel, channel), reason)
        if reason:
            raise Dropped(reason)

    async def _try_post(self, channel: str, text: str) -> str:
        """Post one message; "" once it is in the chat, else why Twitch dropped it."""
        async with self._sending:
            await self._pace(channel)
            response = await self.helix("POST", "/chat/messages", json={
                "broadcaster_id": channel, "sender_id": self.bot_id, "message": text})
        if response.status_code == 403:
            return "user_banned"        # not permitted to write in this chat
        if response.status_code >= 400:
            raise ConnectionError(f"send: {response.status_code}")
        result = (response.json().get("data") or [{}])[0]
        if result.get("is_sent"):
            return ""
        return str((result.get("drop_reason") or {}).get("code") or "dropped")

    async def _slow_mode(self, channel: str) -> float:
        """The seconds between two messages of one person in this chat."""
        response = await self.helix("GET", "/chat/settings", params={"broadcaster_id": channel})
        if response.status_code >= 400:
            return SLOW_MAX_S
        settings = (response.json().get("data") or [{}])[0]
        return float(settings.get("slow_mode_wait_time") or CHANNEL_GAP_S)

    async def send(self, target: str, items: list) -> int:
        sent = 0
        for item in items:
            # Twitch chat carries text only, in one line.
            text = " ".join(str(item.get("text") or "").split()) if item.get("type") == "text" else ""
            if not text:
                continue
            await self.pace(target, item)
            try:
                mention = self.logins.get(raw_id(item.get("mention_user_id"), self.kind), "")
                for i, piece in enumerate(split_text(text, MAX_TEXT - MENTION_ROOM)):
                    lead = f"@{mention} " if i == 0 and mention else ""
                    await self._post(target, lead + piece)
            except (ConnectionError, Refused) as exc:
                if not send_failed(self.kind, item, exc, sent,
                                   final=isinstance(exc, Dropped) and exc.reason in {*CHAT_CLOSED, "slow_mode"}):
                    break
                continue
            sent += 1
        return sent

    async def close(self) -> None:
        await self.client.aclose()


def _spoken(value: Any) -> tuple[str, bool]:
    """A message's words, and whether /me sent them."""
    text = str(value or "")
    if text.startswith(ACTION):
        return text[len(ACTION):].rstrip("\x01"), True
    return text, False


def _stamp(value: Any) -> int:
    """EventSub timestamps carry nanoseconds, which Python 3.10 cannot parse."""
    text = str(value or "")
    try:
        return int(datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return int(time.time())
