"""The HTTP service: connector endpoints, health, and the agent's lifecycle."""
from __future__ import annotations

import asyncio
import contextlib
import errno
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import socket
import sys
import time
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from persona_agent import langs
from persona_agent import home

home.load_env()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.requests import ClientDisconnect

from persona_agent import __version__, preflight
from persona_agent.agent import Agent
from persona_agent.config_env import env_bool, env_int, env_str
from persona_agent.connector import CONVERSATION_TYPES, EVENT_KIND
from persona_agent.health import run_checks, all_critical_ok
from persona_agent.memstore import MemoryFileDamaged
from persona_agent.outbox import parse_pull, pull_problem
from persona_agent.paths import ROOT, runtime_dir
from persona_agent.settings import AgentSettings
from persona_agent.storage import (
    ALREADY_RUNNING, LockUnavailable, RuntimeInstanceLock, atomic_write_text)
from persona_agent import approvals, chat_api, dashboard


class RollingLogThatSurvivesAFailedRotation(RotatingFileHandler):
    """A failed rollover keeps writing to the current file instead of dropping
    the record (Windows refuses to rename a file another process holds open)."""

    def doRollover(self) -> None:
        try:
            super().doRollover()
        except OSError:
            # The base class may have closed the stream before it failed.
            if self.stream is None:
                self.stream = self._open()

    def _open(self):
        # A rollover recreates the file under the process umask; these lines
        # hold message excerpts and user ids, so every file is 0600.
        stream = super()._open()
        if os.name != "nt":
            try:
                os.chmod(self.baseFilename, 0o600)
            except OSError:
                pass
        return stream


def _is_loopback_host(host: str) -> bool:
    value = str(host or "").strip().strip("[]")
    if value.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(value).is_loopback
    except ValueError:
        return False


def _listen_host(value) -> str:
    """SERVER_HOST / --host as given; blank means loopback, never every interface."""
    return str(value or "").strip() or "127.0.0.1"


def _validate_exposure_config(
    host: str,
    onebot_secret: str,
    connector_token: str,
    api_enabled: bool = False,
    api_key: str = "",
) -> None:
    """Refuse a network bind whose connector endpoints or chat API are not authenticated.

    QQ_ONEBOT_SECRET is not required: without it a network bind turns
    /v1/onebot off (_onebot_disabled).
    """
    if _is_loopback_host(host):
        return
    if not connector_token:
        raise ValueError(
            f"listening on {host} exposes personagent to the network, so set "
            "CONNECTOR_TOKEN (the token your connector sends) in .env first, "
            "or listen on 127.0.0.1")
    if api_enabled and not api_key:
        raise ValueError(
            f"listening on {host} exposes the OpenAI-compatible API to the network, "
            "so set CHAT_API_KEY in .env first (`personagent connect api` creates one), "
            "turn the API off with CHAT_API_ENABLED=false, or listen on 127.0.0.1")
    if not onebot_secret:
        logger.info("[main] QQ_ONEBOT_SECRET is blank, so /v1/onebot is off "
                    "while personagent listens on %s", host)


def _request_peer_is_allowed(peer_host: str | None, credential: str) -> bool:
    """Fail closed when an unauthenticated endpoint is reached off-host."""
    return bool(credential) or _is_loopback_host(peer_host or "")


_LOCAL_HOST_NAMES = frozenset({"localhost", "127.0.0.1", "::1"})
_PROXY_HEADERS = ("x-forwarded-for", "forwarded", "x-real-ip",
                  "cf-connecting-ip", "via", "x-forwarded-host",
                  "x-forwarded-proto", "x-forwarded-port", "true-client-ip",
                  "x-client-ip", "x-original-forwarded-for")
_NON_LOCAL_WARNED: set[str] = set()


def _host_header_name(host: str) -> str:
    """The hostname of a Host header: port stripped, IPv6 brackets handled."""
    value = host.strip().lower()
    if value.startswith("["):
        return value[1:].split("]", 1)[0]
    return value.rsplit(":", 1)[0] if value.count(":") == 1 else value


def _non_local_header(request) -> str:
    """The header that makes a request to an endpoint with no credential set
    count as not from a local program, named for the caller; '' when local.

    A loopback peer is not enough: any web page can POST a CORS "simple
    request" to 127.0.0.1, DNS rebinding lets it read the reply, and a tunnel
    on this host forwards the internet from 127.0.0.1. Each leaves a header
    that NapCat and the connectors never send.
    """
    headers = request.headers
    if "origin" in headers:
        return "the request carries an Origin header"
    if headers.get("sec-fetch-site", "none").strip().lower() != "none":
        return "its Sec-Fetch-Site header is not none"
    if "host" in headers and _host_header_name(headers["host"]) not in _LOCAL_HOST_NAMES:
        return "its Host header is not localhost, 127.0.0.1 or ::1"
    proxy = next((name for name in _PROXY_HEADERS if name in headers), "")
    if proxy:
        return f"the request carries the proxy header {_HEADER_SPELLING.get(proxy, proxy)}"
    return ""


_HEADER_SPELLING = {"x-forwarded-for": "X-Forwarded-For", "forwarded": "Forwarded",
                    "x-real-ip": "X-Real-IP", "cf-connecting-ip": "CF-Connecting-IP",
                    "via": "Via", "x-forwarded-host": "X-Forwarded-Host",
                    "x-forwarded-proto": "X-Forwarded-Proto", "x-forwarded-port": "X-Forwarded-Port",
                    "true-client-ip": "True-Client-IP", "x-client-ip": "X-Client-IP",
                    "x-original-forwarded-for": "X-Original-Forwarded-For"}


def _credentialless_request_is_local(request) -> bool:
    """Whether a request to an endpoint with no credential set comes from a local program."""
    reason = _non_local_header(request)
    if not reason:
        return True
    if reason not in _NON_LOCAL_WARNED:
        _NON_LOCAL_WARNED.add(reason)
        logger.warning(
            "[main] refused a request to %s with no credential configured: "
            "%s, so it came from a browser, another host name or a proxy. "
            "Local programs should call http://127.0.0.1; anything "
            "else needs QQ_ONEBOT_SECRET / CONNECTOR_TOKEN set",
            request.url.path, reason)
    return False


