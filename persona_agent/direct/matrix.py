"""Matrix through the Client-Server API (https://spec.matrix.org/latest/client-server-api/):
long-polled /sync in, PUT /rooms/{id}/send out, as an ordinary bot account.

There is no crypto library here, so end-to-end encrypted rooms cannot be read:
invites to them are declined, and the page says so of one the bot is in."""
from __future__ import annotations

import asyncio
import base64
import html
import io
import json
import logging
import re
import secrets
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import quote, unquote, urlsplit

import httpx

from .base import (MAX_INLINE_IMAGE_BYTES, Client, Denied, Platform, Refused, Unsupported, backoff_sleep, send_failed,
                   has_content, media, plain_name, poll_note, raw_id, split_text)
from ..storage import atomic_write_text

logger = logging.getLogger("personagent.direct.matrix")

CLIENT = "/_matrix/client/v3"
POLL_MS = 30_000
CALL_TIMEOUT_S = 30
# A whole event is capped at 64 KiB, formatted_body and CJK bytes included.
MAX_TEXT = 4000
# What was written while personagent was off: how far back a private message or a
# call is read (the agent takes a day), and everything else in a room.
CATCH_UP_S = 86_000
MAX_AGE_S = 600
# Messages asked for when a sync says that it left some out.
GAP_EVENTS = 100
# Joining a big room on another server takes minutes; failed joins are tried again.
JOIN_TIMEOUT_S = 180
JOIN_RETRY_S = (5, 30, 120)
# Before a message whose answer never came is sent once more, under the same transaction id.
RESEND_S = 2
# How long the sync waits for the rooms it has just brought, so that a restart loses little.
HAND_OVER_S = 2
# matrix.org gives back one password attempt in this time.
LOGIN_WAIT_S = 20
# The size every Synapse server keeps ready of a picture that is too big to pass on.
THUMBNAIL = {"width": 800, "height": 600, "method": "scale"}
# Refreshed while a reply is written, so a sign left behind fades soon.
TYPING_MS = 10_000
RATE_LIMIT_MAX_S = 300
RECENT_EVENTS = 1024
HTML_FORMAT = "org.matrix.custom.html"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
OWNER_ID = re.compile(r"^@[^:\s]+:\S+$")
# Matrix Authentication Service access tokens, which are short lived (Element's FAQ).
SHORT_LIVED = "mat_"
# Lazy-loaded members keep the first sync small in big rooms; presence is unused.
SYNC_FILTER = json.dumps({"presence": {"not_types": ["*"]},
                          "room": {"state": {"lazy_load_members": True},
                                   "timeline": {"limit": 50, "lazy_load_members": True}}},
                         separators=(",", ":"))
FIRST_FILTER = json.dumps({"presence": {"not_types": ["*"]},
                           "room": {"state": {"lazy_load_members": True},
                                    "timeline": {"limit": 1, "lazy_load_members": True}}},
                          separators=(",", ":"))
ENCRYPTED_REASON = ("This bot cannot read end-to-end encrypted rooms. "
                    "Invite it to a room with encryption turned off.")
_BLOCK_TAGS = frozenset({"p", "div", "li", "blockquote", "pre", "tr", "ul", "ol", "table",
                         "h1", "h2", "h3", "h4", "h5", "h6"})
_FALLBACK_SENDER = re.compile(r"^\*?\s*<[^>]*>\s?")
# Polls have no stable name in the specification yet; this is what clients send.
POLL_START, POLL_TEXT = "org.matrix.msc3381.poll.start", "org.matrix.msc1767.text"
_REFUSED = re.compile(r": 4\d\d( |$)")
_MEDIA_NOTES = {"m.image": "(sent an image)", "m.video": "(sent a video)",
                "m.location": "(shared a location)"}


def secure_base(url: str) -> bool:
    """https, or plain http only to this computer."""
    parts = urlsplit(url)
    if not parts.hostname:
        return False
    return parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOCAL_HOSTS)


def localpart(user_id: str) -> str:
    return user_id[1:].split(":", 1)[0] if user_id.startswith("@") else user_id


def pill_target(href: str) -> str | None:
    """The user a matrix.to or matrix: link points at, or None."""
    href = unquote(str(href or "").strip())
    for prefix in ("https://matrix.to/#/", "http://matrix.to/#/"):
        if href.startswith(prefix):
            target = href[len(prefix):].split("?", 1)[0]
            return target if target.startswith("@") else None
    if href.startswith("matrix:u/"):
        return "@" + href[len("matrix:u/"):].split("?", 1)[0]
    return None


def pill(user_id: str, name: str) -> str:
    return f'<a href="https://matrix.to/#/{html.escape(user_id)}">{html.escape(name)}</a>'


def strip_reply_fallback(body: str) -> tuple[str, str]:
    """(body without a pre-1.13 reply fallback, the text it quoted)."""
    lines = str(body or "").split("\n")
    count = 0
    while count < len(lines) and lines[count].startswith(">"):
        count += 1
    if not count:
        return str(body or ""), ""
    quoted = [line[1:].lstrip(" ") for line in lines[:count]]
    rest = lines[count:]
    if rest and not rest[0].strip():
        rest = rest[1:]
    quoted[0] = _FALLBACK_SENDER.sub("", quoted[0], count=1)
    return "\n".join(rest), "\n".join(quoted).strip()


