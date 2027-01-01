"""Personal WeChat through Tencent's iLink bot API, as documented in
Tencent's MIT-licensed openclaw-weixin repository
(https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md):
QR login, long-polled getupdates in, sendmessage out.

iLink delivers one-to-one chats; a reply must echo the context_token of the
person's latest message, so those tokens are kept on disk per person. Pictures
lie AES-128-ECB sealed on WeChat's CDN, each with a key of its own."""
from __future__ import annotations

import asyncio
import base64
import collections
import hashlib
import json
import logging
import random
import secrets
import time
from pathlib import Path
from typing import Awaitable, Callable
from urllib.parse import quote

import httpx

from .. import __version__
from .base import (MAX_INLINE_IMAGE_BYTES, TYPING_CALL_MAX_S, Client, Paused, Platform, Refused, Unsupported,
                   backoff_sleep, send_failed, media, split_text)
from ..storage import atomic_write_text

logger = logging.getLogger("personagent.direct.weixin")

# Swapped out by tests; the hour-long pause must not hold them up.
_pause = asyncio.sleep

API = "https://ilinkai.weixin.qq.com"
CDN = "https://novac2c.cdn.weixin.qq.com/c2c"
# WeChat reads the version of the protocol's own plugin here and may turn away an
# old or unknown one; the protocol notes have another host add its own after it.
PROTOCOL_VERSION = "3.0.1"
CHANNEL_VERSION = f"{PROTOCOL_VERSION}/personagent-{__version__}"
POLL_TIMEOUT_S = 35
CALL_TIMEOUT_S = 15
# The longest a received picture may take; every other chat waits for it.
PICTURE_S = 20
# The reference client's chunk size; the protocol states no server limit.
MAX_TEXT = 4000
# getupdates and sendmessage answer this when the session is paused; the
# protocol notes pause the account for an hour, then try again.
STALE_SESSION = -14
PAUSE_S = 3600
QR_TTL_S = 300
QR_REFRESHES = 3
# How long a person's typing ticket is kept, and how long until the next try without one.
TICKET_S = 12 * 3600
TICKET_RETRY_S = 300
# The character's own messages that a quote can still be matched to.
OWN_MAX = 500


def client_version(version: str) -> str:
    """The version as 0x00MMNNPP, sent as a decimal string."""
    numbers = [int(p) if p.isdigit() else 0 for p in version.split(".")[:3]]
    major, minor, patch = (numbers + [0, 0, 0])[:3]
    return str(((major & 0xFF) << 16) | ((minor & 0xFF) << 8) | (patch & 0xFF))


def app_headers() -> dict:
    return {"iLink-App-Id": "bot", "iLink-App-ClientVersion": client_version(PROTOCOL_VERSION)}


def post_headers(token: str = "") -> dict:
    headers = {**app_headers(), "Content-Type": "application/json",
               "AuthorizationType": "ilink_bot_token",
               "X-WECHAT-UIN": base64.b64encode(str(random.getrandbits(32)).encode()).decode()}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def base_info() -> dict:
    return {"channel_version": CHANNEL_VERSION, "bot_agent": f"personagent/{__version__}"}


def message_id(message: dict) -> str:
    """The message's own id, or one derived from what it holds, so that a
    message delivered twice is still recognised as one."""
    for key in ("message_id", "seq", "client_id"):
        if message.get(key) not in (None, "", 0):
            return str(message[key])
    held = json.dumps([message.get("from_user_id"), message.get("create_time_ms"), message.get("item_list")],
                      ensure_ascii=False, sort_keys=True, default=str)
    return "h" + hashlib.sha256(held.encode("utf-8")).hexdigest()[:20]


def _aes(key: bytes):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    return Cipher(algorithms.AES(key), modes.ECB())


def seal(data: bytes, key: bytes) -> bytes:
    fill = 16 - len(data) % 16
    box = _aes(key).encryptor()
    return box.update(data + bytes([fill]) * fill) + box.finalize()


