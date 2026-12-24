"""This page's own one-to-one chat with the character: what was said in it,
kept with the home (runtime/desktop/browser-chat.json), the pictures the
character sent, and the way to the character and back."""
from __future__ import annotations

import asyncio
import base64
import binascii
import functools
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import time
from typing import Iterable, Iterator

import httpx

from . import access, channels, charcard, chatlog, langs
from . import setup_wizard as sw
from .config_env import env_bool, env_int
from .direct import base as direct_base
from .recent import DM_KEPT
from .settings import AgentSettings
from .storage import atomic_write_text, file_stamp, remove
from .textproc import _clean_prompt_source

# The page's own connector: the outbox hands it only what is for this page's chat.
PAGE_CONNECTOR = "local-welcome"
# Messages of the present chat that are kept when no log is.
CHAT_KEPT = 50
CHAT_MAX = 1000
DAY_S = 86400.0
# How far apart a message's time here and in the character's record may be: a slow reply.
RECORD_LAG_S = 600.0
# Seconds between a silence in the record and its place on the page.
SILENCE_LAG_S = 5.0
# A picture the character sent, stored by its content hash; nothing else is served.
PICTURE_NAME = re.compile(r"[0-9a-f]{40}\.(png|jpg|gif|webp)")
PICTURE_TYPES = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif", "webp": "image/webp"}
MAX_PICTURE = 8 * 1024 * 1024
# Pictures in one message; and those chosen for one that are kept until it is sent, for so long.
SENT_PICTURES = 4
CHOSEN_PICTURES = 20
CHOSEN_S = 3600.0
# The character is given a larger picture as a JPEG of at most so many pixels a side.
PICTURE_AS_IT_IS = 1_000_000
PICTURE_SIDE = 1600
# Seconds between outbox pulls while the character service is not running.
OUTBOX_IDLE_S = 3.0
# Seconds between the looks at whether the character that is to answer is still there.
ASK_LOOK_S = 0.5
# The name the page's chat sends; the page shows the admin's name or its own word instead.
PAGE_SENDER = "you"


def _connector_type():
    return direct_base.sdk().Connector


async def send_chat_items(url: str, token: str, conversation: str, text: str, pictures: Iterable[str] = ()) -> dict:
    """One message in the owner's one-to-one chat, its pictures in base64; the character's whole answer."""
    # The words stand below the pictures, in the record as on the page.
    segments = [{"type": "image", "b64": picture} for picture in pictures]
    segments += [{"type": "text", "text": "\n" * bool(segments) + text}] if text else []
    async with httpx.AsyncClient(trust_env=False) as client:
        connector = _connector_type()(url, token, connector_id=PAGE_CONNECTOR, timeout_s=420, client=client)
        return await connector.send_event({
            "kind": "event", "platform": "browser", "conversation_type": "dm",
            "conversation_id": conversation, "sender_id": conversation,
            "sender_name": PAGE_SENDER, "message_id": secrets.token_hex(12),
            "sent_at": int(time.time()),
            "text": text, "segments": segments, "prefiltered": True,
            # The outbox reaches only a conversation with a handle.
            "capabilities": ["outbox"], "reply_handle": conversation,
        })


def log_days(env: dict) -> int:
    """How many days what is said is kept; 0 when no log is kept."""
    on = env_bool("MEMORY_KEEP_RECENT", AgentSettings.memory_keep_recent, env=env)
    return env_int("MEMORY_LOG_DAYS", AgentSettings.memory_log_days, minimum=0, env=env) if on else 0


def _thread_from(rows: list[dict]) -> int:
    """Where the present chat begins: after the last time New chat was pressed."""
    return next((i + 1 for i in reversed(range(len(rows))) if rows[i].get("role") == "break"), 0)


def _kept_from(rows: list[dict], days: int) -> int:
    """The first message that is kept: `days` days of all chats, or of the
    present one its last CHAT_KEPT when no log is. No reply is cut in half."""
    if days:
        since = time.time() - days * DAY_S
        # One without a time is from before messages had one: New chat takes it.
        aged = next((i for i, m in enumerate(rows) if (m.get("at") or since) >= since), len(rows))
        start = max(aged, len(rows) - CHAT_MAX)
    else:
        start = max(_thread_from(rows), len(rows) - CHAT_KEPT)
    if 0 < start < len(rows) and rows[start - 1].get("role") != "break":
        start = next((i for i in range(start, len(rows)) if rows[i].get("role") in ("user", "break")), start)
    return start + 1 if start < len(rows) and rows[start].get("role") == "break" else start


