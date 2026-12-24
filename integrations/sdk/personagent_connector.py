"""Client side of the personagent connector protocol (docs/connectors.md).

A connector gets a platform message in, posts it with ``send_event`` (to
``<base URL>/v1/events``), and delivers what comes back. If the platform can
send unprompted, it also runs ``run_outbox`` with a ``deliver`` coroutine,
which pulls ``<base URL>/v1/outbox``. Signing, the loopback/HTTPS rule,
the order of a chat's messages, an agent that is restarting, at-most-once
delivery and acks are handled here; everything about the platform stays in
the connector.

Only depends on httpx, so it can be copied next to a connector as one file.
A complete example is in integrations/sdk/README.md.
"""
from __future__ import annotations

import asyncio
import collections
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Awaitable, Callable, Optional
from urllib.parse import urlsplit

import httpx

logger = logging.getLogger("personagent_connector")

#: What ``deliver`` returns: (status, sent_items). status is one of
#: "sent", "partial", "failed", "refused", "unsupported".
DeliveryResult = tuple[str, int]
Deliver = Callable[[dict], Awaitable[DeliveryResult]]

_LOOPBACK = {"localhost", "127.0.0.1", "::1"}

#: Paths under the agent's base URL (e.g. http://127.0.0.1:8080).
EVENTS_PATH = "/v1/events"
OUTBOX_PATH = "/v1/outbox"

#: Seconds between two tries to hand over an event while the agent is away.
RESEND_PAUSE_S = 1.0


def endpoint_allowed(url: str, token: str) -> bool:
    """Loopback, or HTTPS with a token: a token must never cross a network in
    clear text, and without one only a local caller is trusted."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    host = (parts.hostname or "").lower()
    if not host or parts.scheme not in ("http", "https"):
        return False
    return host in _LOOPBACK or (parts.scheme == "https" and bool(token))


def canonical_body(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def signed_headers(body: bytes, token: str, *, now: Optional[float] = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if not token:
        return headers
    timestamp = str(int(time.time() if now is None else now))
    nonce = secrets.token_hex(16)
    mac = hmac.new(token.encode("utf-8"),
                   timestamp.encode() + b"." + nonce.encode() + b"." + body,
                   hashlib.sha256).hexdigest()
    headers.update({
        "X-Personagent-Token": token,
        "X-Personagent-Timestamp": timestamp,
        "X-Personagent-Nonce": nonce,
        "X-Personagent-Signature": f"sha256={mac}",
    })
    return headers


#: The likely fix for a refused pull, by the agent's error code.
_HINTS = {
    "invalid_envelope": ": check that the token equals the agent's "
                        "CONNECTOR_TOKEN and that both clocks are right",
    "non_local_request": ": the agent has no CONNECTOR_TOKEN, so it accepts "
                         "only local programs calling 127.0.0.1",
    "unauthenticated": ": the agent has no CONNECTOR_TOKEN, so it accepts "
                       "only programs on its own machine",
}


def error_code(response: httpx.Response) -> str:
    """The agent's stable error ``code`` from a refused request, or ""."""
    try:
        return str(response.json().get("code") or "")
    except Exception:
        return ""


def error_text(response: httpx.Response) -> str:
    """The agent's own sentence about a refused request, or ""."""
    try:
        return str(response.json().get("error") or "")
    except Exception:
        return ""


def endpoint_url(base_url: str, path: str) -> str:
    """One endpoint under the agent's base URL."""
    return base_url.rstrip("/") + path