def unseal(sealed: bytes, key: bytes) -> bytes:
    box = _aes(key).decryptor()
    data = box.update(sealed) + box.finalize()
    fill = data[-1] if data else 0
    if not 1 <= fill <= 16 or data[-fill:] != bytes([fill]) * fill:
        raise ValueError("wrong key")
    return data[:-fill]


def picture_key(picture: dict) -> bytes:
    """A received picture's AES key: hex, or base64 of the key or of its hex; b"" for an unsealed one."""
    if picture.get("aeskey"):
        return bytes.fromhex(str(picture["aeskey"]))
    key = base64.b64decode(str((picture.get("media") or {}).get("aes_key") or ""))
    return bytes.fromhex(key.decode("ascii")) if len(key) == 32 else key


class LoginFailed(Exception):
    """The QR login ended without credentials; the message is a code."""


async def login(client: httpx.AsyncClient, show: Callable[[str, float], None],
                ask: Callable[[bool], Awaitable[str]] | None = None) -> dict:
    """Show QR codes through `show(content, seconds it lasts)` until someone confirms one;
    returns the values to store. WeChat may show digits on the phone to be
    typed here: `ask(again)` returns them, `again` after wrong ones."""
    ended = "expired"
    for _ in range(QR_REFRESHES + 1):
        response = await client.post(f"{API}/ilink/bot/get_bot_qrcode?bot_type=3",
                                     headers=post_headers(), json={"local_token_list": []},
                                     timeout=CALL_TIMEOUT_S)
        response.raise_for_status()
        issued = response.json()
        qrcode, content = str(issued.get("qrcode") or ""), str(issued.get("qrcode_img_content") or "")
        if not qrcode or not content:
            raise LoginFailed("no_qr_code")
        show(content, QR_TTL_S)
        base, digits = API, ""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + QR_TTL_S
        while loop.time() < deadline:
            typed = f"&verify_code={quote(digits, safe='')}" if digits else ""
            try:
                answer = (await client.get(f"{base}/ilink/bot/get_qrcode_status?qrcode={quote(qrcode)}{typed}",
                                           headers=app_headers(), timeout=POLL_TIMEOUT_S + 5)).json()
            except (httpx.HTTPError, ValueError):
                answer = {"status": "wait"}
            status = answer.get("status")
            if status == "confirmed":
                if not answer.get("bot_token"):
                    raise LoginFailed("no_token")
                return {"weixin_oc_token": str(answer["bot_token"]),
                        "weixin_oc_account_id": str(answer.get("ilink_bot_id") or ""),
                        "weixin_oc_base_url": str(answer.get("baseurl") or API).rstrip("/"),
                        "weixin_oc_user_id": str(answer.get("ilink_user_id") or "")}
            if status in ("expired", "verify_code_blocked"):
                ended = status      # too many wrong digits need a new code as well
                break
            if status == "scaned_but_redirect" and answer.get("redirect_host"):
                base = "https://" + str(answer["redirect_host"]).strip("/")
            elif "need_verifycode" in str(status or ""):
                # Also spelled confirmed_but_need_verifycode.
                try:
                    digits = await asyncio.wait_for(ask(bool(digits)), deadline - loop.time()) if ask else ""
                except asyncio.TimeoutError:
                    ended = "need_verifycode"
                    break
                if not digits:
                    raise LoginFailed("need_verifycode")
                continue
            elif status == "scaned":
                digits = ""         # accepted, if there were any
            elif status == "binded_redirect":
                raise LoginFailed(status)
            await asyncio.sleep(1)
    raise LoginFailed(ended)