def _refuse_non_local(request, credential: str) -> JSONResponse | None:
    """The 403 for a credentialless endpoint reached by a non-local request."""
    if credential or _credentialless_request_is_local(request):
        return None
    # The old sentence leads, so callers that match on it still do.
    return _error(403, "non_local_request",
                  "no credential is configured; only local requests accepted: "
                  + _non_local_header(request))


def _refuse_caller(request, credential: str, *,
                   token: bool = False) -> JSONResponse | None:
    """The 403 for a caller refused before admission, so it holds no slot.

    `token` adds the connector token compare; the signature needs the body."""
    # Headers first: uvicorn takes a local caller's X-Forwarded-For as the peer,
    # which would read as a caller on another machine.
    refused = _refuse_non_local(request, credential)
    if refused is not None:
        return refused
    peer = request.client.host if request.client is not None else ""
    if not _request_peer_is_allowed(peer, credential):
        return _error(403, "unauthenticated", "authentication required")
    supplied = request.headers.get("x-personagent-token", "")
    if token and credential and not _ct_equal(supplied, credential):
        return _invalid_envelope("the X-Personagent-Token header is missing" if not supplied
                                 else "X-Personagent-Token does not match CONNECTOR_TOKEN")
    return None


def _ct_equal(supplied: str, expected: str) -> bool:
    """Constant-time compare of a header value against a configured secret.

    As bytes: compare_digest raises on a non-ASCII str (one `\\xff` header
    would be a 500), and latin-1 recovers the UTF-8 bytes of a non-ASCII
    secret."""
    return hmac.compare_digest(
        str(supplied or "").encode("latin-1", "replace"),
        str(expected or "").encode("utf-8"))


# ========== Config ==========
# The HTTP layer's own settings; the agent's are AgentSettings, read in
# lifespan. Loopback by default: a network bind requires CONNECTOR_TOKEN, and
# /v1/onebot answers on one only when QQ_ONEBOT_SECRET is set.
SERVER_HOST = _listen_host(env_str("SERVER_HOST", "127.0.0.1"))
SERVER_PORT = env_int("SERVER_PORT", 8080, minimum=1, maximum=65535)
# NapCat's httpClient `secret`: set, /v1/onebot requires `x-signature: sha1=`.
QQ_ONEBOT_SECRET = env_str("QQ_ONEBOT_SECRET")
SERVER_MAX_BODY_BYTES = env_int(
    "SERVER_MAX_BODY_BYTES", 8_000_000, minimum=1, maximum=64_000_000)
# uvicorn has no body-read timeout: without one, a peer that sends one byte
# holds an admission slot forever.
BODY_READ_TIMEOUT_S = 30
QQ_ONEBOT_MAX_INFLIGHT = env_int(
    "QQ_ONEBOT_MAX_INFLIGHT", 64, minimum=1, maximum=4096)
# Its own budget: /v1/events holds a slot for a whole turn, /v1/onebot for
# milliseconds, so one counter would let connector turns 429 the webhooks.
CONNECTOR_MAX_INFLIGHT = env_int(
    "CONNECTOR_MAX_INFLIGHT", QQ_ONEBOT_MAX_INFLIGHT, minimum=1, maximum=4096)
# A long-poll holds its slot up to 30 s, so it must never take a turn's.
MAX_INFLIGHT_OUTBOX = 16
# Off: no agent; health checks answer and events are accepted, then dropped.
AGENT_ENABLED = env_bool("AGENT_ENABLED", True)
# Shared secret for /v1/events and /v1/outbox; blank admits local programs.
CONNECTOR_TOKEN = env_str("CONNECTOR_TOKEN")
CONNECTOR_MAX_EVENT_AGE_S = env_int(
    "CONNECTOR_MAX_EVENT_AGE_S", 86_400, minimum=1, maximum=604_800)
# The OpenAI-compatible API (chat_api.py): off unless switched on. Without a
# key only programs on this computer may call it.
CHAT_API_ENABLED = env_bool("CHAT_API_ENABLED", False)
CHAT_API_KEY = env_str("CHAT_API_KEY")

# ========== Logging ==========
logger = logging.getLogger("bot")


def _not_a_poll(record: logging.LogRecord) -> bool:
    """False for an answered idle poll: in a quiet night they bury every other line."""
    _client, method, path, _version, status = record.args
    return status >= 400 or not (
        path.startswith("/v1/outbox")
        or method == "GET" and path.startswith(("/health", "/api/dashboard")))