class _Formatted(HTMLParser):
    """formatted_body as segments: a pill to the bot becomes a mention."""

    def __init__(self, self_id: str):
        super().__init__(convert_charrefs=True)
        self.self_id = self_id
        self.segments: list[dict] = []
        self._text: list[str] = []
        self._skip = 0
        self._link: tuple[str | None, str] | None = None
        self._label: list[str] = []

    def _flush(self) -> None:
        if self._text:
            self.segments.append({"type": "text", "text": "".join(self._text)})
            self._text = []

    def _newline(self) -> None:
        if self._text and not self._text[-1].endswith("\n"):
            self._text.append("\n")

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "mx-reply":
            self._skip += 1
            return
        if self._skip:
            return
        a = {k: (v or "") for k, v in attrs}
        if tag == "br":
            self._text.append("\n")
        elif tag in _BLOCK_TAGS:
            self._newline()
        elif tag == "a":
            self._link = (pill_target(a.get("href", "")), a.get("href", ""))
            self._label = []
        elif tag == "img":
            alt = (a.get("alt") or a.get("title") or "").strip()
            if "data-mx-emoticon" in a:
                self._flush()
                self.segments.append({"type": "emoji", "name": alt.strip(":") or "emoji", "id": ""})
            elif alt:
                self._text.append(alt)

    def handle_endtag(self, tag: str) -> None:
        if tag == "mx-reply":
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
            return
        if tag == "a" and self._link is not None:
            (user, href), label = self._link, "".join(self._label)
            self._link = None
            if user and user == self.self_id:
                self._flush()
                self.segments.append({"type": "mention", "user_id": user,
                                      "name": label.lstrip("@").strip() or user})
            elif user or not href or href == label:
                self._text.append(label)
            else:
                self._text.append(f"{label} ({href})")
        elif tag in _BLOCK_TAGS:
            self._newline()

    def handle_data(self, data: str) -> None:
        if not self._skip:
            (self._label if self._link is not None else self._text).append(data)


def formatted_segments(formatted_body: str, self_id: str) -> list[dict]:
    parser = _Formatted(self_id)
    parser.feed(formatted_body)
    parser.close()
    parser._flush()
    return _trim(parser.segments)


def _trim(segments: list[dict]) -> list[dict]:
    # Only the outer ends: the space after a mention separates it from the next word.
    if segments and segments[0].get("type") == "text":
        segments[0]["text"] = segments[0]["text"].lstrip()
    if segments and segments[-1].get("type") == "text":
        segments[-1]["text"] = segments[-1]["text"].rstrip()
    return [s for s in segments if s.get("type") != "text" or s["text"]]


def _mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def media_note(msgtype: str, content: dict) -> str:
    if msgtype in _MEDIA_NOTES:
        return _MEDIA_NOTES[msgtype]
    name = str(content.get("filename") or content.get("body") or "").strip()
    if msgtype == "m.audio":
        return ("(sent a voice message)" if "org.matrix.msc3245.voice" in content
                else f"(sent an audio file: {name})")
    if msgtype == "m.file":
        return f"(sent a file: {name})"
    # A type this file does not know: its body is written for just that case.
    return str(content.get("body") or "(sent a message)").strip()


def newest_content(event: dict) -> dict:
    """The content of a fetched event, in the words of its last edit, which the server puts beside it."""
    edit = _mapping(_mapping(_mapping(event.get("unsigned")).get("m.relations")).get("m.replace"))
    return _mapping(_mapping(edit.get("content")).get("m.new_content")) or _mapping(event.get("content"))


def poll(content: dict) -> dict:
    asked = _mapping(content.get(POLL_START))
    return poll_note(_mapping(asked.get("question")).get(POLL_TEXT),
                     [_mapping(answer).get(POLL_TEXT) for answer in asked.get("answers") or []])


def media_segment(msgtype: str, content: dict) -> dict | None:
    """The media segment for a message the agent cannot see, or None."""
    name = str(content.get("filename") or content.get("body") or "").strip()
    if msgtype == "m.audio":
        return media("voice") if "org.matrix.msc3245.voice" in content else media("file", name=name)
    if msgtype == "m.video":
        return media("video")
    if msgtype == "m.file":
        return media("file", name=name)
    if msgtype == "m.image":
        return media("photo")
    return None


def _caption(content: dict) -> str:
    # Matrix 1.10: a media body that differs from `filename` is a caption.
    filename = str(content.get("filename") or "")
    body = str(content.get("body") or "").strip()
    return body if filename and body and body != filename else ""


def plain_text(event_type: str, content: dict) -> str:
    if event_type == POLL_START:
        return poll(content)["text"]
    if event_type == "m.sticker":
        return f"(sent a sticker: {str(content.get('body') or '').strip()})"
    msgtype = str(content.get("msgtype") or "")
    if msgtype in ("m.text", "m.notice", "m.emote"):
        return strip_reply_fallback(str(content.get("body") or ""))[0].strip()
    caption = _caption(content)
    return media_note(msgtype, content) + (f" {caption}" if caption else "")


