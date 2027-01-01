"""What every direct connector shares: stored credentials, the status file the
local page reads, text splitting, and the bridge between one platform and the
agent's connector protocol (docs/connectors.md)."""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import importlib.util
import json
import logging
import os
import random
import re
import time
import weakref
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

import httpx

from .. import home as homes
from ..storage import atomic_write_text, past_others

logger = logging.getLogger("personagent.direct")

# The agent refuses a request body over 8 MB, and base64 adds a third.
MAX_INLINE_IMAGE_BYTES = 4_000_000
MAX_CONCURRENT_TURNS = 16
# Waits after a dropped connection: doubling from the first, up to the second.
RETRY_S = (2.0, 120.0)
# Before a request whose connection never opened is tried once more.
RECONNECT_S = 1.0
# A person reads a message before starting to answer it.
READ_S = (0.8, 2.0)
# A typing sign fades after about five seconds on the platforms that have one.
TYPING_REFRESH_S = 4.0
# The longest the sign stays up while the agent has not answered.
TYPING_WAIT_MAX_S = 60.0
# The longest one typing call may take, and how long a platform that slow
# with the sign is left without one.
TYPING_CALL_MAX_S = 2.0
TYPING_OFF_S = 30.0
# An outbox delivery: the most its pauses add up to, and the longest it waits
# behind replies to the same chat. The agent's outbox gives up on a connector
# whose next pull is 90 s late (outbox.LIVENESS_S), and one pull can carry
# ten, so a run of deliveries stops pausing and queuing after this long.
OUTBOX_PACE_MAX_S = 6.0
OUTBOX_QUEUE_MAX_S = 5.0
OUTBOX_RUN_MAX_S = 45.0
# Failing this long without a session: the page says the platform cannot be reached.
UNREACHABLE_S = 120.0
# The longest a stop, or a restart for an added or removed platform, waits for replies under way.
FINISH_S = 30.0
# The same refusal this many times in a row: the page names it.
DENIED_AFTER = 3
# Status details of a platform that keeps failing but is still retried.
UNREACHABLE, ACCESS_DENIED = "unreachable", "access_denied"
# The bot may not send something in one of its chats, while the platform stays connected.
PERMISSION_MISSING = "permission_missing"
# A chat not written to again since: the bot may be out of it by now.
BARRED_S = 86_400
_DENIED = re.compile(r": (401|403)( |$)")

# Typing time the first item of a reply already spent waiting for the agent.
_spent: contextvars.ContextVar[float] = contextvars.ContextVar("personagent_direct_spent", default=0.0)
# What is left of the pauses a send may take; None for no limit.
_budget: contextvars.ContextVar[Optional[float]] = contextvars.ContextVar("personagent_direct_budget", default=None)

OnEvent = Callable[[dict, Any], Awaitable[None]]


class Refused(Exception):
    """The platform turned the credentials down; retrying will not help.
    The message is a short code for the page, never a credential."""


class Unsupported(Exception):
    """The platform cannot send unprompted to this conversation."""


class Denied(ConnectionError):
    """The platform turned a request down (HTTP 401/403 or its own permission
    error) in a way that may pass; the message is a short code, never a credential."""


class Paused(ConnectionError):
    """The platform asked for a pause before the next attempt; the message
    is a short code the page explains."""


class Client(httpx.AsyncClient):
    """Tries a request once more when its connection never opened: nothing
    can have arrived, so nothing is sent twice."""

    async def send(self, request: httpx.Request, **kwargs) -> httpx.Response:
        try:
            return await super().send(request, **kwargs)
        except httpx.ConnectError:
            await asyncio.sleep(RECONNECT_S)
            return await super().send(request, **kwargs)


def trouble(exc: BaseException | None) -> str:
    """The named cause of a failed attempt, or "" for an ordinary network failure."""
    if isinstance(exc, Denied):
        return str(exc) or ACCESS_DENIED
    if isinstance(exc, ConnectionError) and _DENIED.search(str(exc)):
        return ACCESS_DENIED
    return ""