def _configure_logging() -> None:
    """Configure process logging at startup, never as an import side effect."""
    root = logging.getLogger()
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    if not root.handlers:
        stream = logging.StreamHandler()
        stream.setFormatter(formatter)
        root.addHandler(stream)
    root.setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").addFilter(_not_a_poll)

    # Console only unless the operator names a file.
    log_file = os.getenv("SERVER_LOG_FILE", "").strip()
    if not log_file:
        return
    target = Path(log_file).expanduser().resolve()
    if any(
        isinstance(handler, RotatingFileHandler)
        and Path(handler.baseFilename).resolve() == target
        for handler in root.handlers
    ):
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RollingLogThatSurvivesAFailedRotation(
        str(target), maxBytes=5_000_000, backupCount=3, encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass


agent: Optional[Agent] = None

# Strong refs to fire-and-forget tasks: asyncio holds only a weak one, so an
# unreferenced task can be collected mid-flight.
_bg_tasks: set[asyncio.Task] = set()


class AdmissionLimiter:
    """Small non-blocking admission counter for expensive webhook work.
    Lock-free: nothing awaits between the check and the count."""

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.inflight = 0

    def try_acquire(self) -> bool:
        if self.inflight >= self.limit:
            return False
        self.inflight += 1
        return True

    def release(self) -> None:
        self.inflight -= 1


class ReplayGuard:
    """Bounded timestamped nonce cache for authenticated connector envelopes.

    Persisted as an append-only log (one JSON line per nonce, no fsync), so a
    restart inside the window still refuses a replay; compacted once stale
    lines dominate it.
    """

    def __init__(
        self,
        ttl_seconds: int = 300,
        max_entries: int = 16_384,
        state_file: str | Path | None = None,
    ) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self.state_file = Path(state_file) if state_file is not None else None
        self._log_lines = 0
        # A torn last line (crash mid-append) must not swallow the next append.
        self._torn_tail = False
        self._seen: dict[str, int] = self._load()
        self._pruned_at = 0

    def _load(self) -> dict[str, int]:
        if self.state_file is None:
            return {}
        try:
            data = self.state_file.read_bytes()
        except OSError:
            return {}
        self._torn_tail = bool(data) and not data.endswith(b"\n")
        loaded: dict[str, int] = {}
        # Decoded per line: one bad byte costs its own line, not every nonce.
        for raw in data.splitlines():
            try:
                row = json.loads(raw.decode("utf-8", errors="replace"))
            except (json.JSONDecodeError, TypeError):
                continue
            self._log_lines += 1
            # One [nonce, timestamp] per line.
            pairs = [row] if isinstance(row, list) and len(row) == 2 else []
            for nonce, timestamp in pairs:
                if not isinstance(nonce, str) or not nonce or len(nonce) > 128:
                    continue
                try:
                    loaded[nonce] = int(timestamp)
                except (TypeError, ValueError, OverflowError):
                    continue
        return loaded

    def _append(self, nonce: str, timestamp: int) -> None:
        if self.state_file is None:
            return
        if self._log_lines > max(1024, 2 * len(self._seen)):
            self._compact()
            return
        line = json.dumps([nonce, timestamp], ensure_ascii=False) + "\n"
        if self._torn_tail:
            line = "\n" + line
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.state_file,
                     os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0),
                     0o600)
        try:
            os.write(fd, line.encode("utf-8"))
        finally:
            os.close(fd)
        self._torn_tail = False
        self._log_lines += 1

    def _compact(self) -> None:
        lines = "".join(json.dumps([nonce, stamp], ensure_ascii=False) + "\n"
                        for nonce, stamp in self._seen.items())
        atomic_write_text(self.state_file, lines, fsync=False)
        self._torn_tail = False
        self._log_lines = len(self._seen)

    def _prune(self, now: int) -> None:
        cutoff = now - self.ttl_seconds
        self._seen = {key: stamp for key, stamp in self._seen.items()
                      if stamp >= cutoff}
        self._pruned_at = now

    def accept(self, nonce: str, timestamp: int, now: int) -> bool:
        if now != self._pruned_at or len(self._seen) >= self.max_entries:
            self._prune(now)
        if abs(now - timestamp) > self.ttl_seconds:
            return False
        seen_at = self._seen.get(nonce)
        if seen_at is not None and seen_at >= now - self.ttl_seconds:
            return False
        if len(self._seen) >= self.max_entries:
            # Evicting a fresh nonce would reopen its replay window, so the cap
            # refuses; logged, since it otherwise looks like a bad token.
            logger.error(
                "[main] connector replay guard full (%d nonces live within %ds) "
                "— rejecting all connector requests until the window drains; "
                "raise the cap if this is legitimate traffic",
                len(self._seen), self.ttl_seconds)
            return False
        if len(self._seen) >= self.max_entries * 4 // 5:
            logger.warning(
                "[main] connector replay guard at %d/%d nonces",
                len(self._seen), self.max_entries)
        # Kept a window past arrival too, so a clock stepped back cannot
        # re-admit a pruned nonce.
        stamp = max(timestamp, now)
        self._seen[nonce] = stamp
        try:
            self._append(nonce, stamp)
        except Exception:
            # Un-burn it: the caller retries the 500 with the same nonce.
            self._seen.pop(nonce, None)
            raise
        return True


def _envelope_problem(
    body: bytes,
    headers,
    token: str,
    *,
    now: int | None = None,
    replay_guard: ReplayGuard | None = None,
) -> str:
    """What is wrong with the bearer token plus HMAC-signed timestamp/nonce/body
    envelope, '' when nothing is. Names headers only, never their values."""
    if not token:
        return ""
    supplied_token = headers.get("x-personagent-token", "")
    timestamp_raw = headers.get("x-personagent-timestamp", "")
    nonce = headers.get("x-personagent-nonce", "")
    supplied_signature = headers.get("x-personagent-signature", "")
    if not supplied_token:
        return "the X-Personagent-Token header is missing"
    if not _ct_equal(supplied_token, token):
        return "X-Personagent-Token does not match CONNECTOR_TOKEN"
    if not timestamp_raw:
        return "the X-Personagent-Timestamp header is missing"
    if not nonce:
        return "the X-Personagent-Nonce header is missing"
    if len(nonce) > 128:
        return "X-Personagent-Nonce is longer than 128 characters"
    try:
        timestamp = int(timestamp_raw)
    except (TypeError, ValueError):
        return "X-Personagent-Timestamp is not a whole number of seconds"
    mac_input = (
        str(timestamp).encode("ascii") + b"."
        + nonce.encode("utf-8") + b"." + body
    )
    expected = "sha256=" + hmac.new(
        token.encode("utf-8"), mac_input, hashlib.sha256).hexdigest()
    if not _ct_equal(supplied_signature, expected):
        return ("X-Personagent-Signature does not match: it must be sha256= and the "
                "HMAC-SHA256 of timestamp.nonce.body keyed with CONNECTOR_TOKEN")
    guard = replay_guard or _connector_replay
    now = int(time.time()) if now is None else now
    if abs(now - timestamp) > guard.ttl_seconds:
        return (f"X-Personagent-Timestamp is more than {guard.ttl_seconds} s away from "
                "the clock of this computer")
    if not guard.accept(nonce, timestamp, now):
        return "this X-Personagent-Nonce was already used, or the replay guard is full (see the log)"
    return ""