def image_type(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif", "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    return "application/octet-stream", "bin"


def _starts_with_name(text: str, names: list[str]) -> bool:
    low = text.strip().lower()
    for name in names:
        name = name.strip().lower()
        if name and low.startswith(name) and (len(low) == len(name) or not low[len(name)].isalnum()):
            return True
    return False


class Matrix(Platform):
    kind = "matrix"

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None,
                 state: Path | None = None):
        super().__init__(values)
        self.base = str(values.get("matrix_homeserver") or "https://matrix.org").strip().rstrip("/")
        self.token = str(values.get("matrix_token") or "").strip()
        self.owner = str(values.get("matrix_owner") or "").strip()
        # Used once to sign in; only the token and device id it brings back are kept.
        self.user = str(values.get("matrix_user") or "").strip()
        self._password = str(values.get("matrix_password") or "")
        self.device_id = str(values.get("matrix_device_id") or "").strip()
        self._running = False
        self.client = client or Client(timeout=POLL_MS / 1000 + 15)
        self.state_path = state
        self.display = ""
        self.since = ""
        # room id -> {"members": n, "invited": n, "encrypted": bool, "name": str, "alias": str,
        #             "heroes": [user id], "joined": unix seconds}; what was not told is not there
        self.rooms: dict[str, dict] = {}
        self.direct: set[str] = set()
        self.names: dict[tuple[str, str], str] = {}
        self.recent: dict[str, tuple[str, str]] = {}    # event id -> (sender, text)
        self._warned: set[str] = set()
        # room id -> what it was given to do last: a slow picture or join holds up its own room only.
        self._busy: dict[str, asyncio.Task] = {}
        self._tasks: set[asyncio.Task] = set()
        # Those of them that bring messages: a picture may take longer than HAND_OVER_S.
        self._handing: set[asyncio.Task] = set()
        self._txn = 0

    # ------------------------------------------------------------ transport

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    async def call(self, method: str, path: str, *, strict: bool = False, **kwargs) -> Any:
        """One API call, waiting out M_LIMIT_EXCEEDED; the token rides in a
        header and never reaches a URL, a log or an exception."""
        url = path if path.startswith("/_matrix") else CLIENT + path
        kwargs.setdefault("timeout", CALL_TIMEOUT_S)
        for _ in range(5):
            try:
                response = await self.client.request(method, self.base + url, headers=self._headers(),
                                                      **kwargs)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"{path.split('?')[0]}: {type(exc).__name__}") from None
            try:
                answer = response.json()
            except ValueError:
                answer = None
            body = answer if isinstance(answer, dict) else {}
            code = str(body.get("errcode") or "")
            if response.status_code == 429 or code == "M_LIMIT_EXCEEDED":
                await asyncio.sleep(_retry_after(response, body))
                continue
            if code == "M_USER_LOCKED" and self._running:
                raise Denied("account_deactivated")     # locks are lifted, and the sign-in outlives them
            if code in ("M_USER_DEACTIVATED", "M_USER_LOCKED"):
                raise Refused("account_deactivated")
            if response.status_code == 401 or code in ("M_UNKNOWN_TOKEN", "M_MISSING_TOKEN"):
                # A token that worked before has expired or was signed out.
                raise Refused("sign_in_expired" if self._running else "token_rejected")
            if strict and (response.status_code in (404, 405) or answer is None):
                # Something answered, but not a Matrix homeserver.
                raise Refused("homeserver_invalid")
            if response.status_code >= 400:
                raise ConnectionError(f"{_where(path)}: {response.status_code} {code}".rstrip())
            if answer is None and response.content:
                raise ConnectionError(f"{_where(path)}: not JSON")
            return body
        raise ConnectionError(f"{_where(path)}: rate limited")

    async def _discover(self) -> None:
        """A server name like https://matrix.org may serve its API elsewhere."""
        try:
            response = await self.client.get(self.base + "/.well-known/matrix/client",
                                             timeout=15, follow_redirects=True)
            found = str(_mapping(response.json().get("m.homeserver")).get("base_url") or "")
        except (httpx.HTTPError, ValueError, AttributeError):
            return
        found = found.strip().rstrip("/")
        if found and secure_base(found):
            self.base = found

    async def check(self) -> str:
        return await self._login(strict=True)

    async def _login(self, strict: bool) -> str:
        if not secure_base(self.base):
            raise Refused("homeserver_invalid")
        if not OWNER_ID.match(self.owner) or self.owner == self.user:
            raise Refused("owner_invalid")
        await self._discover()
        if self._password and self.user and strict:
            await self._password_login()
        if not self.token:
            raise Refused("sign_in_missing")
        if strict and self.token.startswith(SHORT_LIVED):
            # Element's access tokens from a next-generation sign-in expire within minutes.
            raise Refused("token_short_lived")
        try:
            me = await self.call("GET", "/account/whoami", strict=strict)
        except ConnectionError as exc:
            if strict and " 403" in str(exc):
                raise Refused("token_rejected") from None   # an appservice token for an unknown user
            raise
        user_id = str(me.get("user_id") or "")
        if not user_id.startswith("@"):
            if strict:
                raise Refused("homeserver_invalid")
            raise ConnectionError("whoami: no user id")
        self.bot_id = user_id
        if self.owner == self.bot_id:
            raise Refused("owner_invalid")
        try:
            profile = await self.call("GET", f"/profile/{quote(user_id, safe='')}/displayname")
            self.display = str(profile.get("displayname") or "")
        except ConnectionError:
            self.display = ""
        return plain_name(self.display, user_id)

    async def _password_login(self) -> None:
        """POST /login with m.login.password, once: the token and device id are
        kept, the password is not. No refresh token is asked for, so the token
        lasts until the device is signed out."""
        try:
            flows = _mapping((await self.client.get(self.base + CLIENT + "/login", timeout=CALL_TIMEOUT_S)).json())
        except (httpx.HTTPError, ValueError):
            flows = {}
        types = {str(_mapping(f).get("type")) for f in flows.get("flows") or []}
        if flows and "m.login.password" not in types:
            raise Refused("login_unsupported")
        body = {"type": "m.login.password", "identifier": {"type": "m.id.user", "user": self.user},
                "password": self._password, "initial_device_display_name": "personagent"}
        for last in (False, True):
            try:
                response = await self.client.post(self.base + CLIENT + "/login", json=body, timeout=CALL_TIMEOUT_S)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"login: {type(exc).__name__}") from None
            try:
                answer = _mapping(response.json())
            except ValueError:
                answer = {}
            if response.status_code != 429 or last:
                break
            await asyncio.sleep(min(max(_retry_after(response, answer), LOGIN_WAIT_S), 3 * LOGIN_WAIT_S))
        if response.status_code in (400, 401, 403):
            # A full list of devices is refused like a wrong password; only this text tells.
            logger.warning("matrix: the homeserver refused the sign-in: %s", str(answer.get("error") or "")[:200])
            if answer.get("errcode") in ("M_USER_DEACTIVATED", "M_USER_LOCKED"):
                raise Refused("account_deactivated")
            raise Refused("login_rejected")
        if response.status_code >= 400 or not answer.get("access_token"):
            raise ConnectionError(f"login: {response.status_code}")
        self.token = str(answer["access_token"])
        self.device_id = str(answer.get("device_id") or "")
        self.user = str(answer.get("user_id") or self.user)
        self._password = ""
        if self.user == self.owner:     # typed without its server: leave no session on the owner's account
            await self.call("POST", "/logout", json={})
            raise Refused("owner_invalid")

    def keep(self) -> dict:
        """What is stored after the check: the token a password sign-in
        brought, never the password."""
        kept = {k: v for k, v in self.values.items() if k != "matrix_password"}
        kept["matrix_token"] = self.token
        if self.device_id:
            kept["matrix_device_id"] = self.device_id
        if self.user:
            kept["matrix_user"] = self.user
        return kept

    # ------------------------------------------------------------ state

    def _load(self) -> None:
        if self.state_path is None or not self.state_path.exists():
            return
        try:
            saved = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(saved, dict) or saved.get("user") != self.bot_id:
            return      # another account's cursor would skip or replay messages
        self.since = str(saved.get("since") or "")
        self.rooms = {str(k): dict(v) for k, v in _mapping(saved.get("rooms")).items() if isinstance(v, dict)}
        self.direct = {str(r) for r in saved.get("direct") or []}

    def _save(self) -> None:
        if self.state_path is None:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(self.state_path, json.dumps(
            {"user": self.bot_id, "since": self.since, "rooms": self.rooms,
             "direct": sorted(self.direct)}, ensure_ascii=False))

    # ------------------------------------------------------------ receiving

    async def run(self, on_event, connected) -> None:
        self._running = True
        await self._login(strict=False)
        self._load()
        failures, announced = 0, False
        while True:
            first = not self.since
            params = {"filter": FIRST_FILTER if first else SYNC_FILTER,
                      "timeout": 0 if first else POLL_MS, "set_presence": "online"}
            if self.since:
                params["since"] = self.since
            try:
                batch = await self.call("GET", "/sync", params=params, timeout=POLL_MS / 1000 + 15)
                if not batch.get("next_batch"):
                    raise ConnectionError("sync: no next_batch")
            except ConnectionError as exc:
                logger.warning("matrix: %s", exc)
                self.dropped(exc)
                announced = False
                if ": 400" in str(exc):
                    self.since = ""     # a place this server does not know, as after a move: start afresh
                await backoff_sleep(failures)
                failures += 1
                continue
            failures = 0
            if not announced:
                connected()
                announced = True
            before = set(self._busy.values())
            with self.reading():
                # The first sync is the backlog: rooms and invites are read, messages are not answered.
                self._absorb(batch, on_event, deliver=not first)
                new = set(self._busy.values()) - before
                if new:
                    await asyncio.wait(new, timeout=HAND_OVER_S)
                self.since = str(batch["next_batch"])
                self._save()

    def _hand_over(self, room_id: str, work: Callable[..., Awaitable], *args) -> None:
        task = self._beside(room_id, work, *args)
        self._handing.add(task)
        task.add_done_callback(self._handing.discard)

    def _beside(self, room_id: str, work: Callable[..., Awaitable], *args) -> asyncio.Task:
        """Do `work` beside the sync, after what the room is still busy with."""
        before = self._busy.get(room_id)

        async def turn() -> None:
            if before is not None:
                await asyncio.wait({before})
            await self._try(work, *args)

        def done(task: asyncio.Task) -> None:
            self._tasks.discard(task)
            if self._busy.get(room_id) is task:
                del self._busy[room_id]
        task = self._busy[room_id] = asyncio.create_task(turn())
        self._tasks.add(task)
        task.add_done_callback(done)
        return task

    @staticmethod
    async def _try(work: Callable[..., Awaitable], *args) -> None:
        try:
            await work(*args)
        except Exception as exc:    # one malformed event must not stop the rest
            logger.warning("matrix: something in a room was skipped (%s)", type(exc).__name__)

    def _absorb(self, batch: dict, on_event, deliver: bool) -> None:
        rooms = _mapping(batch.get("rooms"))
        for event in _mapping(batch.get("account_data")).get("events") or []:
            if isinstance(event, dict) and event.get("type") == "m.direct":
                self.direct = {str(r) for ids in _mapping(event.get("content")).values()
                               if isinstance(ids, list) for r in ids}
        for room_id in _mapping(rooms.get("leave")):
            self.rooms.pop(room_id, None)
            self.direct.discard(room_id)
        for room_id, invite in _mapping(rooms.get("invite")).items():
            self._beside(room_id, self._invite, room_id, _mapping(invite))
        for room_id, joined in _mapping(rooms.get("join")).items():
            joined = _mapping(joined)
            known = room_id in self.rooms
            room = self.rooms.setdefault(room_id, {"members": 0, "encrypted": False})
            if deliver and not known:
                room["joined"] = int(time.time())
            summary = _mapping(joined.get("summary"))
            for key, name, kind in (("m.joined_member_count", "members", int),
                                    ("m.invited_member_count", "invited", int), ("m.heroes", "heroes", list)):
                if isinstance(summary.get(key), kind):
                    room[name] = summary[key]
            batch_timeline = _mapping(joined.get("timeline"))
            timeline = [e for e in batch_timeline.get("events") or [] if isinstance(e, dict)]
            for key in ("state", "state_after"):
                for event in _mapping(joined.get(key)).get("events") or []:
                    if isinstance(event, dict):
                        self._state_event(room_id, event)
            # A room just joined is limited too: what was said before the bot came is not a gap.
            if deliver and known and batch_timeline.get("limited"):
                self._hand_over(room_id, self._fill_gap, room_id, batch_timeline.get("prev_batch"), self.since, on_event)
            for event in timeline:
                if "state_key" in event:
                    self._state_event(room_id, event)
                    if deliver and event.get("type") == "m.room.tombstone" and event.get("sender") == self.owner:
                        self._follow(event)
                elif deliver:
                    self._hand_over(room_id, self._timeline_event, room_id, event, on_event)

    def _state_event(self, room_id: str, event: dict) -> None:
        kind = event.get("type")
        content = _mapping(event.get("content"))
        if kind == "m.room.encryption":
            self.rooms[room_id]["encrypted"] = True
        elif kind == "m.room.name":
            self.rooms[room_id]["name"] = str(content.get("name") or "")
        elif kind == "m.room.canonical_alias":
            self.rooms[room_id]["alias"] = str(content.get("alias") or "")
        elif kind == "m.room.member":
            user = str(event.get("state_key") or "")
            if content.get("membership") == "join" and content.get("displayname"):
                self.names[(room_id, user)] = str(content["displayname"])

    async def _fill_gap(self, room_id: str, end: Any, start: str, on_event) -> None:
        """The messages between two syncs that were too many for the second one."""
        answer = await self.call("GET", f"/rooms/{quote(room_id, safe='')}/messages",
                                 params={"dir": "b", "from": str(end or ""), "to": start, "limit": GAP_EVENTS})
        for event in reversed(answer.get("chunk") or []):
            if isinstance(event, dict) and "state_key" not in event and event.get("event_id") not in self.recent:
                await self._try(self._timeline_event, room_id, event, on_event)

    def _follow(self, tombstone: dict) -> None:
        """The owner upgraded the room: people move on to the new one, and so does the bot."""
        room_id = str(_mapping(tombstone.get("content")).get("replacement_room") or "")
        if room_id.startswith("!"):
            self._beside(room_id, self._join, f"/join/{quote(room_id, safe='')}", {"via": self.owner.split(":", 1)[1]})

    async def _join(self, path: str, params: dict | None = None) -> None:
        for wait in (*JOIN_RETRY_S, None):
            try:
                await self.call("POST", path, json={}, params=params, timeout=JOIN_TIMEOUT_S)
                break
            except ConnectionError as exc:
                if wait is None or _REFUSED.search(str(exc)):
                    raise
                logger.warning("matrix: could not join a room yet (%s)", exc)
            await asyncio.sleep(wait)
        self.notice("")     # what the page said about an earlier invite is settled
        logger.info("matrix: joined a room of the owner")

    async def _invite(self, room_id: str, invite: dict) -> None:
        events = [e for e in _mapping(invite.get("invite_state")).get("events") or [] if isinstance(e, dict)]
        mine = next((e for e in events if e.get("type") == "m.room.member"
                     and e.get("state_key") == self.bot_id
                     and _mapping(e.get("content")).get("membership") == "invite"), None)
        if mine is None:
            return
        inviter = str(mine.get("sender") or "")
        encrypted = any(e.get("type") == "m.room.encryption" for e in events)
        path = f"/rooms/{quote(room_id, safe='')}"
        try:
            if inviter != self.owner:
                # Only the owner decides where the bot talks; anyone else would spend their model budget.
                logger.warning("matrix: declined an invite from a Matrix ID other than the owner's ID "
                               "saved on the page; if you sent it yourself, check that ID under Reconnect")
                self.notice("invite_declined")
                await self.call("POST", path + "/leave", json={})
            elif encrypted:
                logger.warning("matrix: declined an invite to an encrypted room; encryption is not supported")
                self.notice("room_encrypted")
                await self.call("POST", path + "/leave", json={"reason": ENCRYPTED_REASON})
            else:
                if _mapping(mine.get("content")).get("is_direct"):
                    self.direct.add(room_id)
                await self._join(path + "/join")
        except ConnectionError as exc:
            logger.warning("matrix: could not answer an invite (%s)", exc)

    def is_direct(self, room_id: str) -> bool:
        """Two people, or a private chat whose size the server has not said;
        one that others were brought into is a group."""
        room = self.rooms.get(room_id, {})
        people = room.get("members", 0) + room.get("invited", 0)
        return people == 2 or (people < 2 and room_id in self.direct)

    def _remember(self, event_id: str, sender: str, text: str) -> None:
        self.recent[event_id] = (sender, text)
        while len(self.recent) > RECENT_EVENTS:
            self.recent.pop(next(iter(self.recent)))

    async def _timeline_event(self, room_id: str, source: dict, on_event) -> None:
        kind = str(source.get("type") or "")
        if kind == "m.room.encrypted":
            self.rooms.setdefault(room_id, {"members": 0, "encrypted": True})["encrypted"] = True
            if room_id not in self._warned:
                self._warned.add(room_id)
                logger.warning("matrix: a room is end-to-end encrypted; its messages cannot be read")
            self.notice("room_encrypted")       # each time: a new session or a join takes it off the page
            return
        event = await self.event(room_id, source)
        if event is None:
            return
        relates = _mapping(_mapping(source.get("content")).get("m.relates_to"))
        thread = str(relates.get("event_id") or "") if relates.get("rel_type") == "m.thread" else ""
        # The bridge puts the typing sign up, only where an answer is expected.
        await on_event(event, (room_id, thread, event["message_id"]))

    async def event(self, room_id: str, source: dict) -> dict | None:
        kind = str(source.get("type") or "")
        content = _mapping(source.get("content"))
        sender = str(source.get("sender") or "")
        event_id = str(source.get("event_id") or "")
        if (kind not in ("m.room.message", "m.sticker", POLL_START) or not sender or not event_id
                or not content):
            return None
        msgtype = str(content.get("msgtype") or "")
        relates = _mapping(content.get("m.relates_to"))
        if "m.new_content" in content or relates.get("rel_type") == "m.replace":
            # An edit repeats a message: not answered again, but quoted in its new words.
            edited = str(relates.get("event_id") or "")
            if self.recent.get(edited, ("",))[0] == sender:
                self._remember(edited, sender, plain_text(kind, _mapping(content.get("m.new_content"))))
            return None
        self._remember(event_id, sender, plain_text(kind, content))
        # Notices are bot talk (answering them is how bots loop); a request to verify a device is no message.
        if sender == self.bot_id or msgtype in ("m.notice", "m.server_notice", "m.key.verification.request"):
            return None
        try:
            sent_at = int(source["origin_server_ts"]) // 1000
        except (KeyError, TypeError, ValueError):
            return None
        age = time.time() - sent_at
        if age > CATCH_UP_S:
            return None
        dm = self.is_direct(room_id)
        if not dm and sent_at < self.rooms.get(room_id, {}).get("joined", 0) - MAX_AGE_S:
            return None     # said to others before the bot came
        name = await self.member_name(room_id, sender)
        segments: list[dict] = []
        parent_id = str(_mapping(relates.get("m.in_reply_to")).get("event_id") or "")
        thread = str(relates.get("event_id") or "") if relates.get("rel_type") == "m.thread" else ""
        # In a thread, answering none of its messages in particular: the quote is there for older clients.
        follows = bool(thread) and (not parent_id or bool(relates.get("is_falling_back")))
        if follows and parent_id != thread:
            parent_id = ""      # kept in the first message, which answers the root
        body, fallback = str(content.get("body") or ""), ""
        if parent_id:
            body, fallback = strip_reply_fallback(body)
        mentions = content.get("m.mentions")
        if isinstance(mentions, dict):
            addressed = self.bot_id in (mentions.get("user_ids") or [])
        else:
            addressed = bool(self.bot_id) and self.bot_id in body
        words: list[dict] = []
        if msgtype in ("m.text", "m.emote"):
            formatted = str(content.get("formatted_body") or "")
            if content.get("format") == HTML_FORMAT and formatted:
                words = formatted_segments(formatted, self.bot_id)
            else:
                words = _trim([{"type": "text", "text": body}])
        addressed = (addressed or dm or _starts_with_name(body, [self.display, localpart(self.bot_id)])
                     or any(word["type"] == "mention" for word in words))
        if follows and not addressed:
            # A thread on the bot's message. In any other, talk after the bot's words may be between others.
            addressed = (await self._parent(room_id, thread) or ("",))[0] == self.bot_id
        if parent_id:
            parent = await self._parent(room_id, parent_id)
            quote_segment: dict = {"type": "reply", "message_id": parent_id, "text": fallback,
                                   "sender_id": "", "sender_name": ""}
            if parent:
                quote_segment.update(sender_id=parent[0], text=parent[1],
                                     sender_name=await self.member_name(room_id, parent[0]))
                addressed = addressed or parent[0] == self.bot_id
            segments.append(quote_segment)
        if age > MAX_AGE_S and not addressed:
            return None
        if kind == "m.sticker":
            image = await self._image(content)
            segments.append(dict(image, sticker=True) if image
                            else {"type": "emoji", "name": str(content.get("body") or "sticker"), "id": ""})
            text = plain_text(kind, content)
        elif msgtype in ("m.text", "m.emote"):
            if msgtype == "m.emote":
                words.insert(0, {"type": "text", "text": f"* {name} "})
            segments.extend(words)
            text = body.strip()
        else:
            text = plain_text(kind, content)
            part = await self._image(content) if msgtype == "m.image" else None
            part = part or media_segment(msgtype, content)
            segments.append(part or {"type": "text", "text": text})
            if part and _caption(content):
                segments.append({"type": "text", "text": _caption(content)})
        if not has_content(segments, self.bot_id):
            return None
        return {"conversation_type": "dm" if dm else "group",
                **({} if dm else {"conversation_id": room_id, "conversation_name": await self.room_name(room_id)}),
                "sender_id": sender, "sender_name": name, "message_id": event_id,
                "sent_at": sent_at, "addressed": bool(addressed), "text": text,
                "segments": segments, "reply_handle": room_id}

    async def room_name(self, room_id: str) -> str:
        """The room's name, else its address, else the people in it, as apps show it."""
        room = self.rooms.get(room_id, {})
        if room and "name" not in room:
            # The server leaves out what has not changed since the last sync.
            try:
                found = await self.call("GET", f"/rooms/{quote(room_id, safe='')}/state/m.room.name")
                room["name"] = str(found.get("name") or "")
            except ConnectionError as exc:
                if ": 404" in str(exc):
                    room["name"] = ""
        named = plain_name(room.get("name"), room.get("alias"))
        return named or ", ".join([await self.member_name(room_id, str(user)) for user in room.get("heroes", [])])

    async def member_name(self, room_id: str, user_id: str) -> str:
        key = (room_id, user_id)
        if key not in self.names:
            try:
                member = await self.call("GET", f"/rooms/{quote(room_id, safe='')}/state/m.room.member/"
                                                f"{quote(user_id, safe='')}")
                self.names[key] = plain_name(member.get("displayname"), localpart(user_id))
            except (ConnectionError, Refused):
                return localpart(user_id)
        return self.names[key]

    async def _parent(self, room_id: str, event_id: str) -> tuple[str, str] | None:
        if event_id in self.recent:
            return self.recent[event_id]
        try:
            source = await self.call("GET", f"/rooms/{quote(room_id, safe='')}/event/{quote(event_id, safe='')}")
        except (ConnectionError, Refused):
            return None
        if not source.get("sender"):
            return None
        found = (str(source["sender"]), plain_text(str(source.get("type") or ""), newest_content(source)))
        self._remember(event_id, *found)
        return found

    async def _image(self, content: dict) -> dict | None:
        """Authenticated media needs the token, so the bytes go inline, never a URL."""
        mxc = str(content.get("url") or "")
        size = _mapping(content.get("info")).get("size")
        if not mxc.startswith("mxc://"):
            return None     # encrypted media ("file") cannot be opened without keys
        server, _, media = mxc[len("mxc://"):].partition("/")
        if not server or not media:
            return None
        where = f"{quote(server, safe='')}/{quote(media, safe='')}"
        too_big = isinstance(size, int) and size > MAX_INLINE_IMAGE_BYTES
        for way, params in (("thumbnail", THUMBNAIL),) if too_big else (("download", None), ("thumbnail", THUMBNAIL)):
            data = await self._download(f"{self.base}/_matrix/client/v1/media/{way}/{where}", params)
            if data is None:
                data = await self._download(f"{self.base}/_matrix/media/v3/{way}/{where}", params)
            if data:
                return {"type": "image", "b64": base64.b64encode(data).decode()}
        return None

    async def _download(self, url: str, params: dict | None) -> bytes | None:
        """The bytes, b"" when too big or refused, None to try the older endpoint."""
        try:
            async with self.client.stream("GET", url, params=params, headers=self._headers(), timeout=CALL_TIMEOUT_S,
                                          follow_redirects=True) as response:
                if response.status_code in (404, 405):
                    return None     # a server from before authenticated media (Matrix 1.11)
                if response.status_code != 200:
                    return b""
                data = bytearray()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > MAX_INLINE_IMAGE_BYTES:
                        return b""
                return bytes(data)
        except httpx.HTTPError:
            return b""

    async def _typing(self, room_id: str, typing: bool) -> None:
        body: dict = {"typing": typing, **({"timeout": TYPING_MS} if typing else {})}
        try:
            await self.call("PUT", f"/rooms/{quote(room_id, safe='')}/typing/{quote(self.bot_id, safe='')}",
                            json=body, timeout=10)
        except (ConnectionError, Refused):
            pass        # an indicator must never cost a reply

    # ------------------------------------------------------------ sending

    def target(self, delivery: dict) -> tuple[str, str, str]:
        room = str(delivery.get("reply_handle") or "")
        if not room.startswith("!") or self.rooms.get(room, {}).get("encrypted"):
            raise Unsupported()
        return room, "", ""

    def _next_txn(self) -> str:
        self._txn += 1
        return f"pa{int(time.time() * 1000)}.{self._txn}.{secrets.token_hex(4)}"

    async def _post(self, room_id: str, content: dict) -> str:
        path = f"/rooms/{quote(room_id, safe='')}/send/m.room.message/{self._next_txn()}"
        try:
            answer = await self.call("PUT", path, json=content)
        except ConnectionError as exc:
            if _REFUSED.search(str(exc)) or str(exc).endswith("rate limited"):
                raise
            await asyncio.sleep(RESEND_S)
            answer = await self.call("PUT", path, json=content)
        return str(answer.get("event_id") or "")

    def place(self, target: Any) -> str:
        return target if isinstance(target, str) else str(target[0])

    def topic(self, event: dict, target: Any) -> Any:
        return target[1]        # the thread; a room has one reply_handle

    async def typing(self, target: Any) -> None:
        await self._typing(self.place(target), True)

    async def typing_done(self, target: Any) -> None:
        # Matrix keeps the sign up for TYPING_MS unless told otherwise.
        await self._typing(self.place(target), False)

    async def send(self, target: Any, items: list) -> int:
        if isinstance(target, str):
            target = (target, "", "")
        room_id, thread, reply_to = target
        if self.rooms.get(room_id, {}).get("encrypted"):
            logger.warning("matrix: not replying in an encrypted room")
            return 0
        relation = ({"rel_type": "m.thread", "event_id": thread, "is_falling_back": True,
                     "m.in_reply_to": {"event_id": reply_to or thread}} if thread else None)
        sent = 0
        try:
            for item in items:
                await self.pace(target, item)
                mention = raw_id(item.get("mention_user_id"), self.kind)
                if not mention.startswith("@") or mention == self.bot_id or self.is_direct(room_id):
                    mention = ""
                try:
                    if item.get("type") == "image" and item.get("b64"):
                        content = await self._image_content(base64.b64decode(item["b64"]))
                        await self._post(room_id, {**content, **({"m.relates_to": relation} if relation else {})})
                    elif item.get("type") == "text" and str(item.get("text") or "").strip():
                        name = (await self.member_name(room_id, mention))[:60] if mention else ""
                        for i, piece in enumerate(split_text(str(item["text"]), MAX_TEXT)):
                            content = text_content(piece, (mention, name) if i == 0 and mention else None)
                            if relation:
                                content["m.relates_to"] = relation
                            event_id = await self._post(room_id, content)
                            self._remember(event_id, self.bot_id, piece)
                    else:
                        continue
                except (ConnectionError, Refused, ValueError) as exc:
                    if not send_failed(self.kind, item, exc, sent):
                        break
                    continue
                sent += 1
        finally:
            await self._typing(room_id, False)
        return sent

    async def _image_content(self, data: bytes) -> dict:
        from PIL import Image

        mimetype, extension = image_type(data)
        filename = f"image.{extension}"
        info: dict = {"mimetype": mimetype, "size": len(data)}
        try:
            with Image.open(io.BytesIO(data)) as picture:
                info["w"], info["h"] = picture.size     # apps lay the picture out by it
        except OSError:
            pass
        uploaded = await self._upload(data, mimetype, filename)
        return {"msgtype": "m.image", "body": filename, "filename": filename, "url": uploaded,
                "info": info, "m.mentions": {}}

    async def _upload(self, data: bytes, mimetype: str, filename: str) -> str:
        for _ in range(5):
            try:
                response = await self.client.post(self.base + "/_matrix/media/v3/upload",
                                                  params={"filename": filename}, content=data,
                                                  headers={**self._headers(), "Content-Type": mimetype},
                                                  timeout=60)
            except httpx.HTTPError as exc:
                raise ConnectionError(f"upload: {type(exc).__name__}") from None
            try:
                body = _mapping(response.json())
            except ValueError:
                body = {}
            if response.status_code == 429 or body.get("errcode") == "M_LIMIT_EXCEEDED":
                await asyncio.sleep(_retry_after(response, body))
                continue
            if response.status_code == 401:
                raise Refused("token_rejected")
            uri = str(body.get("content_uri") or "")
            if response.status_code >= 400 or not uri.startswith("mxc://"):
                raise ConnectionError(f"upload: {response.status_code} {body.get('errcode') or ''}".rstrip())
            return uri
        raise ConnectionError("upload: rate limited")

    async def close(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await self.client.aclose()


def text_content(text: str, mention: tuple[str, str] | None = None) -> dict:
    """An m.text message. An empty m.mentions pings nobody, so no client
    guesses a mention from a name that happens to be in the text."""
    content: dict = {"msgtype": "m.text", "body": text, "m.mentions": {}}
    if mention:
        user_id, name = mention
        content["body"] = f"{name} {text}"
        content["format"] = HTML_FORMAT
        content["formatted_body"] = f"{pill(user_id, name)} " + html.escape(text).replace("\n", "<br>")
        content["m.mentions"] = {"user_ids": [user_id]}
    return content


def _retry_after(response: httpx.Response, body: dict) -> float:
    """Retry-After (preferred since Matrix 1.10), else retry_after_ms."""
    try:
        wait = float(response.headers.get("retry-after") or 0)
    except ValueError:
        wait = 0.0
    if not wait:
        try:
            wait = float(body.get("retry_after_ms") or 0) / 1000
        except (TypeError, ValueError):
            wait = 0.0
    return min(max(wait, 1.0), RATE_LIMIT_MAX_S)


def _where(path: str) -> str:
    return path.split("?")[0]