class _CommandReader:
    """The character's own reading of a memory command, without the character:
    its name, the nicknames on its card and the language it speaks."""

    def __init__(self) -> None:
        from .memory import Memory
        self._parse = functools.partial(Memory._parse_memory_command, self)
        self._memory_cmd_patterns = functools.partial(Memory._memory_cmd_patterns, self)
        self.persona_name, self.persona_aliases, self.chat_lang = "", (), "en"

    def read(self, text: str, name: str, aliases: tuple, lang: str):
        self.persona_name, self.persona_aliases, self.chat_lang = name, aliases, lang
        return self._parse(text)


def _card_aliases(home: Path, values: dict) -> tuple:
    try:
        card = json.loads((home / (values.get("PERSONA_CARD_FILE") or "persona.card.json")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    raw = card.get("aliases") if isinstance(card, dict) else None
    names = (" ".join(a.split()) for a in raw if isinstance(a, str)) if isinstance(raw, list) else ()
    return tuple(dict.fromkeys(n for n in names if n))


# The page's sentence for what a failed model call named as its cause (dm._failure_cause).
REPLY_FAILURES = {"limited": "model_limited", "key": "key_rejected"}


class ReplyFailed(RuntimeError):
    """The model did not answer; `code` is the page's sentence for why."""

    def __init__(self, code: str) -> None:
        super().__init__("the model did not answer")
        self.code = code


def chat_failure(error: BaseException) -> str:
    if isinstance(error, ReplyFailed):
        return error.code
    # The character itself did not start: a different thing to fix than a reply that failed.
    return "agent_failed" if str(error).startswith("agent ") else "chat_failed"


def _picture_kind(data: bytes) -> str:
    """The file extension of an image the page can show, or ""."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return ""


def _opened(data: bytes):
    """A picture somebody chose, read whole, a large JPEG smaller; ValueError otherwise."""
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(data))
        if image.width * image.height <= charcard.MAX_PIXELS and max(image.size) <= charcard.MAX_SIDE:
            image.draft("RGB", (PICTURE_SIDE, PICTURE_SIDE))
            image.load()
            return image
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ValueError("avatar_type") from None
    raise ValueError("avatar_too_large")


def _for_the_character(path: Path) -> str:
    """A picture of the chat in base64, a large one made smaller first."""
    from PIL import ImageOps

    data = path.read_bytes()
    if len(data) > PICTURE_AS_IT_IS:
        with _opened(data) as image:
            image.thumbnail((PICTURE_SIDE, PICTURE_SIDE))
            out = io.BytesIO()
            ImageOps.exif_transpose(image).convert("RGB").save(out, format="JPEG", quality=85)
            data = out.getvalue()
    return base64.b64encode(data).decode()


def _record(path: Path) -> dict[int, dict]:
    """A chat's lines by number, a cut one with the time until which its messages came."""
    rows = [row for row in chatlog.read_rows(path) if not row.get("gone")]
    for row, after in zip(rows, [*rows[1:], {}]):
        if len(row["text"]) >= chatlog.TEXT_MAX:
            answered = after.get("self") and not row.get("self")
            row["until"] = after["t"] if answered else (row.get("t1") or row["t"]) + SILENCE_LAG_S
    return {row["seq"]: row for row in rows}


def _stands_in(message: dict, row: dict) -> bool:
    """Whether a line of the record holds this message's words, which it may
    share with others. The log cuts a long line: then the time tells."""
    if message.get("picture") and message.get("role") == "user":
        return "[image" in row["text"]
    text = str(message.get("text") or "")
    if "until" in row:
        text = text[:chatlog.TEXT_MAX]
        if text and row["t"] - SILENCE_LAG_S <= (message.get("at") or 0.0) <= row["until"]:
            return True
    held = row["text"].splitlines()
    # What was read behind a link stands in the record after the words.
    return bool(text) and all(line in held or "://" in line and any(one.startswith(line + " ") for one in held)
                              for line in text.splitlines())


def _line_of(message: dict, rows: Iterable[dict], before: int = 0) -> int:
    """The number of the line of the record a message stands in, 0 for none.
    Where either has no time it is looked for from the line of the message `before` it."""
    at, own = message.get("at") or 0.0, message.get("role") == "assistant"
    near = [(abs(row["t"] - at), row["seq"]) for row in rows
            if (row["t"] - RECORD_LAG_S <= at <= (row.get("t1") or row["t"]) + RECORD_LAG_S if at and row["t"]
                else row["seq"] >= before)
            and bool(row.get("self")) == own and _stands_in(message, row)]
    return min(near)[1] if near else 0


def _held(path: Path, conv: str) -> tuple[dict[int, dict], range]:
    """The lines of a private chat in recent.json, as its log would have them,
    and the numbers of which only a forgotten one is missing there."""
    chat = json.loads(path.read_text(encoding="utf-8"))["convs"][conv]
    rows = {row["seq"]: {"seq": row["seq"], "t": row["t"], "self": row["role"] == "assistant", "text": row["content"]}
            for row in [*chat["dm_spill"], *chat["dm"]] if row.get("seq")}
    return rows, range(max(1, min([chat["seq"] - DM_KEPT + 1, *rows])), chat["seq"] + 1)


def _why_of(message: dict, moments: Iterable[dict]) -> str:
    """The model's own words on this silence, or on writing this unasked."""
    at, line = message.get("at") or 0.0, message.get("line")
    if message.get("role") == "quiet":
        near = [(abs(m["t1"] - at), m.get("why", "")) for m in moments
                if not m["spoke"] and m["t"] - SILENCE_LAG_S <= at <= m["t1"] + SILENCE_LAG_S]
        return min(near)[1] if near else ""
    return next((m.get("why", "") for m in moments if m["spoke"] and m["seq"] == line), "") if message.get("mode") else ""


class PageChat:
    """What a Workspace knows of the page's chat. A message is {"role": "user" |
    "assistant", "seq", "at", "text" | "picture"}, with "open" (not answered yet), "failed" (why it went
    unanswered), "command" (the answer to a memory command), "mode" (said
    unasked), "of" (the last one of the messages it was sent with) or "line" (where it stands in the character's record); {"role": "quiet", "reason"} is a turn it said nothing in, and
    {"role": "break"} stands where New chat was pressed. "why" says only that the record holds a reason in the model's own words."""

    def _open_chat(self) -> None:
        self._chat_lock = asyncio.Lock()
        self._forgetting = self._pulling = self._unsaved = False
        self._commands = None
        self._history_path = self.home / "runtime" / "desktop" / "browser-chat.json"
        self._pictures = self._history_path.with_name("chat-pictures")
        # Pictures chosen for a message that is not sent yet: {name: when}.
        self._chosen: dict[str, float] = {}
        saved = sw._read_json(self._history_path)
        self._conversation = str(saved.get("conversation") or secrets.token_hex(12))[:64]
        self._history = [m for m in saved.get("messages", []) if isinstance(m, dict)]
        # New whenever messages went, so that a page which holds them starts over.
        self._cut = str(saved.get("cut") or secrets.token_hex(4))
        self._seq = int(saved.get("seq") or 0) if str(saved.get("seq") or 0).isdigit() else 0
        for message in self._history:
            # An earlier release kept no numbers; each message needs one to be fetched after.
            if not isinstance(message.get("seq"), int):
                self._seq += 1
                message["seq"] = self._seq
            self._seq = max(self._seq, message["seq"])
            if message.pop("open", False):
                # Its answer was under way when this page ended.
                message["failed"] = "chat_failed"
        # What _follow_log last saw: {thread: (the stamps of its record and the newest message then, {seq: why})}.
        self._followed: dict[str, tuple[tuple, dict[int, str]]] = {}

    def _log_days(self) -> int:
        return log_days({**os.environ, **self.config()})

    def thread(self) -> list[dict]:
        """The messages of the present chat."""
        return [m for m in self._history[_thread_from(self._history):] if m.get("role") in ("user", "assistant")]

    def _page_key(self) -> str:
        return f"private:{access.PAGE_PLATFORM}:{self._conversation}"

    def reset_chat(self) -> None:
        """New chat: what was said before stays, above a break, where a log is kept."""
        kept = [m for m in self._history if m.get("at")] if self._log_days() else []
        self._keep(kept)
        if kept and kept[-1]["role"] != "break":
            self._append([{"role": "break", "thread": self._conversation}])
        self._conversation = secrets.token_hex(12)
        self._save_chat()

    def clear_chat(self) -> None:
        """Everything said here goes, whatever New chat left behind too; a new chat begins."""
        remove(self._history_path)  # also where a full disk takes no new one
        self._chosen = {}
        self._keep([])
        self._conversation = secrets.token_hex(12)
        self._save_chat()

    def _keep(self, rows: list[dict]) -> None:
        if len(rows) < len(self._history):
            self._cut = secrets.token_hex(4)
        self._history = rows

    def _trim(self) -> bool:
        """What is past its days, or too much, goes; whether anything did."""
        start = _kept_from(self._history, self._log_days())
        self._keep(self._history[start:])
        return start > 0

    def _threads(self) -> Iterator[tuple[str, list[dict]]]:
        """Each chat of this page with its messages, the present one last."""
        messages: list[dict] = []
        for message in self._history:
            if message.get("role") == "break":
                yield str(message.get("thread")), messages
                messages = []
            else:
                messages.append(message)
        yield self._conversation, messages

    def _follow_log(self) -> bool:
        """What left the character's own record of these chats, by whichever way of
        forgetting and also while this page was closed, leaves here too; whether anything changed."""
        base = (self._runtime() / (self.config().get("MEMORY_FILE") or AgentSettings.memory_file)).parent
        if not self._log_days():
            self._followed = {}
            return self._follow_recent(base / "recent.json")
        for message in self._history:
            message.pop("held", 0)
        folder = base / "log"
        gone, seen, found = set(), {}, False
        for thread, messages in self._threads():
            path = folder / chatlog.file_name(f"private:{access.PAGE_PLATFORM}:{thread}")
            beside = chatlog.moments_path(path)
            now = file_stamp(path), file_stamp(beside), self._seq
            stamp, whys = self._followed.get(thread, ((), {}))
            if stamp != now:
                try:
                    rows = _record(path)
                    moments = chatlog.read_moments(beside)
                except OSError:
                    seen[thread] = stamp, whys
                    continue  # held by a writer for an instant: the next look finds it
                whys, before = {}, 0
                for message in messages:
                    if message.get("open"):
                        continue  # its line comes with the answer: an equal one is not it
                    if "line" not in message:
                        line = _line_of(message, rows.values(), before)
                        if line:
                            message["line"], found = line, True
                    elif message["line"] not in rows or not _stands_in(message, rows[message["line"]]):
                        gone.add(message["seq"])
                    before = message.get("line") or before
                    why = _why_of(message, moments)
                    if why:
                        found |= not message.get("why")
                        message["why"], whys[message["seq"]] = True, why
                    elif message.pop("why", False):
                        # Forgotten: a page which shows it starts over.
                        self._cut, found = secrets.token_hex(4), True
            seen[thread] = now, whys
        self._followed = seen
        self._keep([m for m in self._history if m["seq"] not in gone])
        return bool(gone) or found

    def _follow_recent(self, path: Path) -> bool:
        """The same without a log, by the last lines the character holds. Words left here
        would be its history again once those are too old (dm._page_turns)."""
        changed = any([m.pop(key, 0) for m in self._history for key in ("line", "why")])
        try:
            rows, whole = _held(path, self._page_key())
        except (OSError, ValueError, KeyError):
            return changed  # being written, or the chat is too old to be there
        gone, before = set(), 0
        for message in self.thread():
            held = message.get("held")
            if message.get("open"):
                continue
            if held not in whole:
                # Not found yet, or its line has another number since.
                line = _line_of(message, rows.values(), before)
                if line and line != held:
                    message["held"], changed = line, True
            elif held not in rows or not _stands_in(message, rows[held]):
                gone.add(message["seq"])
            before = message.get("held") or before
        self._keep([m for m in self._history if m["seq"] not in gone])
        return bool(gone) or changed

    def whys(self) -> dict[int, str]:
        """The model's own words on what the page shows, by the number of the message."""
        return {seq: why for _stamp, whys in self._followed.values() for seq, why in whys.items()}

    def tidy(self) -> None:
        """Drop what is past its time or was forgotten elsewhere."""
        # Each: none waits for the other.
        if self._trim() | self._follow_log() | self._unsaved:
            self._save_chat()

    def _append(self, entries: list[dict]) -> list[dict]:
        for entry in entries:
            self._seq += 1
            entry.update(seq=self._seq, at=time.time())
        self._history = self._history + entries
        self._trim()
        return entries

    def _entry(self, item: dict) -> dict | None:
        """A reply item as a chat message: text, or a picture stored for the page
        to show; None for what the page cannot show."""
        kind = item.get("type")
        if kind == "text" and str(item.get("text") or "").strip():
            return {"role": "assistant", "text": str(item["text"])}
        if kind == "image":
            name = self._keep_picture(item.get("b64"))
            if name:
                return {"role": "assistant", "picture": name}
        return None

    def _entries(self, items: list) -> list[dict]:
        return [entry for entry in map(self._entry, items) if entry]

    def choose_picture(self, data: bytes) -> str:
        """Store a picture for a message of the person at the page; its name for chat()."""
        if not _picture_kind(data):
            raise ValueError("avatar_type")
        _opened(data).close()
        name = self._store_picture(data)
        if not name:
            raise OSError("the picture could not be stored")
        now = time.time()
        waiting = {n: at for n, at in self._chosen.items() if n != name and now - at < CHOSEN_S}
        self._chosen = dict([*waiting.items(), (name, now)][-CHOSEN_PICTURES:])
        return name

    def _keep_picture(self, encoded) -> str:
        """Store a picture the character sent; its file name, or "" when it is not one."""
        text = str(encoded or "")
        if not text or len(text) > MAX_PICTURE * 4 // 3 + 4:
            return ""
        try:
            return self._store_picture(base64.b64decode(text, validate=True))
        except (binascii.Error, ValueError):
            return ""

    def _store_picture(self, data: bytes) -> str:
        """The name it is served under, or "" where it is no picture or cannot be written."""
        kind = _picture_kind(data)
        if not kind:
            return ""
        name = f"{hashlib.sha256(data).hexdigest()[:40]}.{kind}"
        path = self._pictures / name
        try:
            self._pictures.mkdir(parents=True, exist_ok=True)
            if not self._own_folder() or path.is_symlink():
                return ""
            if not path.is_file():
                # Exclusive: never through a link or file that appeared since the check.
                with open(path, "xb") as file:
                    file.write(data)
        except FileExistsError:
            return name if path.is_file() and not path.is_symlink() else ""
        except OSError:
            return ""
        return name

    def picture(self, name: str) -> Path | None:
        """A picture a message in this chat shows; None for any other name, link or missing file."""
        if not any(m.get("picture") == name for m in self._history):
            return None
        return self._stored(name)

    def _stored(self, name: str) -> Path | None:
        if not PICTURE_NAME.fullmatch(str(name or "")):
            return None
        folder = self._pictures
        path = folder / name
        try:
            # Resolving follows links and junctions: one leading out is refused.
            if not path.is_file() or not self._own_folder() or path.resolve() != folder.resolve() / name:
                return None
        except OSError:
            return None
        return path

    def _own_folder(self) -> bool:
        """The pictures folder exists and is not a link to another place."""
        folder = self._pictures
        try:
            return folder.is_dir() and folder.resolve() == folder.parent.resolve() / folder.name
        except OSError:
            return False

    def _prune_pictures(self) -> None:
        """Pictures no message shows any more are removed with the messages."""
        kept = {m.get("picture") for m in self._history} | {
            name for name, at in self._chosen.items() if time.time() - at < CHOSEN_S}
        try:
            stored = list(self._pictures.iterdir()) if self._own_folder() else []
        except OSError:
            return
        for path in stored:
            if PICTURE_NAME.fullmatch(path.name) and path.name not in kept and not path.is_symlink():
                try:
                    path.unlink()
                except OSError:
                    pass

    def _save_chat(self) -> None:
        try:
            atomic_write_text(self._history_path, json.dumps(
                {"conversation": self._conversation, "seq": self._seq, "messages": self._history,
                 "cut": self._cut}, ensure_ascii=False))
            self._unsaved = False
        except OSError:
            # A full disk ends no answer: the chat goes on, and is saved once there is room (tidy).
            self._unsaved = True
        self._prune_pictures()
        self._name_owner()

    def take_delivery(self, delivery: dict) -> tuple[str, int]:
        """A message the character sends on its own (an outbox delivery) joins this chat."""
        if str(delivery.get("conversation_key") or "") != self._page_key():
            # A chat that has since been replaced: nothing is shown for it again.
            return "unsupported", 0
        if self._forgetting:
            # The chat is being forgotten and replaced: shown now, it would vanish yet count as sent.
            return "failed", 0
        items = delivery.get("items") or []
        entries = []
        # An ack counts the leading items that went out, so showing stops at the first that cannot be shown.
        for item in items:
            entry = self._entry(item) if isinstance(item, dict) else None
            if entry is None:
                break
            if delivery.get("reason") == "proactive":
                entry["mode"] = "proactive"
            entries.append(entry)
        if entries:
            self._append(entries)
            self._save_chat()
        if not entries:
            return "failed", 0
        return ("sent" if len(entries) == len(items) else "partial"), len(entries)

    async def outbox_loop(self) -> None:
        """Collect what the character sends to this page's chat after a reply,
        or on its own, while the character service runs. Only deliveries
        addressed to this page's connector are ever handed to it."""
        async def take(delivery: dict) -> tuple[str, int]:
            return self.take_delivery(delivery)

        # One loop per page: a second pull under the same connector would settle the first one's deliveries.
        if self._pulling:
            return
        self._pulling = True
        connector, address, process, wait, resume = None, None, None, 0.0, 0.0
        try:
            async with httpx.AsyncClient(trust_env=False) as client:
                while not self._closed:
                    if wait:
                        await asyncio.sleep(wait)
                    wait = OUTBOX_IDLE_S
                    try:
                        self.tidy()
                        token = self.config().get("CONNECTOR_TOKEN", "")
                        if not self.services.running("agent") or not token:
                            continue
                        current = (self.services.agent_url, token)
                        agent = self.services.processes.get("agent")
                        if connector is None or current != address or agent is not process:
                            # A service started since has a new outbox: pull it at once.
                            connector, address, process, resume = _connector_type()(
                                *current, connector_id=PAGE_CONNECTOR, client=client), current, agent, 0.0
                    except Exception:
                        # Unreadable settings (a bad port, say) may be fixed while the page runs.
                        connector = None
                        continue
                    if time.monotonic() < resume:
                        continue
                    started = time.monotonic()
                    try:
                        answer = await connector.pull_once(wait_s=25)
                    except httpx.HTTPStatusError as error:
                        # 404: the outbox is switched off in this service's settings.
                        resume = time.monotonic() + (60.0 if error.response.status_code == 404 else 5.0)
                        continue
                    except Exception:
                        # Most often a service still starting; cheap to ask again soon.
                        wait = 1.0
                        continue
                    received = time.monotonic()
                    deliveries = answer.get("deliveries") or []
                    try:
                        for delivery in deliveries:
                            # Acknowledged on the next pull, as every connector does.
                            await connector._deliver_one(delivery, take, received)
                    except Exception:
                        # Unacknowledged, it counts as not sent; the next pull goes on.
                        pass
                    # An answer that came back at once with nothing: the service did not hold the pull.
                    wait = 0.0 if deliveries or received - started >= 1.0 else 1.0
        finally:
            self._pulling = False

    def _runtime(self) -> Path:
        # Where the service keeps its state, read the way its own process gets
        # it: .env over this process's environment, else <home>/runtime.
        configured = self.config().get("AGENT_RUNTIME_DIR")
        if configured is None:
            configured = os.environ.get("AGENT_RUNTIME_DIR", "")
        runtime = Path(configured.strip() or "runtime").expanduser()
        return runtime if runtime.is_absolute() else self.home / runtime

    def _name_owner(self) -> None:
        """Tell the service who talks in this page's chat: its owner."""
        path = self._runtime() / access.PAGE_OWNER_FILE
        if self.home not in path.resolve().parents:
            return  # a runtime folder outside the home is not this page's to write
        try:
            if path.read_text(encoding="utf-8").strip() == self._conversation:
                return
        except (OSError, UnicodeDecodeError):
            pass
        try:
            atomic_write_text(path, self._conversation)
            os.chmod(path, 0o600)
        except OSError:
            pass

    async def forget_chat(self) -> dict:
        """Forget everything this page's chats remember, the ones "New chat" left
        behind included, then begin a new one. What chats on the platforms
        remember about the page's owner is kept."""
        async with self._chat_lock:
            self._forgetting = True
            try:
                raw = await self._memory_call(
                    "POST", "/api/dashboard/memory/forget_chat", lambda files: self._forget_in(files, self._page_key()),
                    json={"conv": self._page_key(), "earlier_page": True})
                self.clear_chat()
            finally:
                self._forgetting = False
        return {"ok": True, "forgotten": int(raw.get("forgotten") or 0)}

    @staticmethod
    def _forget_in(files, conv: str) -> dict:
        """Forget a chat, or for the page every chat of its own, in a stopped character's files."""
        from .dashboard import _memory_count, page_threads
        threads = page_threads(files) if channels.platform_of(conv) == access.PAGE_PLATFORM else ()
        count = 0
        for key in {conv, *threads}:
            count += _memory_count(files, key)
            files._forget_chat(key)
        files._maybe_flush_recent()
        return {"forgotten": count}

    async def chat(self, text: str, retry: int | None = None, pictures: Iterable[str] = ()) -> None:
        """Send `text` and the chosen `pictures` and take the answer in. `retry` names the unanswered
        message this one sends again, pictures included, which then goes."""
        if not self.config().get("LLM_API_KEY"):
            raise ValueError("key_required")
        if self.paused():
            raise ValueError("paused")
        text, pictures = _clean_prompt_source(text), list(dict.fromkeys(pictures))
        text = text if text.strip() else ""
        if len(text) > 8000 or len(pictures) > SENT_PICTURES or not set(pictures) <= self._chosen.keys():
            raise ValueError("invalid_message")
        async with self._chat_lock:
            self._name_owner()
            again = [m for m in self._history if retry and m.get("failed") and retry in (m["seq"], m.get("of"))]
            if retry and not again:
                return  # sent again already, from another device
            pictures = pictures or [m["picture"] for m in again if m.get("picture")]
            if not text and not pictures:
                raise ValueError("invalid_message")
            self._keep([m for m in self._history if m not in again])
            # Recorded first, so a message sent on its own during the reply comes after it.
            said = self._append([{"role": "user", "picture": name, "open": True} for name in pictures]
                                + [{"role": "user", "text": text, "open": True}] * bool(text))
            for message in said[:-1]:
                message["of"] = said[-1]["seq"]
            self._chosen = {name: at for name, at in self._chosen.items() if name not in pictures}
            self._save_chat()
            try:
                while True:
                    restarts = self._restarts
                    try:
                        answer = await self._ask(text, pictures)
                        break
                    except Exception:
                        # A setting saved meanwhile took the character away under the message: nothing
                        # is wrong with the model, and the one started in its place gets the message.
                        # Each repeat needs a restart of its own, so a real failure is told at once.
                        if restarts == self._restarts:
                            raise
            except BaseException as error:
                self._unanswered(said, "chat_paused" if self.paused() else chat_failure(error))
                raise
            items = [item for item in answer.get("replies") or [] if isinstance(item, dict)]
            excuse = next((item for item in items if item.get("reason") == "excuse"), None)
            if excuse is not None:
                # The model failed: here the admin checks the setup, so it is reported, not chatted about.
                failed = ReplyFailed(REPLY_FAILURES.get(str(excuse.get("cause") or ""), "chat_failed"))
                self._unanswered(said, failed.code)
                raise failed
            for message in said:
                del message["open"]
            entries = self._entries(items)
            command = self._memory_command(text) if entries and not pictures else None
            for entry in entries:
                # An answer to a memory command is shown whole at once, not typed out.
                if command:
                    entry["command"] = command[0]
            if not entries and answer.get("quiet"):
                entries = [{"role": "quiet", "reason": str(answer["quiet"])}]
            self._append(entries)
            self._drop_forgotten(command, said[-1], entries)
            self._save_chat()

    async def _ask(self, text: str, pictures: list[str]) -> dict:
        """`text` and `pictures` to the character, started if need be; its answer."""
        if self.paused():
            raise ValueError("paused")  # since this message began to wait its turn
        await asyncio.to_thread(self.services.start_agent)
        shown = [await asyncio.to_thread(_for_the_character, path) for path in filter(None, map(self._stored, pictures))]
        job = self.job["id"]
        asked = asyncio.create_task(send_chat_items(
            self.services.agent_url, self.config().get("CONNECTOR_TOKEN", ""), self._conversation, text, shown))
        try:
            # The connector sends again for minutes to a character that went away: not to one that stays away.
            while not (await asyncio.wait({asked}, timeout=ASK_LOOK_S))[0]:
                if self.paused() or self._closed:
                    raise ValueError("paused")
                if self.status() == "stopped" and self.job["id"] != job and self.job["action"] == "start":
                    raise RuntimeError("agent could not start")
            return asked.result()
        finally:
            asked.cancel()

    def _memory_command(self, text: str):
        """(kind, argument, chat language) when the character reads `text` as a
        memory command; None for conversation or when it cannot be told."""
        values = self.config()
        try:
            if self._commands is None:
                self._commands = _CommandReader()
            return self._commands.read(text, values.get("PERSONA_NAME", "").strip(),
                                       _card_aliases(self.home, values),
                                       langs.normalize(values.get("AGENT_LANG")) or "en")
        except Exception:
            return None

    def _drop_forgotten(self, command, said: dict, answer: list[dict]) -> None:
        """After a forget the character carried out, the page's own record of
        the forgotten words goes too: each earlier message holding them and the
        replies that answered it. The command and its answer stay."""
        if not command or command[0] != "forget":
            return
        from . import chatlangs
        from .memory import _forget_query, _share_named
        spec = chatlangs.SPECS.get(command[2])
        if spec is None:
            return
        done = {str(s).strip().lower() for s in spec.replies.get("forgotten", ())}
        if not any(str(e.get("text") or "").strip().lower() in done for e in answer):
            return
        query = _forget_query(command[1], spec)

        def hit(text: str) -> bool:
            return _share_named(query, text, spec) == 1  # as the character found its note

        rows = self._history
        fixed = {id(said), *(id(e) for e in answer)}
        gone: set[int] = set()
        dropping = False
        for i, message in enumerate(rows):
            if id(message) in fixed or message.get("role") == "break":
                dropping = False
                continue
            text = str(message.get("text") or "")
            if message.get("role") == "user":
                dropping = hit(text)
            if dropping or hit(text):
                gone.add(i)
        for i in sorted(gone):
            # One line of a memory answer went: its other lines ("Here is what
            # I remember:") and the question that asked for them go with it.
            if not rows[i].get("command"):
                continue
            first = last = i
            while first > 0 and rows[first - 1].get("command") and id(rows[first - 1]) not in fixed:
                first -= 1
            while (last + 1 < len(rows) and rows[last + 1].get("command")
                   and id(rows[last + 1]) not in fixed):
                last += 1
            if first > 0 and rows[first - 1].get("role") == "user" \
                    and id(rows[first - 1]) not in fixed:
                first -= 1
            gone.update(range(first, last + 1))
        self._keep([m for i, m in enumerate(rows) if i not in gone])

    def drop_commands(self) -> None:
        """After a forget or a correction elsewhere: what the character once listed as remembered goes,
        and what it was asked to remember unless its record holds the message, which is then followed."""
        rows, kept, gone = self._history, [], False
        for message, after in zip(rows, [*rows[1:], {}]):
            asked = message.get("role") == "user"
            command = (after if asked else message).get("command")
            if asked or command != "remember":
                gone = command == "recall" or command == "remember" and not message.get("line")
            if not gone:
                kept.append(message)
        if len(kept) < len(rows):
            self._keep(kept)
            self._save_chat()

    def _unanswered(self, said: list[dict], code: str) -> None:
        """Kept, marked, so the person can see which message went unanswered and send it again."""
        for message in said:
            del message["open"]
            message["failed"] = code
        self._save_chat()