def _verify_envelope(body: bytes, headers, token: str, **kwargs) -> bool:
    """Verify bearer token plus HMAC-signed timestamp/nonce/body envelope."""
    return not _envelope_problem(body, headers, token, **kwargs)


def _event_problem(payload, *, connector: bool) -> str:
    """Which stable identity field required for deduplication is missing or
    wrong, '' when none is. Names fields only, never their values."""
    if not isinstance(payload, dict):
        return "the body is not a JSON object"
    if connector:
        required = (
            "platform", "conversation_type", "sender_id", "message_id",
            "sent_at",
        )
        missing = [key for key in required if payload.get(key) in (None, "")]
        if missing:
            return "missing required field: " + ", ".join(missing)
        if not isinstance(payload.get("platform"), str):
            return "platform must be a string"
        if ":" in payload["platform"]:
            # Ids are stored as <platform>:<id>; a colon in the name makes them ambiguous.
            return "platform must not contain ':'"
        if payload.get("conversation_type") not in CONVERSATION_TYPES:
            return "conversation_type must be one of: " + ", ".join(sorted(CONVERSATION_TYPES))
        if payload.get("conversation_type") == "group" and payload.get(
                "conversation_id") in (None, ""):
            return "missing required field for a group: conversation_id"
        if not isinstance(payload.get("segments", []), list):
            return "segments must be a list"
        return ""
    if payload.get("post_type") != "message":
        return ""
    required = ("message_type", "user_id", "message_id")
    missing = [key for key in required if payload.get(key) in (None, "")]
    if missing:
        return "missing required field: " + ", ".join(missing)
    if payload.get("message_type") == "group" and payload.get(
            "group_id") in (None, ""):
        return "missing required field for a group: group_id"
    if not isinstance(payload.get("message", []), list):
        return "message must be a list"
    return ""


def _validate_event_payload(payload: dict, *, connector: bool) -> bool:
    """Validate the stable identity fields required for deduplication."""
    return not _event_problem(payload, connector=connector)


def _event_is_fresh(
    payload: dict,
    key: str,
    *,
    now: int | None,
    max_age_seconds: int,
) -> bool:
    return not _event_age_problem(payload, key, now=now, max_age_seconds=max_age_seconds)


def _event_age_problem(payload: dict, key: str, *, now: int | None,
                       max_age_seconds: int) -> str:
    """Why `payload[key]` is not a fresh unix time, without its value; '' when it is."""
    try:
        event_time = int(payload.get(key))
    except (TypeError, ValueError, OverflowError):
        return f"{key} is not a number of unix seconds"
    current = int(time.time()) if now is None else int(now)
    limit = max(1, int(max_age_seconds))
    if event_time - current > limit:
        # Milliseconds are a thousand times the seconds: thirty years ahead and more.
        if event_time > 1000 * 10**9:
            return f"{key} is in the future; it looks like milliseconds, send seconds"
        return f"{key} is more than {limit} seconds in the future; check both clocks"
    if current - event_time > limit:
        return f"{key} is more than {limit} seconds in the past"
    return ""


def _connector_event_is_fresh(
    payload: dict,
    *,
    now: int | None = None,
    max_age_seconds: int = CONNECTOR_MAX_EVENT_AGE_S,
) -> bool:
    """Validate the event's own age independently of the envelope's."""
    return _event_is_fresh(payload, "sent_at", now=now,
                           max_age_seconds=max_age_seconds)


def _onebot_event_is_fresh(
    payload: dict,
    *,
    now: int | None = None,
    max_age_seconds: int = 300,
) -> bool:
    """Reject stale signed OneBot events before their IDs age out of dedup."""
    return _event_is_fresh(payload, "time", now=now,
                           max_age_seconds=max_age_seconds)


_onebot_admission = AdmissionLimiter(QQ_ONEBOT_MAX_INFLIGHT)
_connector_admission = AdmissionLimiter(CONNECTOR_MAX_INFLIGHT)
_outbox_admission = AdmissionLimiter(MAX_INFLIGHT_OUTBOX)
# A released file name: keep it so the nonces in it stay valid.
_connector_replay = ReplayGuard(
    state_file=runtime_dir() / "gateway_nonces.json")


class RequestBodyTooLarge(Exception):
    """Raised when a webhook body exceeds the configured byte limit."""


def _error(status: int, code: str, message: str, *,
           retry_after: int | None = None) -> JSONResponse:
    """One shape for every error: `error` is prose for a log, `code` the
    stable half a client branches on. Codes are contract: add, never reuse."""
    headers = {"Retry-After": str(retry_after)} if retry_after is not None else None
    return JSONResponse(status_code=status,
                        content={"error": message, "code": code},
                        headers=headers)


def _mark_deprecated(response: JSONResponse) -> JSONResponse:
    """Stamp a /v1/onebot response, at every return point. No `Sunset`: the
    route stays for all of 1.x."""
    response.headers["Deprecation"] = "true"
    return response


async def _read_body_limited(request: Request, limit: int) -> bytes:
    """Read a request body without buffering more than ``limit`` bytes."""
    raw_length = request.headers.get("content-length", "")
    try:
        if raw_length and int(raw_length) > limit:
            raise RequestBodyTooLarge
    except ValueError:
        pass
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise RequestBodyTooLarge
        body.extend(chunk)
    return bytes(body)


async def _read_webhook_body(request: Request) -> bytes | JSONResponse:
    """The body under the size cap and a deadline, or the error to send.

    A client hanging up mid-body gets a 400 nobody reads, instead of an ASGI
    traceback in the log."""
    try:
        return await asyncio.wait_for(
            _read_body_limited(request, SERVER_MAX_BODY_BYTES),
            BODY_READ_TIMEOUT_S)
    except RequestBodyTooLarge:
        return _error(413, "body_too_large", "request body too large")
    except asyncio.TimeoutError:
        return _error(408, "body_timeout", "request body not received in time")
    except ClientDisconnect:
        return _error(400, "client_disconnected", "client disconnected")


