"""QQ official bots through the documented API v2
(https://bot.q.qq.com/wiki/develop/api-v2/): an app access token, the
WebSocket gateway for C2C and group messages, and the v2 send endpoints.

Replies to a message are passive (carry its msg_id) while QQ allows them;
anything else is an active message, which QQ rate-limits and a person can
switch off. What a quote refers to is known by a reference id of its own
(REFIDX_...), which every message and every sent answer carries."""
from __future__ import annotations

import asyncio
import base64
import collections
import itertools
import json
import logging
import os
import random
import re
import time
from datetime import datetime
from typing import Any, Callable
from urllib.parse import quote

import httpx

from .base import (PERMISSION_MISSING, Client, Denied, Platform, Refused, Unsupported, backoff_sleep, has_content,
                   media, plain_name, send_failed, split_text, tagged_segments)

logger = logging.getLogger("personagent.direct.qq")

# Unified since 2026-08-10; the older hosts still answer and are tried second.
TOKEN_URLS = ("https://api.bot.qq.com/app/getAppAccessToken", "https://bots.qq.com/app/getAppAccessToken")
API_HOSTS = ("https://api.bot.qq.com", "https://api.sgroup.qq.com")
GROUP_AND_C2C_EVENT = 1 << 25
# QQ states no text limit, only an error when one is exceeded.
MAX_TEXT = 2000
# How long a message can be replied to passively (a group's too since November 2026), and how many
# times: in a group 5, or 50 where the bot's developer owns or runs it; QQ says which by refusing.
PASSIVE_S = 60 * 60
PASSIVE_REPLIES = {"group": 50, "c2c": 4}
# Refusals of the msg_id itself: expired, unknown, answered often enough.
REPLY_OVER = {304027, 304103, 40034005, 40034024, 40034031, 40034036, 40034128}
# The msg_seq is used up: on a repeat, the message went out after all.
SEQ_USED = {40034014, 40054005}
# The group's owner has not let the bot speak without being called.
NOT_UNASKED = 40034105
TOKEN_LAPSED = 40011027
# Token errors that pass; the others mean a wrong AppID or AppSecret.
TOKEN_BUSY = {100001}
# How often a send QQ failed on its side (a 5xxxxxxx code) is repeated.
RESENDS = 2
# The typing sign: private chats only, up for as long as asked.
SIGN_S = 30
# Quotable messages remembered per bot, and how much of the bot's own text.
KNOWN_MAX = 1000
KNOWN_CHARS = 500
FATAL = {4914: "bot_offline", 4915: "bot_banned", 4013: "invalid_intents", 4014: "intents_not_allowed",
         4010: "invalid_shard", 4011: "sharding_required", 4012: "invalid_api_version"}
# The only gateway errors a session survives; after any other, identify again.
RESUMABLE = {4008, 4009}
# An @ of the bot can arrive both as a group @-message and as a plain group
# message with one id; the plain copy waits this long for the @ copy.
AT_GRACE_S = 1.5
# A face in a message's text; `ext` is base64 JSON that holds its name.
FACE = re.compile(r'<faceType=\d+,faceId="(\d*)",ext="([^"]*)">')
# A person in a text, by openid.
AT = re.compile(r"<@!?(\w+)>")
# message_type: several messages in one, a forwarded chat record, a quote.
SEVERAL, RECORD, QUOTING = 101, 102, 103

# Scan to bind, as Tencent's MIT-licensed qqbot-agent-sdk does it
# (onboard.py): mobile QQ creates or picks a bot when someone confirms the
# page, and the portal returns its secret sealed with a key only we hold.
PORTAL = "https://q.qq.com"
BIND_PAGE = PORTAL + "/qqbot/openclaw/connect.html?task_id={task}&_wv=2"
BIND_TTL_S = 300
BIND_REFRESHES = 3
BIND_POLL_S = 2


class Failed(ConnectionError):
    """QQ answered a request with an error."""

    def __init__(self, path: str, code: int):
        super().__init__(f"{path}: {code}")
        self.code = code


class BindFailed(Exception):
    """A scan that did not end in a bot: expired, refused or unreadable."""