class Connector:
    """One connector instance talking to one agent at ``base_url``.

    ``resend_s``: how long events are kept while the agent cannot be
    reached, as when it restarts. One away longer gets a single try each."""

    def __init__(self, base_url: str, token: str = "", *, connector_id: str,
                 timeout_s: float = 420.0, resend_s: float = 600.0,
                 client: Optional[httpx.AsyncClient] = None):
        if not endpoint_allowed(base_url, token):
            raise ValueError("base_url must be loopback, or HTTPS with a token")
        self.events_url = endpoint_url(base_url, EVENTS_PATH)
        self.outbox_url = endpoint_url(base_url, OUTBOX_PATH)
        self.token = token
        self.connector_id = connector_id
        self.timeout_s = timeout_s
        self.resend_s = resend_s
        self._client = client
        self._owns_client = client is None
        # Delivery ids already started; a delivery is never sent twice.
        self._started: collections.deque[str] = collections.deque(maxlen=512)
        self._pending_acks: list[dict] = []
        # Events the agent does not have yet: place of arrival -> chat.
        self._waiting: dict[int, tuple] = {}
        self._arrived = 0
        self._handed_over = asyncio.Condition()
        # When the agent was first found away, until it answers again.
        self._away_since: Optional[float] = None

    async def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient()
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and self._owns_client:
            await self._client.aclose()
            self._client = None

    async def _post(self, url: str, payload: dict, timeout_s: float, **kwargs) -> httpx.Response:
        body = canonical_body(payload)
        client = await self._http()
        response = await client.post(url, content=body, timeout=timeout_s,
                                     headers=signed_headers(body, self.token), **kwargs)
        self._away_since = None
        return response

    async def send_event(self, event: dict) -> dict:
        """Post one neutral event; returns the agent's JSON response.

        The events of one chat reach the agent in the order of these calls,
        which may overlap. An event that finds the agent restarting is sent
        again for up to ``resend_s``; the agent ignores one it has answered.

        Adds ``connector_id`` when the event has none. Raises httpx errors and
        ``httpx.HTTPStatusError`` for a non-2xx answer, whose body carries the
        agent's ``code`` and ``error``; ``error_code(exc.response)`` reads the
        code."""
        event = dict(event)
        event.setdefault("connector_id", self.connector_id)
        chat = (event.get("platform"), event.get("conversation_type"),
                event.get("conversation_id") or event.get("sender_id"))
        self._arrived += 1
        place = self._arrived

        async def sent(step: str, _info: dict) -> None:
            # The answer takes the whole turn, so the next event only waits for this.
            if step.endswith("send_request_body.complete"):
                await self._hand_over(place)
        kept_since = None
        try:
            while True:
                self._waiting[place] = chat
                async with self._handed_over:
                    await self._handed_over.wait_for(lambda: self._gone(self._away_since) or not any(
                        other < place and self._waiting[other] == chat for other in self._waiting))
                try:
                    response = await self._post(self.events_url, event, self.timeout_s,
                                                extensions={"trace": sent})
                    break
                except (httpx.NetworkError, httpx.RemoteProtocolError):
                    self._waiting[place] = chat
                    kept_since = kept_since or time.monotonic()
                    if self._away_since is None:
                        self._away_since = kept_since
                        logger.info("the agent is away; messages are kept and sent again")
                    if self._gone(self._away_since) or self._gone(kept_since):
                        raise
                await asyncio.sleep(RESEND_PAUSE_S)
        finally:
            await self._hand_over(place)
        response.raise_for_status()
        return response.json()

    def _gone(self, since: Optional[float]) -> bool:
        return since is not None and time.monotonic() - since >= self.resend_s

    async def _hand_over(self, place: int) -> None:
        self._waiting.pop(place, None)
        async with self._handed_over:
            self._handed_over.notify_all()

    async def pull_once(self, *, wait_s: int = 25, max_deliveries: int = 10) -> dict:
        acks, self._pending_acks = self._pending_acks, []
        payload = {"kind": "outbox.pull", "connector_id": self.connector_id,
                   "wait_s": wait_s, "max_deliveries": max_deliveries, "acks": acks}
        try:
            response = await self._post(self.outbox_url, payload, wait_s + 10)
            response.raise_for_status()
        except Exception:
            # The agent never saw these acks; they ride on the next pull.
            self._pending_acks = acks + self._pending_acks
            raise
        return response.json()

    async def _deliver_one(self, delivery: dict, deliver: Deliver, received_at: float) -> None:
        delivery_id = str(delivery.get("delivery_id") or "")
        if not delivery_id or delivery_id in self._started:
            return
        self._started.append(delivery_id)
        ttl = float(delivery.get("expires_in_s") or 0)
        if ttl and time.monotonic() - received_at > ttl:
            status, sent = "expired", 0
        else:
            try:
                status, sent = await deliver(delivery)
            except Exception:
                logger.exception("delivery %s failed", delivery_id)
                status, sent = "failed", 0
        self._pending_acks.append({"delivery_id": delivery_id, "status": status,
                                   "sent_items": int(sent)})

    async def run_outbox(self, deliver: Deliver, *, wait_s: int = 25, idle_s: float = 1.0,
                         stop: Optional[asyncio.Event] = None) -> None:
        """Pull and deliver until ``stop`` is set.

        Deliveries are sent in the order received; the next pull carries their
        acks and goes out as soon as they are done. An empty answer that came
        back at once (an agent not holding the long-poll) waits ``idle_s``
        before the next pull, so the loop never spins."""
        backoff = 1.0
        while stop is None or not stop.is_set():
            started = time.monotonic()
            try:
                answer = await self.pull_once(wait_s=wait_s)
            except httpx.HTTPStatusError as exc:
                pause = 600.0 if exc.response.status_code == 404 else backoff
                if exc.response.status_code == 404:
                    # A warning: an unconfigured logger shows nothing below it.
                    logger.warning("agent has no outbox (turned off, or an older "
                                   "version); retrying in 10 minutes")
                else:
                    code = error_code(exc.response)
                    said = error_text(exc.response)
                    logger.warning("outbox pull refused (%s, code %s)%s%s",
                                   exc.response.status_code, code or "none",
                                   _HINTS.get(code, ""),
                                   f"; the agent said: {said}" if said else "")
                backoff = min(backoff * 2, 60.0)
                await self._sleep(pause, stop)
                continue
            except Exception as exc:
                logger.warning("outbox pull failed: %s", exc)
                await self._sleep(backoff, stop)
                backoff = min(backoff * 2, 60.0)
                continue
            backoff = 1.0
            received_at = time.monotonic()
            deliveries = answer.get("deliveries") or []
            for delivery in deliveries:
                await self._deliver_one(delivery, deliver, received_at)
            if not deliveries and received_at - started < min(idle_s, 1.0):
                await self._sleep(idle_s, stop)

    @staticmethod
    async def _sleep(seconds: float, stop: Optional[asyncio.Event]) -> None:
        if stop is None:
            await asyncio.sleep(seconds)
            return
        try:
            await asyncio.wait_for(stop.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            pass