def _invalid_envelope(problem: str) -> JSONResponse:
    # One code for every cause; `error` names which.
    return _error(403, "invalid_envelope", f"invalid request envelope: {problem}")


def _invalid_schema(problem: str) -> JSONResponse:
    return _error(400, "invalid_schema", f"invalid event schema: {problem}")


def _json_or_none(body: bytes):
    """The parsed body, None when it is not JSON (an empty body reads as {})."""
    try:
        return json.loads(body or b"{}")
    except Exception:
        return None


async def _read_signed_body(request: Request) -> bytes | JSONResponse:
    """A connector request's body once its envelope verifies, or the error."""
    body = await _read_webhook_body(request)
    if isinstance(body, JSONResponse):
        return body
    problem = _envelope_problem(body, request.headers, CONNECTOR_TOKEN)
    if problem:
        return _invalid_envelope(problem)
    return body


def _on_bg_task_done(task: asyncio.Task) -> None:
    """Drop the strong ref and log the exception, which nothing else retrieves."""
    _bg_tasks.discard(task)
    if task.cancelled():
        return
    exc = task.exception()
    if exc is not None:
        logger.error("[main] background task %s crashed: %s: %s",
                     task.get_name(), type(exc).__name__, exc, exc_info=exc)


def _spawn(coro) -> asyncio.Task:
    """create_task + retain a strong ref until the task finishes."""
    t = asyncio.create_task(coro)
    _bg_tasks.add(t)
    t.add_done_callback(_on_bg_task_done)
    return t


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent
    _configure_logging()
    # Report config mistakes before anything is wired up; never fatal.
    preflight.log_findings(preflight.check_config())
    _validate_exposure_config(_LISTEN["host"], QQ_ONEBOT_SECRET, CONNECTOR_TOKEN,
                              CHAT_API_ENABLED, CHAT_API_KEY)
    runtime_lock = None
    if AGENT_ENABLED:
        # Claim the deployment before the agent reads any of its state.
        runtime_lock = RuntimeInstanceLock(ROOT)
        try:
            runtime_lock.acquire()
        except LockUnavailable:
            raise RuntimeError(_ALREADY_RUNNING.format(home=ROOT)) from None
        try:
            agent = Agent(AgentSettings.from_env())
            # An approval on the page or in the terminal reaches the running service through .env.
            agent.settings_env = approvals.LiveEnv(ROOT / ".env")
            # The one approvals file the page and `personagent access` use too.
            agent.approvals_file = approvals.store_path(ROOT)
            # The ledger is authoritative: repair stale views before serving.
            agent._rebuild_promoted_views(strict=True)
        except MemoryFileDamaged as error:
            runtime_lock.release()
            runtime_lock = None
            # One sentence naming the daily copy, not a traceback.
            logger.error("%s", langs.term(str(error)))
            raise SystemExit(1) from None
        except BaseException:
            runtime_lock.release()
            runtime_lock = None
            raise
        # The admin's tool servers start beside it; one that fails is reported, not fatal.
        agent.tool_hub.reports = True
        agent.tool_hub.start()
        _spawn(agent.probe_models())
        _spawn(agent.check_missed_mentions())
        _spawn(agent.loop_check_missed())
        _spawn(agent.loop_proactive())  # self-guards on PROACTIVE_ENABLED
        _spawn(agent.loop_evolve())     # self-guards on EVOLVE_AUTO_ENABLED
        _spawn(agent.loop_adoption())   # self-guards on PROMOTE_JUDGE_ENABLED
        _spawn(agent.loop_memory())     # folds self-guard on MEMORY_CALLS_PER_DAY
        _spawn(agent.stickers.bootstrap_tag_all())

        async def _recheck_then_purge():
            if await agent.visual_recheck_aesthetic_all():
                agent.stickers.purge_unfit()
        _spawn(_recheck_then_purge())
    if _dashboard_served():
        dashboard.load_token(create=True)
    logger.info("%s", _banner(_LISTEN["host"], _LISTEN["port"]))
    try:
        yield
    finally:
        # Shutdown: cancel the loops, then aclose flushes buffered state.
        tasks = list(_bg_tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if agent is not None:
            await agent.aclose()
        if runtime_lock is not None:
            runtime_lock.release()

app = FastAPI(title="personagent", version=__version__, lifespan=lifespan)
dashboard.install(app)
chat_api.install(app)

#: Where this process listens: SERVER_HOST / SERVER_PORT unless main() was given others.
_LISTEN: dict = {"host": SERVER_HOST, "port": SERVER_PORT}
_ALREADY_RUNNING = ALREADY_RUNNING


def _url_host(host: str) -> str:
    """`host` as it goes in a URL."""
    value = str(host or "").strip().strip("[]")
    return f"[{value}]" if ":" in value else value


def _dashboard_served() -> bool:
    return app.state.dashboard


def _command(sub: str) -> str:
    """`sub` spelled the way this install runs personagent."""
    return f"{dashboard._cli()} {sub}"


def _banner(host: str, port: int) -> str:
    if agent is not None and agent.enabled:
        state = f"on (model {agent.model}, lang {agent.chat_lang})"
    else:
        state = (f"OFF: {_agent_off_reason()}, so nothing gets answered; "
                 f"{_agent_off_fix()}")
    return "\n".join([f"personagent {__version__}",
                      f"  listening:  http://{_url_host(host)}:{port}",
                      f"  home:       {ROOT}",
                      f"  agent:      {state}",
                      "  callers:    " + ("checked by CONNECTOR_TOKEN" if CONNECTOR_TOKEN else
                                          "accepted from this computer only (CONNECTOR_TOKEN is blank)"),
                      "  chat API:   " + (("off (CHAT_API_ENABLED=false)" if not CHAT_API_ENABLED else
                                           f"http://{_url_host(host)}:{port}/v1, "
                                           + ("checked by CHAT_API_KEY" if CHAT_API_KEY else
                                              "this computer only (CHAT_API_KEY is blank)")))])


# /health/details caches its probes for 60 s: each spends tokens and a
# search credit.
_health_cache: dict = {"ts": 0.0, "data": None}
_health_lock = asyncio.Lock()


@app.get("/health")
async def health():
    """Cheap public liveness check; never spends upstream API credits."""
    return {
        "status": "ok",
        "agent_enabled": bool(agent and agent.enabled),
    }


@app.get("/health/details")
async def health_details(request: Request):
    """Authenticated/loopback-only diagnostics that may call paid services."""
    # Before the peer check, as on the connector endpoints.
    refused = _refuse_non_local(request, CONNECTOR_TOKEN)
    if refused is not None:
        return refused
    client_host = request.client.host if request.client else ""
    if CONNECTOR_TOKEN:
        authorized = _ct_equal(
            request.headers.get("X-Personagent-Token", ""), CONNECTOR_TOKEN)
    else:
        authorized = _is_loopback_host(client_host)
    if not authorized:
        supplied = request.headers.get("X-Personagent-Token", "")
        return _error(403, "forbidden",
                      ("X-Personagent-Token does not match CONNECTOR_TOKEN" if supplied else
                       "send the X-Personagent-Token header with CONNECTOR_TOKEN from .env")
                      if CONNECTOR_TOKEN else
                      "only this computer may ask while CONNECTOR_TOKEN in .env is blank")

    now = time.time()
    if _health_cache["data"] is None or now - _health_cache["ts"] > 60:
        async with _health_lock:
            # A concurrent poll may have refreshed it while we waited.
            now = time.time()
            if _health_cache["data"] is None or now - _health_cache["ts"] > 60:
                # Probes do blocking HTTP; run them off the event loop.
                _health_cache["data"] = await asyncio.to_thread(run_checks)
                _health_cache["ts"] = now
    results = _health_cache["data"]
    ok = all_critical_ok(results)
    return JSONResponse(
        status_code=200 if ok else 503,
        content={
            "status": "ok" if ok else "degraded",
            "agent_enabled": bool(agent and agent.enabled),
            "services": results,
        },
    )

_DIRECT_ROUTE_WARNED = False
_ONEBOT_OFF_WARNED = False


def _onebot_disabled() -> bool:
    """A network bind with no QQ_ONEBOT_SECRET: no way to tell a forged event
    from NapCat's, since a proxy on this host makes any peer look local."""
    global _ONEBOT_OFF_WARNED
    if QQ_ONEBOT_SECRET or _is_loopback_host(_LISTEN["host"]):
        return False
    if not _ONEBOT_OFF_WARNED:
        _ONEBOT_OFF_WARNED = True
        logger.warning(
            "[main] /v1/onebot refuses every request: personagent listens on "
            "%s and QQ_ONEBOT_SECRET is blank. Set QQ_ONEBOT_SECRET here and "
            "the same `secret` in NapCat's HTTP client, or forward QQ through "
            "AstrBot with CONNECTOR_QQ_PLATFORMS=aiocqhttp.", _LISTEN["host"])
    return True


def _warn_direct_route_once() -> None:
    global _DIRECT_ROUTE_WARNED
    if not _DIRECT_ROUTE_WARNED:
        _DIRECT_ROUTE_WARNED = True
        logger.warning(
            "[Agent] /v1/onebot (direct OneBot ingress) is deprecated; it keeps "
            "working throughout 1.x. The supported route for QQ is AstrBot with "
            "CONNECTOR_QQ_PLATFORMS=aiocqhttp.")


@app.post("/v1/onebot")
async def onebot_webhook(request: Request):
    """DEPRECATED direct OneBot v11 ingress (NapCat's webhook), kept for all
    of 1.x; every response carries ``Deprecation: true``. The supported QQ
    path is AstrBot with ``CONNECTOR_QQ_PLATFORMS=aiocqhttp``.

    Fire-and-forget, unlike the synchronous ``/v1/events``: the event is
    handled on a background task and the reply goes out through the OneBot
    HTTP API, so this answers only ``{"ok": true}``. Set ``QQ_ONEBOT_SECRET``
    so NapCat signs the body (``x-signature: sha1=...``); without it only
    local programs are accepted, and on a network bind the route is off (403
    ``onebot_disabled``).
    """
    _warn_direct_route_once()
    # The signature covers the body, so it is checked after admission.
    if _onebot_disabled():
        return _mark_deprecated(_error(
            403, "onebot_disabled",
            "/v1/onebot is off: this service listens on the network and "
            "QQ_ONEBOT_SECRET is not set"))
    refused = _refuse_caller(request, QQ_ONEBOT_SECRET)
    if refused is not None:
        return _mark_deprecated(refused)
    if not _onebot_admission.try_acquire():
        return _mark_deprecated(_error(
            429, "capacity_exceeded", "webhook capacity exceeded",
            retry_after=1))
    request.state.admission_handed_off = False
    try:
        return _mark_deprecated(await _onebot_webhook_admitted(request))
    finally:
        if not request.state.admission_handed_off:
            _onebot_admission.release()


async def _onebot_webhook_admitted(request: Request):
    body = await _read_webhook_body(request)
    if isinstance(body, JSONResponse):
        return body
    # Without QQ_ONEBOT_SECRET only the locality check stops a forged event.
    if QQ_ONEBOT_SECRET:
        sig = request.headers.get("x-signature", "")
        expected = "sha1=" + hmac.new(QQ_ONEBOT_SECRET.encode(), body, hashlib.sha1).hexdigest()
        if not _ct_equal(sig, expected):
            logger.warning("webhook rejected: bad/absent x-signature")
            return _error(403, "bad_signature", "bad signature")
    payload = _json_or_none(body)
    if payload is None:
        return _invalid_schema("the body is not JSON")
    # Internal markers handle_event sets; never taken from the wire.
    if isinstance(payload, dict):
        payload.pop("_connector", None)
        payload.pop("_platform", None)
    problem = _event_problem(payload, connector=False)
    if problem:
        return _invalid_schema(problem)
    if QQ_ONEBOT_SECRET and not _onebot_event_is_fresh(payload):
        return _error(403, "stale_event", "stale or missing event timestamp")
    if isinstance(payload, dict) and payload.get("message_id") not in (None, ""):
        payload["message_id"] = str(payload["message_id"])
    if agent is None or not agent.enabled:
        _warn_agent_off_once()
    if agent:
        # Off the request: NapCat never waits for the model.
        async def _safe_handle():
            try:
                await agent.handle_onebot(payload)
            finally:
                _onebot_admission.release()
        request.state.admission_handed_off = True
        _spawn(_safe_handle())
    # A JSONResponse, not a dict, so _mark_deprecated can stamp it.
    return JSONResponse(content={"ok": True})


_IGNORED_TOKEN_WARNED = False
_AGENT_OFF_WARNED = False


def _agent_off_reason() -> str:
    if not AGENT_ENABLED:
        return "AGENT_ENABLED=false"
    return f"LLM_API_KEY is not set (in {ROOT / '.env'} or the environment)"


def _agent_off_fix() -> str:
    if not AGENT_ENABLED:
        if "AGENT_ENABLED" in os.environ and "AGENT_ENABLED" not in home.FROM_ENV_FILE:
            return ("AGENT_ENABLED=false is set in the environment, which overrides .env: "
                    "unset it or set it to true there, and restart")
        return f"set AGENT_ENABLED=true in {ROOT / '.env'} and restart"
    return f"run `{_command('init')}` (or set LLM_API_KEY) and restart"


def _warn_agent_off_once() -> None:
    """An event reached an agent that cannot answer: say why, once."""
    global _AGENT_OFF_WARNED
    if _AGENT_OFF_WARNED:
        return
    _AGENT_OFF_WARNED = True
    logger.error(
        "[main] an event arrived but personagent cannot answer: %s. It replies "
        "owned=false, so the connector's own model may answer instead; %s.",
        _agent_off_reason(), _agent_off_fix())


def _warn_ignored_connector_token_once(request: Request) -> None:
    """The connector sends a token this process was not given, so nothing
    checks its envelope."""
    global _IGNORED_TOKEN_WARNED
    if (CONNECTOR_TOKEN or _IGNORED_TOKEN_WARNED
            or "x-personagent-token" not in request.headers):
        return
    _IGNORED_TOKEN_WARNED = True
    logger.warning(
        "[main] the connector sends X-Personagent-Token but CONNECTOR_TOKEN is "
        "blank here, so the token is ignored; set the same CONNECTOR_TOKEN "
        "in .env to have connector requests authenticated")


@app.post("/v1/events")
async def connector_events(request: Request):
    """Platform-neutral inbound endpoint for connectors.

    SYNCHRONOUS, unlike ``/v1/onebot``: the whole turn, debounce and every
    model call included, runs before the replies come back, so set the
    connector's HTTP timeout accordingly. A caller that gives up early does
    not stop the turn.

    Body schema: docs/connectors.md. The response is ``{"handled": bool,
    "owned": bool, "replies": [...]}``; a connector suppresses its own model
    on ``owned``, never on empty ``replies``, since silence is often the
    answer.

    Authentication is a bearer token plus an HMAC envelope over
    timestamp/nonce/body (``X-Personagent-Token``, ``-Timestamp``, ``-Nonce``,
    ``-Signature``). Errors carry a stable ``code``; branch on it, not on
    ``error``.
    """
    # The signature and replay checks run after admission, so a 429 never
    # burns a nonce.
    refused = _refuse_caller(request, CONNECTOR_TOKEN, token=True)
    if refused is not None:
        return refused
    _warn_ignored_connector_token_once(request)
    if not _connector_admission.try_acquire():
        return _error(429, "capacity_exceeded", "webhook capacity exceeded",
                      retry_after=3)
    try:
        return await _connector_events_admitted(request)
    finally:
        _connector_admission.release()


async def _connector_events_admitted(request: Request):
    body = await _read_signed_body(request)
    if isinstance(body, JSONResponse):
        return body
    if not body.strip():
        return _invalid_schema("the body is empty")
    event = _json_or_none(body)
    if event is None:
        return _invalid_schema("the body is not JSON")
    if not isinstance(event, dict):
        # JSON null, a list or a string would 500 further down.
        return _invalid_schema("the body is not a JSON object")
    if event.get("kind", EVENT_KIND) != EVENT_KIND:
        # The signature does not cover the path: refuse a signed outbox pull.
        return _error(400, "invalid_schema", f"not an event body: kind must be {EVENT_KIND}")
    problem = _event_problem(event, connector=True)
    if problem:
        return _invalid_schema(problem)
    stale = _event_age_problem(event, "sent_at", now=None,
                               max_age_seconds=CONNECTOR_MAX_EVENT_AGE_S)
    if stale:
        # The old sentence leads, so connectors that match on it still do.
        return _error(403, "stale_event", "stale or invalid sent_at: " + stale)
    event["message_id"] = str(event["message_id"])
    if agent is None or not agent.enabled:
        _warn_agent_off_once()
    if agent is None:
        return {"handled": False, "owned": False, "replies": []}
    return await agent.handle_event(event)


@app.post("/v1/outbox")
async def connector_outbox(request: Request):
    """Where a connector pulls messages nobody asked for: proactive openers,
    the follow-up question after a rejection, the excuse for a failed model
    call (docs/connectors.md, "Outbox").

    A long-poll, held up to ``wait_s`` seconds (at most 30). Each delivery is
    handed out once; the connector acks it on its next pull, and only what it
    acks as sent is remembered as said. A connector that has not pulled for
    90 seconds is treated as gone.

    Same authentication and error codes as ``/v1/events``; the body must be
    ``{"kind": "outbox.pull", ...}`` because the signature does not cover the
    path. ``404`` with code ``outbox_disabled`` means
    ``CONNECTOR_OUTBOX_ENABLED`` is off.
    """
    refused = _refuse_caller(request, CONNECTOR_TOKEN, token=True)
    if refused is not None:
        return refused
    if not _outbox_admission.try_acquire():
        return _error(429, "capacity_exceeded", "outbox capacity exceeded",
                      retry_after=5)
    try:
        return await _connector_outbox_admitted(request)
    finally:
        _outbox_admission.release()


async def _connector_outbox_admitted(request: Request):
    body = await _read_signed_body(request)
    if isinstance(body, JSONResponse):
        return body
    raw = _json_or_none(body)
    pull = parse_pull(raw) if raw is not None else None
    if pull is None:
        problem = "the body is not JSON" if raw is None else pull_problem(raw)
        return _error(400, "invalid_schema", "not an outbox pull: " + problem)
    if agent is None or not agent.connector_outbox_enabled:
        return _error(404, "outbox_disabled", "the outbox is turned off")
    return await agent.outbox.pull(**pull, disconnected=request.is_disconnected)


def _bind_problem(host: str, port: int) -> str | None:
    """Why uvicorn could not listen on host:port, or None. Binds the way
    asyncio's create_server does, then lets go."""
    try:
        infos = socket.getaddrinfo(host or None, port, type=socket.SOCK_STREAM,
                                   flags=socket.AI_PASSIVE)
    except socket.gaierror:
        return _not_an_address(host)
    bound = 0
    with contextlib.ExitStack() as stack:
        for family, kind, proto, _name, address in infos:
            try:
                sock = stack.enter_context(socket.socket(family, kind, proto))
            except OSError:
                continue  # a family this system does not offer; asyncio skips it too
            if os.name == "posix":
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if family == getattr(socket, "AF_INET6", None):
                sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            try:
                sock.bind(address)
            except OSError as exc:
                if exc.errno in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", None)):
                    return (f"port {port} is already in use on {host}: another "
                            "personagent or another program has it. Stop it, or "
                            "pick a free port with --port or SERVER_PORT")
                if exc.errno in (errno.EACCES, getattr(errno, "WSAEACCES", None)):
                    return (f"this system does not allow listening on {host}:{port}; "
                            "pick another port with --port or SERVER_PORT")
                if exc.errno in (errno.EADDRNOTAVAIL,
                                 getattr(errno, "WSAEADDRNOTAVAIL", None)):
                    continue  # e.g. ::1 with IPv6 off; uvicorn serves the rest
                return f"cannot listen on {host}:{port}: {exc.strerror or exc}"
            bound += 1
    return None if bound else _not_an_address(host)


def _not_an_address(host: str) -> str:
    return (f"SERVER_HOST={host} is not an address of this machine; use "
            "127.0.0.1 (this machine only) or 0.0.0.0 (the network)")


def startup_problem(host: str, port: int) -> str | None:
    """The one sentence that explains why this start cannot work, or None."""
    if not ROOT.is_dir():
        return (f"the home folder {ROOT} does not exist; run `personagent init` "
                "to create it, or pass --home DIR")
    from persona_agent.doctor import fix_command

    retired = preflight.retired_problem(fix_command(), ROOT)
    if retired:
        return retired
    try:
        _validate_exposure_config(host, QQ_ONEBOT_SECRET, CONNECTOR_TOKEN,
                                  CHAT_API_ENABLED, CHAT_API_KEY)
    except ValueError as exc:
        return str(exc)
    if AGENT_ENABLED:
        lock = RuntimeInstanceLock(ROOT)
        try:
            lock.acquire()
        except LockUnavailable:
            return _ALREADY_RUNNING.format(home=ROOT)
        lock.release()
        damaged = _memory_problem()
        if damaged:
            return damaged
    return _bind_problem(host, port)


def _memory_problem() -> str | None:
    """The sentence of a damaged memory file (memory.json, core_memory.json,
    episodes.json), which stops the start, or None. Reads only."""
    from persona_agent import episodes, memstore
    from persona_agent.paths import resolve_runtime_state_file

    memory_file = resolve_runtime_state_file(AgentSettings.from_env().memory_file)
    try:
        memstore.load_memory_file(memory_file)
        memstore.load_core_file(resolve_runtime_state_file("core_memory.json"))
        episodes.EpisodeStore(memory_file.with_name("episodes.json")).load()
    except MemoryFileDamaged as error:
        return str(error)
    return None


#: The exit status of a start that failed after the checks of `startup_problem`
#: passed; uvicorn's own for the same case. 2 stays the refusal a restart cannot fix.
STARTUP_FAILED = 3


def main(host: str | None = None, port: int | None = None) -> None:
    import uvicorn

    host = _listen_host(host or SERVER_HOST)
    port = port or SERVER_PORT
    problem = startup_problem(host, port)
    if problem:
        print(f"personagent: {langs.term(problem)}", file=sys.stderr)
        raise SystemExit(2)
    from persona_agent import server as served  # not __main__ under -m
    served._LISTEN.update(host=host, port=port)

    class _Server(uvicorn.Server):
        # uvicorn lets open requests finish before the lifespan shutdown, so
        # without this every restart waits out the connectors' long-polls.
        async def shutdown(self, sockets=None):
            from persona_agent import server as served  # not __main__ under -m
            if served.agent is not None:
                await served.agent.outbox.aclose()
            await super().shutdown(sockets=sockets)

    serving = _Server(uvicorn.Config("persona_agent.server:app", host=host, port=port,
                                     reload=False))
    serving.run()
    if not serving.started:
        # A start that failed (the log says why) must not end as a success: a
        # service manager or a loop restarts on the exit status. Newer uvicorn
        # exits with this status itself; older ones only return.
        raise SystemExit(STARTUP_FAILED)


if __name__ == "__main__":
    main()