async def _portal(client: httpx.AsyncClient, path: str, payload: dict) -> dict:
    # Without Accept the portal answers with an anti-bot page, not JSON.
    response = await client.post(PORTAL + path, json=payload, timeout=10,
                                 headers={"Accept": "application/json"})
    response.raise_for_status()
    answer = response.json()
    if answer.get("retcode") != 0:
        raise BindFailed(f"retcode {answer.get('retcode')}")
    return answer.get("data") or {}


def _unseal(sealed: str, key: str) -> str:
    """AES-256-GCM: a 12-byte IV, then the ciphertext and its 16-byte tag."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    try:
        raw = base64.b64decode(sealed, validate=True)
        return AESGCM(base64.b64decode(key)).decrypt(raw[:12], raw[12:], None).decode("utf-8")
    except (InvalidTag, ValueError):
        # binascii.Error and UnicodeDecodeError are ValueErrors too.
        raise BindFailed("unreadable secret") from None


async def bind(client: httpx.AsyncClient, show: Callable[[str, float], None]) -> dict:
    """Show bind pages through `show(url, seconds it lasts)` until someone confirms one in
    mobile QQ; returns the values to store."""
    # Missing, it would fail only after someone confirmed, losing that bot's secret.
    import cryptography.hazmat.primitives.ciphers.aead  # noqa: F401

    loop = asyncio.get_running_loop()
    for _ in range(BIND_REFRESHES + 1):
        key = base64.b64encode(os.urandom(32)).decode()
        task = str((await _portal(client, "/lite/create_bind_task", {"key": key})).get("task_id") or "")
        if not task:
            raise BindFailed("no task")
        show(BIND_PAGE.format(task=quote(task)), BIND_TTL_S)
        deadline = loop.time() + BIND_TTL_S
        while loop.time() < deadline:
            await asyncio.sleep(BIND_POLL_S)
            try:
                result = await _portal(client, "/lite/poll_bind_result", {"task_id": task})
            except (httpx.HTTPError, ValueError):
                continue    # one lost poll; the deadline still holds
            if result.get("status") == 2:
                appid = str(result.get("bot_appid") or "")
                sealed = str(result.get("bot_encrypt_secret") or "")
                if not appid.strip("0") or not sealed:
                    raise BindFailed("no credentials")
                return {"appid": appid, "secret": _unseal(sealed, key)}
            if result.get("status") == 3:
                break       # expired: show a new page
    raise BindFailed("expired")


def _face_name(match: re.Match) -> str:
    """[微笑], the way QQ shows a face where it cannot draw it."""
    try:
        name = str(json.loads(base64.b64decode(match[2]))["text"]).strip("/[] ")
    except (ValueError, KeyError, TypeError):
        name = ""
    return f"[{name or 'face'}]"


def _face_tag(match: re.Match) -> str:
    return f"<:{_face_name(match)[1:-1]}:{match[1] or 0}>"


def _elements(elements: Any):
    """The messages inside another one, nested ones included."""
    for element in elements or []:
        yield element
        yield from _elements(element.get("msg_elements"))


def _files(attachments: Any) -> list[dict]:
    segments = []
    for attachment in attachments or []:
        url = str(attachment.get("url") or "")
        if url.startswith("//"):
            url = "https:" + url
        kind = str(attachment.get("content_type") or "")
        if kind.startswith("image/") and url.startswith("http"):
            segments.append({"type": "image", "url": url})
        elif kind.startswith("image/"):
            segments.append(media("photo"))
        elif kind.startswith(("voice", "audio/")):
            segments.append(media("voice", transcript=attachment.get("asr_refer_text")))
        elif kind.startswith("video/"):
            segments.append(media("video"))
        else:
            segments.append(media("file", name=attachment.get("filename")))
    return segments


def _said(element: dict, names: dict[str, str], face: Callable = _face_tag) -> str:
    """The text of a message or of one inside it; nobody reads a raw openid."""
    text = str(element.get("content") or "").strip()
    card = element.get("ark_data") or {}
    if not text and card:
        about = plain_name((card.get("fields") or {}).get("title"), card.get("prompt"))
        text = f"[{card.get('ark_name') or 'card'}] {about}".strip()
    text = text.replace("<@all>", "@全体成员")
    return FACE.sub(face, AT.sub(lambda m: m[0] if m[1] in names else "@someone", text))


def _in_words(element: dict) -> str:
    """A quoted message as text, a picture or a voice note named as such."""
    words = [_said(element, {}, _face_name)]
    for part in _files(element.get("attachments")):
        what = part.get("transcript") or part.get("name")
        words.append(f"[{part.get('kind') or 'image'}{f': {what}' if what else ''}]")
    return " ".join(word for word in words if word)


def _path(target: tuple[str, str], what: str) -> str:
    scene, ident = target
    return f"/v2/{'groups' if scene == 'group' else 'users'}/{ident}/{what}"


def _scene(data: dict, key: str) -> str:
    """A value of message_scene.ext, a list of key=value strings."""
    for entry in (data.get("message_scene") or {}).get("ext") or []:
        name, _, value = str(entry).partition("=")
        if name == key:
            return value
    return ""


class QQ(Platform):
    kind = "qq_official"
    # Missing intents are refused only when the gateway session opens.
    refuses_in_session = True

    def __init__(self, values: dict, *, client: httpx.AsyncClient | None = None, connect=None):
        super().__init__(values)
        self.app_id = str(values.get("appid") or "")
        self.secret = str(values.get("secret") or "")
        self.bot_id = self.app_id       # until the session names it
        self.client = client or Client(timeout=30)
        self._connect = connect
        self.token, self.token_until = "", 0.0
        self.api = API_HOSTS[0]
        self.session_id, self.seq = "", None
        self.seen: collections.deque[str] = collections.deque(maxlen=512)
        # mid -> (timer, event, target) for plain group messages waiting for an @ copy
        self.held: dict[str, tuple[asyncio.Task, dict, tuple[str, str]]] = {}
        # (scene, id) -> [msg_id, received monotonic, replies used]
        self.passive: dict[tuple[str, str], list] = {}
        # reference id -> (message id, sender id, sender name, text)
        self.known: collections.OrderedDict[str, tuple[str, str, str, str]] = collections.OrderedDict()
        # target -> when its typing sign needs putting up again
        self.signed: dict[tuple[str, str], float] = {}
        # Clear of the msg_seq replies use: QQ drops a repeated pair.
        self.sign_seq = itertools.count(1000)

    async def access_token(self) -> str:
        if self.token and time.monotonic() < self.token_until:
            return self.token
        for url in TOKEN_URLS:
            try:
                response = await self.client.post(url, json={"appId": self.app_id, "clientSecret": self.secret})
                answer = response.json()
            except (httpx.HTTPError, ValueError):
                continue
            if isinstance(answer, dict) and answer.get("access_token"):
                self.token = str(answer["access_token"])
                # QQ hands out a new token in its last 60 seconds.
                self.token_until = time.monotonic() + max(60, int(answer.get("expires_in") or 7200) - 60)
                return self.token
            if isinstance(answer, dict) and answer.get("code") in TOKEN_BUSY:
                raise Failed("token", answer["code"])
            if response.status_code < 500 and isinstance(answer, dict) and answer.get("code") is not None:
                # Wrong credentials come back as a code with HTTP 200.
                raise Refused("app_rejected")
            # Anything else is QQ having trouble: try the other host.
        raise ConnectionError("token endpoint unavailable")

    async def rest(self, method: str, path: str, **kwargs) -> Any:
        try:
            return await self._ask(method, path, **kwargs)
        except Failed as exc:
            if exc.code not in (401, TOKEN_LAPSED):
                raise
        # Turned down unread for an old token: once more with a new one.
        self.token = ""
        return await self._ask(method, path, **kwargs)

    async def _ask(self, method: str, path: str, **kwargs) -> Any:
        token = await self.access_token()
        headers = {"Authorization": f"QQBot {token}"}
        for host in (self.api, *[h for h in API_HOSTS if h != self.api]):
            try:
                response = await self.client.request(method, host + path, headers=headers, **kwargs)
            except (httpx.ConnectError, httpx.ConnectTimeout):
                continue        # never reached this host: the other one is safe to try
            except httpx.HTTPError as exc:
                # It may have arrived; repeating a send could post it twice.
                raise ConnectionError(f"{path}: {type(exc).__name__}") from None
            self.api = host
            try:
                answer = response.json() if response.content else None
            except ValueError:
                answer = None
            said = answer if isinstance(answer, dict) else {}
            if response.status_code == 401:     # the token, whichever of several codes the body names
                raise Failed(path, 401)
            if response.status_code >= 400 or said.get("err_code"):
                # Older endpoints name the error `code`.
                code = int(said.get("err_code") or said.get("code") or response.status_code)
                raise Denied(PERMISSION_MISSING) if code == NOT_UNASKED else Failed(path, code)
            return answer
        raise ConnectionError(f"{path}: unreachable")

    async def check(self) -> str:
        if not self.app_id or not self.secret:
            raise Refused("app_rejected")
        await self.access_token()
        return self.app_id

    async def _open(self, url: str):
        if self._connect is not None:
            return await self._connect(url)
        import websockets

        return await websockets.connect(url, max_size=None, open_timeout=30)

    async def run(self, on_event, connected) -> None:
        await self.check()
        failures = 0

        def up() -> None:
            nonlocal failures
            failures = 0
            connected()
        while True:
            cause = None
            try:
                gateway = (await self.rest("GET", "/gateway/bot"))["url"]
                await self._session(gateway, on_event, up)
            except Refused:
                raise
            except Exception as exc:
                logger.warning("qq: gateway dropped (%s)", type(exc).__name__)
                cause = exc
            self.dropped(cause)
            # After an orderly close too: QQ allows 1000 connections a day.
            await backoff_sleep(failures)
            failures += 1

    async def _session(self, url: str, on_event, connected) -> None:
        socket = await self._open(url)
        heartbeat = None
        try:
            hello = json.loads(await socket.recv())
            interval = hello["d"]["heartbeat_interval"] / 1000

            async def beat() -> None:
                while True:
                    await asyncio.sleep(interval)
                    await socket.send(json.dumps({"op": 1, "d": self.seq}))

            heartbeat = asyncio.create_task(beat())
            token = await self.access_token()
            if self.session_id:
                await socket.send(json.dumps({"op": 6, "d": {
                    "token": f"QQBot {token}", "session_id": self.session_id, "seq": self.seq}}))
            else:
                await socket.send(json.dumps({"op": 2, "d": {
                    "token": f"QQBot {token}", "intents": GROUP_AND_C2C_EVENT,
                    "shard": [0, 1], "properties": {}}}))
            async for raw in socket:
                frame = json.loads(raw)
                if frame.get("s") is not None:
                    self.seq = frame["s"]
                op = frame.get("op")
                if op == 7:
                    return
                if op == 9:
                    self.session_id, self.seq = "", None
                    await asyncio.sleep(1 + 4 * random.random())
                    return
                if op == 0:
                    await self._dispatch(frame.get("t"), frame.get("d") or {}, on_event, connected)
        finally:
            if heartbeat is not None:
                heartbeat.cancel()
            code = getattr(socket, "close_code", None)
            await socket.close()
            if code in FATAL:
                raise Refused(FATAL[code])
            if code and 4000 <= code < 5000 and code not in RESUMABLE:
                self.session_id, self.seq = "", None
                if code == 4004:    # the token lapsed: get a new one
                    self.token = ""

    async def _dispatch(self, name: str, data: dict, on_event, connected) -> None:
        if name == "READY":
            self.session_id = str(data.get("session_id") or "")
            user = data.get("user") or {}
            self.bot_id = str(user.get("id") or self.app_id)
            self.account = plain_name(user.get("username"))
            connected()
        elif name == "RESUMED":
            connected()
        elif name in ("C2C_MESSAGE_CREATE", "GROUP_AT_MESSAGE_CREATE", "GROUP_MESSAGE_CREATE"):
            mid = str(data.get("id") or "")
            if not mid:
                return
            # QQ may push one message more than once, and an @ both ways.
            if name == "GROUP_AT_MESSAGE_CREATE" and mid in self.held:
                self.held.pop(mid)[0].cancel()  # the @ copy replaces the plain one
            elif mid in self.seen:
                return
            else:
                self.seen.append(mid)
            event, target = self.event(name, data)
            if not event:
                return
            if name == "GROUP_MESSAGE_CREATE":
                timer = asyncio.create_task(self._release(mid, on_event))
                self.held[mid] = (timer, event, target)
                return
            # Earlier plain messages of this group go first, so order holds
            # and the passive reply below refers to this message.
            for earlier, (timer, held_event, held_target) in list(self.held.items()):
                if held_target == target:
                    timer.cancel()
                    del self.held[earlier]
                    await on_event(held_event, held_target)
            self.passive[target] = [mid, time.monotonic(), 0]
            await on_event(event, target)

    async def _release(self, mid: str, on_event) -> None:
        """Hand over a plain group message no @ copy has replaced."""
        await asyncio.sleep(AT_GRACE_S)
        _, event, target = self.held.pop(mid)
        self.passive[target] = [mid, time.monotonic(), 0]
        await on_event(event, target)

    def event(self, name: str, data: dict) -> tuple[dict | None, tuple[str, str]]:
        author = data.get("author") or {}
        is_dm = name == "C2C_MESSAGE_CREATE"
        uid = str(author.get("user_openid") if is_dm else author.get("member_openid") or author.get("id") or "")
        target = ("c2c", uid) if is_dm else ("group", str(data.get("group_openid") or ""))
        if not uid or author.get("bot"):
            return None, target
        name_of_sender = plain_name(author.get("member_nickname"), author.get("username"))
        kind = data.get("message_type")
        names, me = {}, []
        for mention in data.get("mentions") or []:
            ident = str(mention.get("member_openid") or mention.get("id") or "")
            names[ident] = plain_name(mention.get("member_nickname"), mention.get("nickname"),
                                      mention.get("username"))
            if mention.get("is_you") and mention.get("scope") != "all":
                me.append(ident)
        if name == "GROUP_AT_MESSAGE_CREATE":
            # The one person QQ leaves out of this event's mentions is the bot.
            me += [ident for ident in AT.findall(str(data.get("content"))) if ident not in names and ident != "all"]
            names.update(dict.fromkeys(me, ""))
        text = _said(data, names)
        quoted = self._quoted(data) if kind == QUOTING else {}
        segments: list[dict] = [quoted] if quoted else []
        addressed = bool(me or name != "GROUP_MESSAGE_CREATE"
                         or quoted and self.bot_id and quoted["sender_id"] == self.bot_id)
        files = _files(data.get("attachments"))
        if kind in (SEVERAL, RECORD):
            said = [_said(element, names) for element in _elements(data.get("msg_elements"))]
            text = "\n".join([line for line in (text, *said) if line and (line is text or line not in text)])
            for element in _elements(data.get("msg_elements")):
                files.extend(part for part in _files(element.get("attachments")) if part not in files)
        at = f"<@{self.bot_id}>"
        for ident in me:
            text = text.replace(f"<@{ident}>", at)
        words = text.replace(at, "").strip()
        if kind == RECORD:
            segments.append({"type": "forward", "name": ""})
            text = words
        elif name == "GROUP_AT_MESSAGE_CREATE" and at not in text:
            text = f"{at} {text}"
        segments.extend([*tagged_segments(text, names), *files])
        self._remember(_scene(data, "msg_idx"), str(data.get("id")), uid, name_of_sender)
        # "@bot" on a quote asks about what is quoted.
        if not has_content(segments, self.bot_id) and not (addressed and quoted.get("text")):
            return None, target
        try:
            sent_at = int(datetime.fromisoformat(str(data.get("timestamp"))).timestamp())
        except ValueError:
            sent_at = int(time.time())
        handle = f"{target[0]}:{target[1]}"
        return ({"conversation_type": "dm" if is_dm else "group",
                 **({} if is_dm else {"conversation_id": target[1]}),
                 "sender_id": uid, "sender_name": name_of_sender,
                 "message_id": str(data.get("id")), "sent_at": sent_at,
                 "addressed": addressed, "text": words, "segments": segments,
                 "reply_handle": handle}, target)

    def _remember(self, ref: str, message_id: str, sender_id: str, name: str = "", text: str = "") -> None:
        if ref:
            self.known[ref] = (message_id, sender_id, name, text[:KNOWN_CHARS])
            while len(self.known) > KNOWN_MAX:
                self.known.popitem(last=False)

    def _quoted(self, data: dict) -> dict:
        """The quoted message, with who wrote it when it passed through here."""
        element = (data.get("msg_elements") or [{}])[0]
        ref = _scene(data, "ref_msg_idx") or str(element.get("msg_idx") or "")
        message_id, sender_id, name, text = self.known.get(ref, (ref, "", "", ""))
        return {"type": "reply", "message_id": message_id, "text": _in_words(element) or text,
                "sender_id": sender_id, "sender_name": name}

    def target(self, delivery: dict) -> tuple[str, str]:
        scene, _, ident = str(delivery.get("reply_handle") or "").partition(":")
        if scene not in ("group", "c2c") or not ident:
            raise Unsupported()
        return scene, ident

    def _answers(self, target: tuple[str, str]) -> list | None:
        """The message a passive reply can still refer to."""
        passive = self.passive.get(target)
        if (passive and time.monotonic() - passive[1] < PASSIVE_S
                and passive[2] < PASSIVE_REPLIES[target[0]]):
            return passive
        return None

    async def typing(self, target: tuple[str, str]) -> None:
        passive = self._answers(target)
        now = time.monotonic()
        if target[0] != "c2c" or passive is None or now < self.signed.get(target, 0.0):
            return
        self.signed[target] = now + SIGN_S - 5
        await self.rest("POST", _path(target, "messages"), json={
            "msg_type": 6, "input_notify": {"input_type": 1, "input_second": SIGN_S},
            "msg_id": passive[0], "msg_seq": next(self.sign_seq)})

    async def _post(self, target: tuple[str, str], body: dict) -> str:
        """Send one message, passively while QQ takes replies to the last one
        received; returns the reference id a quote of it will carry."""
        while True:
            passive = self._answers(target)
            refers = {}
            if passive is not None:
                passive[2] += 1
                refers = {"msg_id": passive[0], "msg_seq": passive[2]}
            try:
                ref = await self._post_once(target, {**body, **refers}, bool(refers))
            except Denied:
                self.permission(target, {}, missing=True)
                raise
            except Failed as exc:
                if passive is None or exc.code not in REPLY_OVER | SEQ_USED:
                    raise
                if exc.code in REPLY_OVER:
                    passive[2] = PASSIVE_REPLIES[target[0]]
            else:
                if passive is None:
                    self.permission(target, {}, missing=False)
                return ref

    async def _post_once(self, target: tuple[str, str], body: dict, repeatable: bool) -> str:
        attempt = 0
        while True:
            try:
                answer = await self.rest("POST", _path(target, "messages"), json=body) or {}
            except Failed as exc:
                if attempt and exc.code in SEQ_USED:
                    return ""
                # Only a msg_id with a msg_seq keeps a repeat from being posted twice.
                if not repeatable or attempt >= RESENDS or not 50_000_000 <= exc.code < 60_000_000:
                    raise
                await asyncio.sleep(2 ** attempt + random.random())
                attempt += 1
            else:
                self.signed.pop(target, None)
                return str((answer.get("ext_info") or {}).get("ref_idx") or "")

    async def _picture(self, target: tuple[str, str], b64: str) -> dict:
        """Upload a picture for this chat; returns the message that shows it."""
        name = "picture.gif" if b64.startswith("R0lG") else "picture.jpg" if b64.startswith("/9j/") else "picture.png"
        stored = await self.rest("POST", _path(target, "files"), json={
            "file_type": 1, "file_name": name, "file_data": b64, "srv_send_msg": False})
        return {"msg_type": 7, "media": {"file_info": str((stored or {}).get("file_info") or "")}}

    async def send(self, target: tuple[str, str], items: list) -> int:
        sent = 0
        for item in items:
            text = str(item.get("text") or "").strip() if item.get("type") == "text" else ""
            b64 = str(item.get("b64") or "") if item.get("type") == "image" else ""
            if not text and not b64:
                continue
            await self.pace(target, item)
            try:
                if b64:
                    bodies = [await self._picture(target, b64)]
                else:
                    bodies = [{"msg_type": 0, "content": piece} for piece in split_text(text, MAX_TEXT)]
                for body in bodies:
                    self._remember(await self._post(target, body), "", self.bot_id,
                                   text=str(body.get("content") or "[image]"))
            except (ConnectionError, Refused) as exc:
                if not send_failed(self.kind, item, exc, sent):
                    break
                continue
            sent += 1
        return sent

    @property
    def taking_in(self) -> bool:
        """A plain group message waiting for its @ copy has arrived as well."""
        return bool(self.held) or super().taking_in

    async def close(self) -> None:
        for timer, _, _ in self.held.values():
            timer.cancel()
        self.held.clear()
        await self.client.aclose()