def send_failed(platform: str, item: dict, exc: BaseException, sent: int, *, final: bool = False) -> bool:
    """Log one reply item that did not go out, never its content; True when
    the items after it are still worth sending. `final`: the platform said
    the chat takes no more, which a refusal of the credentials says too."""
    # A 401/403 answer for this chat holds for the next item too, except that
    # words may go where pictures may not.
    pictures_only = item.get("type") == "image" and str(exc) == PERMISSION_MISSING
    if final or isinstance(exc, (Refused, Paused)) or trouble(exc) and not pictures_only:
        logger.warning("%s: sending stopped after %d item(s) (%s)", platform, sent, exc)
        return False
    what = "a picture" if item.get("type") == "image" else "a message"
    logger.warning("%s: %s was not sent (%s); sending the rest", platform, what, type(exc).__name__)
    return True


def sdk():
    """The connector-protocol client bundled with the AstrBot plugin, which
    is the one copy every install carries."""
    from ..setup_wizard import PLUGIN_NAME

    source = homes.resource("integrations", "astrbot", PLUGIN_NAME, "personagent_connector.py")
    spec = importlib.util.spec_from_file_location("_personagent_connector_sdk", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- storage

def credentials_path(home: Path) -> Path:
    return home / "platforms" / "direct.json"


def status_path(home: Path) -> Path:
    return home / "runtime" / "desktop" / "direct-status.json"


# In the file at `stop_path`: nothing starts again after this, so nothing new is answered.
FOR_GOOD = "for good"


def stop_path(home: Path) -> Path:
    """Asks the running process to finish its replies and end."""
    return home / "runtime" / "desktop" / "direct-stop"


def _read(path: Path) -> dict:
    try:
        return json.loads(past_others(path.read_bytes))
    except FileNotFoundError:
        return {}


def _write_private(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    os.chmod(path, 0o600)


def load_credentials(home: Path) -> dict[str, dict]:
    """kind -> the values saved for it."""
    return _read(credentials_path(home))


def save_credentials(home: Path, kind: str, values: dict) -> None:
    stored = load_credentials(home)
    stored[kind] = dict(values)
    _write_private(credentials_path(home), stored)


def remove_credentials(home: Path, kind: str) -> None:
    stored = load_credentials(home)
    if stored.pop(kind, None) is not None:
        _write_private(credentials_path(home), stored)


def read_status(home: Path) -> dict[str, dict]:
    return _read(status_path(home))


class Status:
    """kind -> {"state": connecting|connected|retrying|refused|error, "detail":
    code, "since": unix seconds}, rewritten on every change for the page to
    poll. "retrying": still retried, with a named cause (UNREACHABLE, ...).
    `about`: the name and link of the bot's own account and, in "where", the
    names of the chats the detail is about, as far as known."""

    def __init__(self, home: Path):
        self.path = status_path(home)
        self.states: dict[str, dict] = {}

    def set(self, kind: str, state: str, detail: str = "", **about: str) -> None:
        current = self.states.get(kind, {})
        if (current.get("state"), current.get("detail"), current.get("where", "")) == (
                state, detail, about.get("where", "")):
            return
        self.states[kind] = {"state": state, "detail": detail, "since": int(time.time()), **about}
        _write_private(self.path, self.states)


# ---------------------------------------------------------------- text

def split_text(text: str, limit: int) -> list[str]:
    """Pieces of at most `limit` characters, cut at a line break or a space
    when one is near the end, so a long reply stays readable."""
    text = text.strip()
    pieces = []
    while len(text) > limit:
        cut = max(text.rfind("\n", 0, limit), text.rfind(" ", 0, limit))
        if cut < limit // 2:
            cut = limit
        pieces.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    if text:
        pieces.append(text)
    return pieces


def raw_id(prefixed: Any, platform: str) -> str:
    """A reply's `mention_user_id` is prefixed with the platform; the
    platform wants the bare id."""
    value = str(prefixed or "")
    prefix = platform + ":"
    return value[len(prefix):] if value.startswith(prefix) else ""


# ---------------------------------------------------------------- platform

class Platform:
    """One live connection. Subclasses fill in the platform side."""

    kind = ""                       # the event's `platform`, and the catalog id
    capabilities = ("outbox", "quote_text")
    # Whether the platform can still refuse once a session opens, after `check` passed.
    refuses_in_session = False
    # Whether a reply goes out over the connection that receives.
    sends_in_session = False
    # The messages a platform hands over beside its receiving, which a picture would hold up.
    _handing: Any = ()
    # How many parts of `run` are taking in what has arrived, and what to do once none is.
    _reading = 0
    _once_read: Optional[Callable[[], Any]] = None

    def __init__(self, values: dict):
        self.values = values
        self.bot_id = ""
        # Where a person writes to the bot, learned by `check`.
        self.account, self.link = "", ""
        # (chat, kind of item) -> when a missing permission last stopped it there.
        self._barred: dict[tuple[str, str], float] = {}
        # chat -> its name, from the messages of it.
        self.places: dict[str, str] = {}

    def dropped(self, cause: BaseException | None = None) -> None:
        """Called when the connection is lost and being retried, with what
        failed; the bridge replaces it to show the platform as connecting again."""

    def notice(self, code: str, where: str = "") -> None:
        """Something the owner should know while the platform stays connected
        (a code the page explains, and the names of the chats it is about);
        the bridge replaces it."""

    def permission(self, chat: Any, item: dict, *, missing: bool) -> None:
        """Whether the bot may send `item` in `chat`: the owner reads of a
        missing permission until every such chat takes the item again, or was
        not tried for a day."""
        if not missing and not self._barred:
            return
        key, now = (str(chat), str(item.get("type"))), time.monotonic()
        self._barred = {k: at for k, at in self._barred.items() if k != key and now - at < BARRED_S}
        if missing:
            self._barred[key] = now
        names = dict.fromkeys(self.places.get(chat, "") for chat, _ in self._barred)
        self.notice(PERMISSION_MISSING if self._barred else "", ", ".join(filter(None, names)))

    async def check(self) -> str:
        """Prove the credentials work and learn the bot's own id; raises
        Refused when the platform turns them down."""
        raise NotImplementedError

    def keep(self) -> dict:
        """The values to store once `check` has passed."""
        return dict(self.values)

    async def run(self, on_event: OnEvent, connected: Callable[[], None]) -> None:
        """Receive until cancelled, calling `connected` once the platform
        accepted the session and `on_event(event, target)` per message.
        Reconnects on its own; raises Refused if the platform locks it out."""
        raise NotImplementedError

    @contextlib.contextmanager
    def reading(self):
        """Held by `run` from taking messages in until they are handed over and
        its place is saved. A stop in between would lose them, or have them
        handed over and answered again at the next start."""
        self._reading += 1
        try:
            yield
        finally:
            self._reading -= 1
            if not self._reading and self._once_read is not None:
                then, self._once_read = self._once_read, None
                then()

    def when_read(self, then: Callable[[], Any]) -> None:
        """Call `then` at once, or as soon as what is being taken in is handed over."""
        if self._reading:
            self._once_read = then
        else:
            then()

    @property
    def taking_in(self) -> bool:
        """Whether a message has arrived that `on_event` has not been given yet."""
        return bool(self._reading or self._handing)

    async def send(self, target: Any, items: list) -> int:
        """Send reply items in order to `target`; returns how many went out."""
        raise NotImplementedError

    def target(self, delivery: dict) -> Any:
        """Where an outbox delivery goes, from its reply_handle; raises
        Unsupported when it cannot be reached unprompted."""
        raise NotImplementedError

    def place(self, target: Any) -> str:
        """The chat `target` is in: replies to one chat go out one after another."""
        return str(target)

    def topic(self, event: dict, target: Any) -> Any:
        """Where in its chat an answer to `event` appears."""
        return event.get("reply_handle")

    async def typing(self, target: Any) -> None:
        """Show that a reply is being written, where the platform has such a
        sign. The sign fades by itself."""

    async def typing_done(self, target: Any) -> None:
        """Take the sign down when no reply follows, on a platform whose sign
        lasts longer than a few seconds."""

    async def pace(self, target: Any, item: dict) -> None:
        """Awaited by `send` before each item goes out; the bridge replaces it."""

    async def digest(self, reading: Awaitable[Any]) -> Any:
        """What `reading` one message gives; None, with a line in the log, when
        it fails. A message read again after every restart must not stop the rest."""
        try:
            return await reading
        except Refused:
            raise
        except Exception as exc:
            logger.warning("%s: a message could not be read and was skipped (%s)", self.kind, type(exc).__name__)
            return None

    async def close(self) -> None:
        pass


async def backoff_sleep(attempt: int) -> None:
    first, last = RETRY_S
    # Capped so a long outage cannot overflow the float.
    await asyncio.sleep(min(first * (2 ** min(attempt, 16)), last))


def typing_delay(text: str) -> float:
    """Seconds a person takes to type `text`: 6-8 characters a second and a
    short pause, at most 7. The pace transport.py keeps on QQ."""
    return min(len(text) / random.uniform(6.0, 8.0) + random.uniform(0.4, 1.2), 7.0)


def item_delay(item: dict) -> float:
    """How long a reply item takes to write; 0 for one no platform sends."""
    if item.get("type") == "text" and str(item.get("text") or "").strip():
        return typing_delay(str(item["text"]).strip())
    if item.get("type") == "image" and item.get("b64"):
        return random.uniform(0.6, 1.4)
    return 0.0


class Bridge:
    """Carries one platform's messages to the agent and the replies back.

    Replies go out the way a person sends them: one message at a time, each
    after the time it takes to type, with the platform's typing sign up
    meanwhile."""

    #: Off in tests that are not about the pace.
    paced = True

    def __init__(self, platform: Platform, agent: Any, status: Status,
                 admits: Optional[Callable[[dict], bool]] = None):
        self.platform = platform
        self.agent = agent
        self.status = status
        # Whether the settings let the character answer an addressed group message.
        self.admits = admits
        self._clock = time.monotonic
        self._down_since: Optional[float] = None
        self._denied = 0
        self._turns = asyncio.Semaphore(MAX_CONCURRENT_TURNS)
        self._tasks: set[asyncio.Task] = set()
        # No message is taken any more; the replies under way still go out.
        self._last_orders = asyncio.Event()
        # Chat -> the topic a call in it waits for an answer in, and when that is over.
        self._calls: dict[str, tuple[Any, asyncio.Event]] = {}
        self._sleep = asyncio.sleep
        self._sign_off_until = 0.0
        self._outbox_until = 0.0
        # One lock per chat, kept only while a reply to it is going out, and
        # how many replies hold or wait for it.
        self._order: weakref.WeakValueDictionary[str, asyncio.Lock] = weakref.WeakValueDictionary()
        self._queued: dict[str, int] = {}
        if self.paced:
            platform.pace = self._pace

    @property
    def busy(self) -> bool:
        """Whether a message is being read or waits for its answer, or something is going out."""
        return bool(self._tasks or self._queued or self.platform.taking_in)

    def take_no_more(self) -> None:
        """Leave what arrives from now on to the platform, which hands over at
        the next start what it keeps."""
        self._last_orders.set()

    async def on_event(self, event: dict, target: Any) -> None:
        if not event.get("sender_id") or event.get("sender_id") == self.platform.bot_id:
            return
        if self._last_orders.is_set() and self.platform.sends_in_session:
            return      # still receiving, only to keep the connection the replies need
        event = {"kind": "event", "platform": self.platform.kind, "bot_id": self.platform.bot_id,
                 "capabilities": list(self.platform.capabilities), "prefiltered": True, **event}
        if event.get("conversation_name"):
            self.platform.places[str(target)] = event["conversation_name"]
        task = asyncio.create_task(self._turn(event, target))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _turn(self, event: dict, target: Any) -> None:
        started = time.monotonic()
        waiting: Optional[asyncio.Task] = None
        async with self._topic(event, target), self._turns:
            # Only a message that is sure to be answered puts the sign up while it is written.
            if self.paced and self.answer_expected(event):
                waiting = asyncio.create_task(self._typing_while_waiting(target))
            answer: dict = {}
            try:
                answer = await self.agent.send_event(event)
            except Exception as exc:
                logger.warning("%s: the agent did not take a message: %s",
                               self.platform.kind, type(exc).__name__)
            finally:
                if waiting is not None:
                    waiting.cancel()
        items = answer.get("replies") or []
        if not items:
            if waiting is not None:
                await self._typing_done(target)
            return
        # Outside the turn limit: typing pauses must not hold up other chats.
        try:
            sent = await self._send(target, items, spent=time.monotonic() - started)
        except Exception as exc:
            logger.warning("%s: a reply was not sent: %s", self.platform.kind, type(exc).__name__)
            return
        if sent < len(items):
            logger.warning("%s: %d of %d reply items were not sent", self.platform.kind,
                           len(items) - sent, len(items))

    @contextlib.asynccontextmanager
    async def _topic(self, event: dict, target: Any):
        """The agent folds a message into the turn of the chat's next one and
        answers there, so while a call in one topic waits for its answer, what
        is said in the chat's other topics waits too."""
        chat = str(event.get("conversation_id") or event.get("sender_id"))
        topic = self.platform.topic(event, target)
        while (call := self._calls.get(chat)) and call[0] != topic:
            await call[1].wait()
        call = (topic, asyncio.Event())
        if self.answer_expected(event):
            self._calls[chat] = call
        try:
            yield
        finally:
            if self._calls.get(chat) is call:
                del self._calls[chat]
            call[1].set()

    def answer_expected(self, event: dict) -> bool:
        """A one-to-one message is answered; in a group, only one addressed to
        the character in a group the settings let it answer."""
        if event.get("conversation_type") == "dm":
            return True
        if not event.get("addressed"):
            return False
        try:
            return self.admits is None or bool(self.admits(event))
        except Exception:
            return False

    async def _typing_done(self, target: Any) -> None:
        call = asyncio.ensure_future(self.platform.typing_done(target))
        done, _ = await asyncio.wait({call}, timeout=TYPING_CALL_MAX_S)
        if not done:
            call.cancel()
            call.add_done_callback(lambda done: done.cancelled() or done.exception())
        elif not call.cancelled() and call.exception() is not None:
            logger.debug("%s: the typing sign stayed up: %s", self.platform.kind,
                         type(call.exception()).__name__)

    async def deliver(self, delivery: dict) -> tuple[str, int]:
        try:
            target = self.platform.target(delivery)
        except Unsupported:
            return "unsupported", 0
        items = delivery.get("items") or []
        # The agent counts a connector as gone when its next pull is late, so a
        # run of deliveries neither pauses long nor queues long behind replies.
        now = time.monotonic()
        if now >= self._outbox_until:
            self._outbox_until = now + OUTBOX_RUN_MAX_S
        left = self._outbox_until - now
        sent = await self._send(target, items, budget=min(OUTBOX_PACE_MAX_S, left),
                                queue_s=min(OUTBOX_QUEUE_MAX_S, left))
        return ("sent" if sent == len(items) else "partial" if sent else "failed"), sent

    async def _send(self, target: Any, items: list, *, spent: float = 0.0,
                    budget: Optional[float] = None, queue_s: Optional[float] = None) -> int:
        """Send `items` to one chat in order. `spent`: typing time the first
        item has had already. `budget`: the most the pauses may add up to.
        `queue_s`: the longest to wait behind other replies to the same chat;
        after that the items go out beside them."""
        if not self.paced:
            return await self.platform.send(target, items)
        key = self.platform.place(target)
        if queue_s is not None:
            deadline = time.monotonic() + queue_s
            while self._queued.get(key) and time.monotonic() < deadline:
                await asyncio.sleep(0.2)
            if self._queued.get(key):
                return await self._send_now(target, items, spent, budget)
        lock = self._order.get(key)
        if lock is None:
            lock = self._order[key] = asyncio.Lock()
        # Counted before the wait, so "nobody is queued" means the lock is free to take.
        self._queued[key] = self._queued.get(key, 0) + 1
        try:
            async with lock:
                return await self._send_now(target, items, spent, budget)
        finally:
            if self._queued[key] > 1:
                self._queued[key] -= 1
            else:
                del self._queued[key]

    async def _send_now(self, target: Any, items: list, spent: float, budget: Optional[float]) -> int:
        _spent.set(max(0.0, spent))
        _budget.set(budget)
        return await self.platform.send(target, items)

    async def _pace(self, target: Any, item: dict) -> None:
        """The time a person takes to type `item`, with the typing sign up;
        the first item of a reply has spent part of it waiting for the agent."""
        delay = item_delay(item) - _spent.get()
        _spent.set(0.0)
        budget = _budget.get()
        if budget is not None:
            delay = min(delay, budget)
            _budget.set(budget - max(delay, 0.0))
        await self._typing_for(target, delay)

    async def _typing_while_waiting(self, target: Any) -> None:
        await self._sleep(random.uniform(*READ_S))
        await self._typing_for(target, TYPING_WAIT_MAX_S)

    async def _typing_for(self, target: Any, seconds: float) -> None:
        left = seconds
        while left > 0:
            took = await self._sign(target)
            step = min(left, TYPING_REFRESH_S)
            # A slow sign has used part of the pause; a quick one is not counted.
            took = took if took >= 0.05 else 0.0
            if step > took:
                await self._sleep(step - took)
            left -= max(step, took)

    async def _sign(self, target: Any) -> float:
        """Put the typing sign up, and how long that took. A sign must never
        cost a reply: it gets two seconds, and a platform that is that slow
        with it (one limiting the calls) is left alone for a while."""
        started = time.monotonic()
        if started < self._sign_off_until:
            return 0.0
        call = asyncio.ensure_future(self.platform.typing(target))
        try:
            # Not wait_for: before Python 3.12 it can swallow the cancel that ends the sign.
            done, _ = await asyncio.wait({call}, timeout=TYPING_CALL_MAX_S)
            if not done:
                self._sign_off_until = time.monotonic() + TYPING_OFF_S
                logger.debug("%s: the typing sign took too long", self.platform.kind)
            elif not call.cancelled() and call.exception() is not None:
                logger.debug("%s: the typing sign failed: %s", self.platform.kind,
                             type(call.exception()).__name__)
        finally:
            if not call.done():
                call.cancel()
                # Whatever the cancelled call ends with has been dealt with here.
                call.add_done_callback(lambda done: done.cancelled() or done.exception())
        return time.monotonic() - started

    async def _receive(self, stop: asyncio.Event) -> None:
        """Run the platform until stopped, starting it again after anything
        but a refusal: a network blip at startup must not end it for good."""
        kind = self.platform.kind
        failures = 0

        def connected() -> None:
            nonlocal failures
            failures = 0
            self._down_since, self._denied = None, 0
            self.status.set(kind, "connected", name=self.platform.account, link=self.platform.link)
        self.platform.dropped = lambda cause=None: self.failed(cause)
        self.platform.notice = lambda code, where="": self.status.set(
            kind, self.status.states.get(kind, {}).get("state") or "connected", code,
            name=self.platform.account, link=self.platform.link, **({"where": where} if where else {}))
        while not stop.is_set():
            try:
                await self.platform.run(self.on_event, connected)
                return
            except Refused:
                raise
            except Exception as exc:
                logger.warning("%s: connection failed (%s); retrying", kind, type(exc).__name__)
                self.failed(exc, type(exc).__name__)
                await backoff_sleep(failures)
                failures += 1

    def failed(self, cause: BaseException | None, detail: str = "") -> None:
        """One failed attempt: "connecting" at first, then the named cause
        once it has repeated or the platform has been out of reach too long.
        The platform's next accepted session sets it back to connected."""
        kind = self.platform.kind
        now = self._clock()
        if self._down_since is None:
            self._down_since = now
        code = trouble(cause)
        self._denied = self._denied + 1 if code else 0
        current = self.status.states.get(kind, {})
        if isinstance(cause, Paused):
            self.status.set(kind, "retrying", str(cause))
        elif code and self._denied >= DENIED_AFTER:
            if current.get("detail") != code:
                logger.warning("%s: the platform keeps refusing the requests (%s)", kind, code)
            self.status.set(kind, "retrying", code)
        elif now - self._down_since >= UNREACHABLE_S:
            if current.get("state") != "retrying":
                logger.warning("%s: the platform cannot be reached; still retrying", kind)
                self.status.set(kind, "retrying", UNREACHABLE)
        elif current.get("state") != "retrying":
            self.status.set(kind, "connecting", detail)

    async def run(self, stop: asyncio.Event) -> None:
        kind = self.platform.kind
        self.status.set(kind, "connecting")
        receiving = asyncio.create_task(self._receive(stop))
        outbox = asyncio.create_task(self.agent.run_outbox(self.deliver, stop=stop))
        stopping = asyncio.create_task(stop.wait())
        last_orders = asyncio.create_task(self._last_orders.wait())
        try:
            done, _ = await asyncio.wait({receiving, stopping, last_orders},
                                         return_when=asyncio.FIRST_COMPLETED)
            if receiving not in done and last_orders in done:
                if not self.platform.sends_in_session:
                    self.platform.when_read(receiving.cancel)
                await stopping
            elif receiving in done:
                receiving.result()      # raises what ended it
        except Refused as exc:
            logger.error("%s: the platform refused the connection (%s)", kind, exc)
            self.status.set(kind, "refused", str(exc))
        except Exception as exc:
            logger.exception("%s stopped", kind)
            self.status.set(kind, "error", type(exc).__name__)
        finally:
            for task in (receiving, outbox, stopping, last_orders, *self._tasks):
                if not task.done():
                    task.cancel()
            await self.platform.close()


def plain_name(*parts: Optional[str]) -> str:
    return next((str(p).strip() for p in parts if p and str(p).strip()), "")


def media(kind: str, **fields: Any) -> dict:
    """A connector `media` segment: something sent that the agent cannot see."""
    return {"type": "media", "kind": kind, **{k: str(v) for k, v in fields.items() if v}}


def poll_note(question: Any, options: list) -> dict:
    """A poll in words, the way VK's attachments are noted."""
    choices = " / ".join(str(option) for option in options if option)
    return {"type": "text", "text": f"(started a poll: {question or ''}{f' [{choices}]' if choices else ''})"}


def has_content(segments: list, bot_id: str) -> bool:
    """Whether a message holds more than a quote and the bot's own mention."""
    return any(s["type"] != "reply" and not (s["type"] == "mention" and s.get("user_id") == bot_id)
               for s in segments)


# <@id> and <@!id> are people, <@&id> and <%id> roles, <#id> channels,
# <:name:id> and <a:name:id> custom emoji, <t:seconds:style> a time.
_TAG = re.compile(r"<(@[!&]?|%|#)([0-9A-Za-z]+)>|<a?:([^:<>]*):([0-9]+)>|<t:([0-9]{1,10})(?::[A-Za-z])?>")


def tagged_segments(text: str, names: dict[str, str]) -> list[dict]:
    """Text whose inline tags become mention and emoji segments, people named
    from `names`, and readable words, so the model never reads a raw id."""
    segments: list[dict] = []
    words = ""
    at = 0
    for match in _TAG.finditer(text):
        words += text[at:match.start()]
        at = match.end()
        sigil, ident, emoji, emoji_id, seconds = match.groups()
        if seconds:
            words += (datetime.fromtimestamp(int(seconds), timezone.utc).astimezone()
                      .strftime("%Y-%m-%d %H:%M (UTC%z)"))
        elif sigil in ("@", "@!") or emoji_id:
            if words:
                segments.append({"type": "text", "text": words})
                words = ""
            segments.append({"type": "emoji", "name": emoji, "id": emoji_id} if emoji_id else
                            {"type": "mention", "user_id": ident, "name": names.get(ident, "")})
        else:
            words += "#channel" if sigil == "#" else "@role"
    words += text[at:]
    if words.strip():
        segments.append({"type": "text", "text": words})
    return segments