class Weixin(Platform):
    kind = "weixin_oc"

    def __init__(self, values: dict, *, state: Path,
                 client: httpx.AsyncClient | None = None):
        super().__init__(values)
        self.token = str(values.get("weixin_oc_token") or "")
        self.base = str(values.get("weixin_oc_base_url") or API).rstrip("/")
        self.bot_id = str(values.get("weixin_oc_account_id") or "")
        self.client = client or Client()
        self.state_path = state
        saved = self._load()
        self.cursor = str(saved.get("cursor") or "")
        self.contexts: dict[str, str] = {k: str(v) for k, v in (saved.get("contexts") or {}).items()}
        # person -> (typing ticket, when to ask for another)
        self.tickets: dict[str, tuple[str, float]] = {}
        self.signs: set[str] = set()
        # message id -> text of what the character sent
        self.own: collections.OrderedDict[str, str] = collections.OrderedDict()

    @property
    def owner(self) -> str:
        """Which login the saved state belongs to: a digest of its token, never the token."""
        return hashlib.sha256(self.token.encode("utf-8")).hexdigest()[:16]

    def _load(self) -> dict:
        if not self.state_path.exists():
            return {}
        try:
            saved = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(saved, dict) or saved.get("owner") != self.owner:
            return {}      # an ended login's cursor and reply contexts, possibly written back late
        return saved

    def _save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(self.state_path, json.dumps(
            {"owner": self.owner, "cursor": self.cursor, "contexts": self.contexts}, ensure_ascii=False))

    async def call(self, path: str, body: dict, timeout: float = CALL_TIMEOUT_S, *,
                   long_poll: bool = False) -> dict:
        try:
            response = await self.client.post(f"{self.base}/ilink/bot/{path}",
                                              headers=post_headers(self.token),
                                              json={**body, "base_info": base_info()}, timeout=timeout)
        except httpx.ReadTimeout:
            if long_poll:
                return {"ret": 0}   # a long poll that ran out is an empty answer
            raise ConnectionError(f"{path}: ReadTimeout") from None
        except httpx.HTTPError as exc:
            raise ConnectionError(f"{path}: {type(exc).__name__}") from None
        if response.status_code in (401, 403):
            raise Refused("session_expired")
        if response.status_code >= 400:
            raise ConnectionError(f"{path}: {response.status_code}")
        try:
            answer = response.json()
        except ValueError:
            raise ConnectionError(f"{path}: not JSON") from None
        if isinstance(answer, dict) and STALE_SESSION in (answer.get("ret"), answer.get("errcode")):
            raise Paused("session_paused")
        return answer if isinstance(answer, dict) else {}

    async def check(self) -> str:
        if not self.token:
            raise Refused("token_missing")
        return self.bot_id

    async def run(self, on_event, connected) -> None:
        await self.check()
        try:
            await self.call("msg/notifystart", {})
        except ConnectionError as exc:
            logger.warning("weixin: notifystart failed (%s)", exc)
        timeout, failures, announced = POLL_TIMEOUT_S, 0, False
        while True:
            try:
                answer = await self.call("getupdates", {"get_updates_buf": self.cursor}, timeout + 10,
                                         long_poll=True)
            except Paused as exc:
                logger.warning("weixin: WeChat paused the session; trying again in %d minutes", PAUSE_S // 60)
                self.dropped(exc)
                announced = False
                await _pause(PAUSE_S)
                continue
            except ConnectionError as exc:
                logger.warning("weixin: %s", exc)
                self.dropped(exc)
                announced = False
                await backoff_sleep(failures)
                failures += 1
                continue
            if answer.get("ret") not in (0, None) or answer.get("errcode") not in (0, None):
                logger.warning("weixin: getupdates answered ret=%s errcode=%s",
                               answer.get("ret"), answer.get("errcode"))
                self.dropped(None)
                announced = False
                await backoff_sleep(failures)
                failures += 1
                continue
            failures = 0
            if not announced:
                connected()
                announced = True
            if answer.get("longpolling_timeout_ms"):
                timeout = max(5, int(answer["longpolling_timeout_ms"]) // 1000)
            changed = False
            with self.reading():
                for message in answer.get("msgs") or []:
                    if not isinstance(message, dict) or message.get("message_type") != 1:
                        continue
                    uid = str(message.get("from_user_id") or "")
                    if message.get("context_token") and uid:
                        self.contexts[uid] = str(message["context_token"])
                        changed = True
                    event = self.event(message)
                    if event:
                        await self._see(event, message)
                        await on_event(event, uid)
                if answer.get("get_updates_buf"):
                    self.cursor = str(answer["get_updates_buf"])
                    changed = True
                if changed:
                    self._save()

    def event(self, message: dict) -> dict | None:
        uid = str(message.get("from_user_id") or "")
        if not uid:
            return None
        segments: list[dict] = []
        texts: list[str] = []
        for item in message.get("item_list") or []:
            kind = item.get("type")
            if item.get("ref_msg"):
                segments.append(self._quoted(item["ref_msg"]))
            if kind == 1:
                text = str((item.get("text_item") or {}).get("text") or "")
                if text:
                    texts.append(text)
                    segments.append({"type": "text", "text": text})
            elif kind == 3:
                transcript = str((item.get("voice_item") or {}).get("text") or "")
                segments.append(media("voice", transcript=transcript))
            elif kind in (2, 4, 5):
                name = str((item.get("file_item") or {}).get("file_name") or "")
                segments.append(media({2: "photo", 4: "file", 5: "video"}[kind],
                                      name=name if kind == 4 else ""))
        if not segments:
            return None
        group = str(message.get("group_id") or "")
        return {"conversation_type": "group" if group else "dm",
                **({"conversation_id": group} if group else {}),
                "sender_id": uid, "sender_name": "",
                "message_id": message_id(message),
                "sent_at": int(message.get("create_time_ms") or 0) // 1000,
                "addressed": not group, "text": "\n".join(texts), "segments": segments,
                "reply_handle": uid}

    def _quoted(self, ref: dict) -> dict:
        """The quoted message; newer WeChat versions send its id alone."""
        item = ref.get("message_item") or {}
        quoted_id = str(ref.get("svr_id") or item.get("message_id") or item.get("msg_id") or "")
        own = self.own.get(quoted_id)
        words = ((item.get("text_item") or {}).get("text") or own or ref.get("title")
                 or {2: "[image]", 3: "[voice]", 4: "[file]", 5: "[video]"}.get(item.get("type"), ""))
        return {"type": "reply", "message_id": quoted_id, "text": str(words),
                "sender_id": "" if own is None else self.bot_id, "sender_name": ""}

    async def _see(self, event: dict, message: dict) -> None:
        """Put the pictures of `message` into its event; one that cannot be had stays a mention of it."""
        pictures = [item.get("image_item") or {} for item in message.get("item_list") or [] if item.get("type") == 2]
        places = [s for s in event["segments"] if s.get("kind") == "photo"]
        for segment, picture in zip(places, pictures):
            try:
                data = await asyncio.wait_for(self._picture(picture), PICTURE_S)
            except (asyncio.TimeoutError, ConnectionError, httpx.HTTPError, httpx.InvalidURL, ValueError) as exc:
                logger.warning("weixin: a picture was not received (%s)", type(exc).__name__)
                continue
            segment.clear()
            segment.update({"type": "image", "b64": base64.b64encode(data).decode()})

    async def _picture(self, picture: dict) -> bytes:
        where = picture.get("media") or {}
        url = str(where.get("full_url") or "")
        if not url.startswith("https://"):
            url = f"{CDN}/download?encrypted_query_param={quote(str(where.get('encrypt_query_param') or ''), safe='')}"
        async with self.client.stream("GET", url, timeout=CALL_TIMEOUT_S) as response:
            response.raise_for_status()
            sealed = b""
            async for chunk in response.aiter_bytes():
                sealed += chunk
                if len(sealed) > MAX_INLINE_IMAGE_BYTES:
                    raise ValueError("too large")
        key = picture_key(picture)
        data = unseal(sealed, key) if key else sealed
        if not data:
            raise ValueError("empty")
        return data

    def target(self, delivery: dict) -> str:
        uid = str(delivery.get("reply_handle") or "")
        if not uid or uid not in self.contexts:
            raise Unsupported()
        return uid

    async def _ticket(self, target: str) -> str:
        ticket, until = self.tickets.get(target, ("", 0.0))
        if time.monotonic() >= until:
            answer = await self.call("getconfig", {"ilink_user_id": target,
                                                   "context_token": self.contexts.get(target, "")})
            ticket = str(answer.get("typing_ticket") or "") if answer.get("ret") in (0, None) else ""
            self.tickets[target] = (ticket, time.monotonic() + (TICKET_S if ticket else TICKET_RETRY_S))
        return ticket

    async def typing(self, target: str) -> None:
        ticket = await self._ticket(target)
        if not ticket:
            return
        self.signs.add(target)
        answer = await self.call("sendtyping", {"ilink_user_id": target, "typing_ticket": ticket, "status": 1})
        if answer.get("ret") not in (0, None):
            self.tickets.pop(target, None)

    async def typing_done(self, target: str) -> None:
        if target in self.signs:
            self.signs.discard(target)
            await self.call("sendtyping", {"ilink_user_id": target, "typing_ticket": await self._ticket(target),
                                           "status": 2})

    async def _upload(self, target: str, data: bytes) -> dict:
        """Store a picture on WeChat's CDN for one person; returns the message item that shows it."""
        key, name = secrets.token_bytes(16), secrets.token_hex(16)
        sealed = await asyncio.to_thread(seal, data, key)
        issued = await self.call("getuploadurl", {
            "filekey": name, "media_type": 1, "to_user_id": target, "rawsize": len(data),
            "rawfilemd5": hashlib.md5(data, usedforsecurity=False).hexdigest(), "filesize": len(sealed),
            "no_need_thumb": True, "aeskey": key.hex()})
        url = str(issued.get("upload_full_url") or "")
        if not url and issued.get("upload_param"):
            url = f"{CDN}/upload?encrypted_query_param={quote(str(issued['upload_param']), safe='')}&filekey={name}"
        if not url.startswith("https://"):
            raise ConnectionError(f"getuploadurl: {issued.get('ret')}")
        try:
            stored = await self.client.post(url, content=sealed, timeout=POLL_TIMEOUT_S,
                                            headers={"Content-Type": "application/octet-stream"})
        except httpx.HTTPError as exc:
            raise ConnectionError(f"upload: {type(exc).__name__}") from None
        reference = stored.headers.get("x-encrypted-param")
        if stored.status_code != 200 or not reference:
            raise ConnectionError(f"upload: {stored.status_code}")
        return {"type": 2, "image_item": {"mid_size": len(sealed), "media": {
            "encrypt_query_param": reference, "encrypt_type": 1,
            "aes_key": base64.b64encode(key.hex().encode()).decode()}}}

    async def _post(self, target: str, item: dict) -> None:
        answer = await self.call("sendmessage", {"msg": {
            "from_user_id": "", "to_user_id": target, "client_id": secrets.token_hex(16),
            "message_type": 2, "message_state": 2,
            "context_token": self.contexts.get(target, ""), "item_list": [item]}})
        if answer.get("ret") not in (0, None):
            raise ConnectionError(f"sendmessage: {answer.get('ret')}")
        if answer.get("message_id"):
            self.own[str(answer["message_id"])] = str((item.get("text_item") or {}).get("text") or "[image]")[:500]
            while len(self.own) > OWN_MAX:
                self.own.popitem(last=False)

    async def send(self, target: str, items: list) -> int:
        sent = 0
        for item in items:
            text = str(item.get("text") or "").strip() if item.get("type") == "text" else ""
            b64 = str(item.get("b64") or "") if item.get("type") == "image" else ""
            if not text and not b64:
                continue
            await self.pace(target, item)
            try:
                if b64:
                    await self._post(target, await self._upload(target, base64.b64decode(b64)))
                else:
                    for piece in split_text(text, MAX_TEXT):
                        await self._post(target, {"type": 1, "text_item": {"text": piece}})
            except (ConnectionError, Refused, ValueError) as exc:
                if not send_failed(self.kind, item, exc, sent):
                    break
                continue
            sent += 1
        try:
            await asyncio.wait_for(self.typing_done(target), TYPING_CALL_MAX_S)
        except (asyncio.TimeoutError, ConnectionError, Refused) as exc:
            logger.debug("weixin: the typing sign stayed up: %s", type(exc).__name__)
        return sent

    async def close(self) -> None:
        try:
            await self.call("msg/notifystop", {})
        except (ConnectionError, Refused):
            pass
        await self.client.aclose()
