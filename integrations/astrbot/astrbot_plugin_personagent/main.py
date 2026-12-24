"""AstrBot plugin: a personagent connector for every AstrBot platform.

It speaks the connector protocol in docs/connectors.md of the agent repo.
Each message AstrBot receives becomes the neutral inbound event, POSTed to
the agent's /v1/events; the reply items that come back are sent as
AstrBot message chains. Messages nobody asked for (openers, follow-ups, the
excuse after a failed model call) wait in the agent's outbox, which this
plugin pulls and delivers through context.send_message.

What each adapter can and cannot do is in platforms.py, and the sends that go
around an adapter are in senders.py. The signing and the outbox loop are the
connector SDK, vendored as personagent_connector.py.

Reply items: {"type": "text", "text", "mention_user_id"?, "reply_to_message_id"?}
or {"type": "image", "b64", ...}. mention_user_id is "<platform>:<raw id>";
reply_to_message_id is "<platform>:<conversation>:<raw mid>", the agent's
own spelling of inbound message ids.
"""

import asyncio
import base64
import collections
import contextlib
import logging
import os
import random
import re
import secrets
import sys
import tempfile
import time
from urllib.parse import urlsplit

import httpx

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.platform import MessageType
from astrbot.api.star import Context, Star
import astrbot.api.message_components as Comp
from astrbot.core.platform.message_session import MessageSession

from . import personagent_connector as sdk
from .platforms import (
    LINE_MEDIA_KINDS,
    WECOM_AI_MEDIA_KINDS,
    Rules,
    _get,
    dingtalk_quote,
    escape,
    image_suffix,
    is_private_url,
    kook_segments,
    lark_forwarded,
    lark_unmapped,
    media_kind,
    native_message_id,
    rules_for,
    seconds,
    sent_at,
    sent_note,
    slack_segments,
    smaller_image,
    split_text,
    wecom_ai_quote,
)
from .senders import sender_for

DEFAULT_PERSONAGENT_URL = "http://127.0.0.1:8080"
DEFAULT_TIMEOUT_S = 420
DEFAULT_FORWARD_THRESHOLD = 1500
DEFAULT_QUOTE_MAX_CHARS = 200
DEFAULT_MAX_INLINE_IMAGE_BYTES = 4_000_000
# Base64 an event may carry in total; the agent refuses bodies over 8 MB.
_EVENT_B64_BUDGET = 6_000_000
# How long a delivery waits for its platform to come up after a restart:
# AstrBot loads plugins before platforms.
_PLATFORM_WAIT_S = 30
# Telegram and Mattermost take their typing sign down after five or six seconds.
_TYPING_EVERY_S = 4.0
# The plugin store key for the reply handles the plugin minted.
_HANDLES_KEY = "reply_handles"

# How long a LINE name is kept, and how long a lookup that gave none.
_NAME_TTL_S = 86400
_NO_NAME_TTL_S = 600

# Statuses where another try can succeed: 500 is the agent failing on the
# event, 429 its admission gate.
_RETRYABLE_STATUSES = frozenset({429, 500})
_RETRY_BACKOFFS_S = (0.3, 0.8)
# How long an event waits for an agent that is away: a restart takes less, and
# after it AstrBot's own model may answer.
_AGENT_AWAY_S = 20.0

# Discord leaves mentions, channels and custom emoji as raw markup in the text
# (discord.py's own syntax), unfolded before the agent sees it with the names
# in the platform's own objects.
_DISCORD_USER = re.compile(r"<@!?(\d+)>")
_DISCORD_ROLE = re.compile(r"<@&(\d+)>")
_DISCORD_CHANNEL = re.compile(r"<#(\d+)>")
_DISCORD_EMOJI = re.compile(r"<a?:(\w+):\d+>")
_SLACK_ID = re.compile(r"<([@#])([A-Z0-9]+)")


def _media(kind: str, **fields: str) -> dict:
    """A `media` segment: the agent, not the plugin, words what it cannot see."""
    return {"type": "media", "kind": kind, **{k: v for k, v in fields.items() if v}}


class _Prefixed(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        return f"personagent: outbox: {msg}", kwargs


# The SDK's pull loop reports into AstrBot's log, under this plugin's name.
sdk.logger = _Prefixed(logger, {})


def _comp_is(comp, name: str) -> bool:
    cls = getattr(Comp, name, None)
    return cls is not None and isinstance(comp, cls)


def _adapt_inbound(platform: str, event, segments: list) -> list:
    """Platform-specific unfolding of text the adapter left raw."""
    if platform not in ("discord", "kook"):
        return segments
    raw = getattr(event.message_obj, "raw_message", None)
    out = []
    for seg in segments:
        if seg.get("type") != "text":
            out.append(seg)
        elif platform == "discord":
            out.extend(_discord_text(seg.get("text") or "", raw))
        else:
            out.extend(kook_segments(seg.get("text") or ""))
    return out


def _discord_text(text: str, raw) -> list:
    """Split Discord text into text + mention segments, resolving names
    from discord.py's Message.mentions / role_mentions / channel_mentions."""
    def names(attr, label):
        table = {}
        for obj in getattr(raw, attr, None) or []:
            oid = str(getattr(obj, "id", "") or "")
            if oid:
                table[oid] = str(getattr(obj, label, "") or getattr(obj, "name", "") or "")
        return table
    users = names("mentions", "display_name")
    roles = names("role_mentions", "name")
    channels = names("channel_mentions", "name")

    def plain(chunk: str) -> str:
        chunk = _DISCORD_EMOJI.sub(lambda m: f":{m.group(1)}:", chunk)
        chunk = _DISCORD_ROLE.sub(lambda m: "@" + (roles.get(m.group(1)) or "role"), chunk)
        return _DISCORD_CHANNEL.sub(lambda m: "#" + (channels.get(m.group(1)) or "channel"), chunk)

    out = []
    pos = 0
    for m in _DISCORD_USER.finditer(text):
        before = plain(text[pos:m.start()])
        if before:
            out.append({"type": "text", "text": before})
        uid = m.group(1)
        out.append({"type": "mention", "user_id": uid, "name": users.get(uid, "")})
        pos = m.end()
    tail = plain(text[pos:])
    if tail or not out:
        out.append({"type": "text", "text": tail})
    return out


def _flatten(segments: list) -> str:
    """Segments as one line of text, for a quote."""
    parts = []
    for seg in segments:
        if seg.get("type") == "text":
            parts.append(seg.get("text") or "")
        elif seg.get("type") == "mention":
            parts.append("@" + (seg.get("name") or seg.get("user_id") or ""))
        elif seg.get("type") == "emoji":
            parts.append(f":{seg.get('name') or ''}:")
    return "".join(parts)


def _outline(chain) -> str:
    """What a quoted message showed, when the adapter gives only its parts.
    Media reads as the placeholders the agent renders media segments as."""
    parts = []
    for comp in chain or []:
        if isinstance(comp, Comp.Plain):
            parts.append(comp.text or "")
        elif isinstance(comp, Comp.Image):
            parts.append("[image]")
        elif _comp_is(comp, "Record"):
            parts.append("[voice]")
        elif _comp_is(comp, "Video"):
            parts.append("[video]")
        elif _comp_is(comp, "File"):
            parts.append("[file]")
        elif isinstance(comp, Comp.Face):
            parts.append("[emoji]")
    return " ".join(p for p in parts if p).strip()


def _remove_files(paths) -> None:
    for path in paths:
        with contextlib.suppress(OSError):
            os.remove(path)


class _People:
    """Who the plugin has seen, per platform, bounded: the handle a mention
    needs where the platform mentions by username (Telegram, Mattermost,
    Misskey) while the agent knows people by id, and a display name."""

    def __init__(self, size: int = 4096):
        self._size = size
        self._by_id: collections.OrderedDict = collections.OrderedDict()
        self._by_handle: dict = {}

    def see(self, platform: str, user_id, handle=None, name=None) -> None:
        user_id = str(user_id or "")
        if not user_id:
            return
        handle = str(handle or "").lstrip("@") or None
        entry = self._by_id.pop((platform, user_id), {})
        entry = {"handle": handle or entry.get("handle"),
                 "name": str(name or "") or entry.get("name")}
        self._by_id[(platform, user_id)] = entry
        if handle:
            self._by_handle[(platform, handle.lower())] = user_id
        while len(self._by_id) > self._size:
            (plat, _uid), old = self._by_id.popitem(last=False)
            if old.get("handle"):
                self._by_handle.pop((plat, old["handle"].lower()), None)

    def handle(self, platform: str, user_id) -> str | None:
        return (self._by_id.get((platform, str(user_id))) or {}).get("handle")

    def name(self, platform: str, user_id) -> str | None:
        return (self._by_id.get((platform, str(user_id))) or {}).get("name")

    def id_for(self, platform: str, handle: str) -> str | None:
        return self._by_handle.get((platform, str(handle).lstrip("@").lower()))


class _Handles:
    """The reply handles this plugin minted, each bound to the conversation
    it came from, bounded like the agent's own store. The agent hands back
    whatever handle an admitted event carried, so only these are sent to."""

    def __init__(self, size: int = 4096):
        self._size = size
        self._bound: collections.OrderedDict = collections.OrderedDict()
        self.loaded = False

    def _trim(self) -> None:
        while len(self._bound) > self._size:
            self._bound.popitem(last=False)

    def mint(self, handle: str, platform: str, conversation_type: str,
             conversation_id: str) -> bool:
        """Bind a handle; True when that changed what should be stored."""
        entry = (str(platform), str(conversation_type), str(conversation_id))
        changed = self._bound.pop(handle, None) != entry
        self._bound[handle] = entry
        self._trim()
        return changed

    def bound(self, handle: str):
        """(platform, conversation_type, conversation_id), or None."""
        return self._bound.get(handle)

    def load(self, rows) -> None:
        """Take what the plugin store kept; handles minted meanwhile win."""
        kept = collections.OrderedDict((row[0], tuple(row[1:])) for row in rows or [])
        for handle, entry in self._bound.items():
            kept.pop(handle, None)
            kept[handle] = entry
        self._bound = kept
        self._trim()
        self.loaded = True

    def rows(self) -> list:
        return [[handle, *entry] for handle, entry in self._bound.items()]


class PersonagentConnector(Star):
    """Forward all eligible messages to the persona agent, relay its replies,
    and deliver what it queues in its outbox."""

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.context = context
        self.config = config
        # Made on first use; AstrBot reloads the plugin when its config changes.
        self._client = None
        self._agent = None
        self._connector_id = str(config.get("connector_id") or "").strip()
        self._people = _People()
        # Thread id -> (author id, words) of the message the thread hangs from.
        self._roots: collections.OrderedDict = collections.OrderedDict()
        self._line_names: dict = {}
        self._handles = _Handles()
        self._outbox_task = None
        self._outbox_stop = asyncio.Event()
        # Until then a delivery waits for its platform: AstrBot loads plugins
        # before platforms.
        self._starting_until = None

    async def initialize(self):
        await self._ensure_connector_id()
        self._starting_until = time.monotonic() + _PLATFORM_WAIT_S
        if self.config.get("outbox_enabled", True) and self._outbox_task is None:
            self._outbox_task = asyncio.create_task(self._run_outbox())

    async def terminate(self):
        # A terminate that raises leaves the old poller running next to the
        # reloaded one (AstrBot only logs it), so nothing here may raise.
        self._outbox_stop.set()
        task, self._outbox_task = self._outbox_task, None
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        client, self._client = self._client, None
        if client is not None:
            with contextlib.suppress(Exception):
                await client.aclose()

    async def _ensure_connector_id(self) -> str:
        """A stable id for this AstrBot, kept across restarts in AstrBot's
        plugin store: the agent queues outbox deliveries by it."""
        if self._connector_id:
            return self._connector_id
        stored = await self.get_kv_data("connector_id", None)
        if not stored:
            stored = "astrbot-" + secrets.token_hex(6)
            await self.put_kv_data("connector_id", stored)
        self._connector_id = str(stored)
        return self._connector_id

    async def _load_handles(self) -> None:
        if self._handles.loaded:
            return
        self._handles.load(await self.get_kv_data(_HANDLES_KEY, None))

    async def _mint_handle(self, handle: str, platform: str, conversation_type: str,
                           conversation_id: str) -> None:
        """Bind a handle the outbox may later send to, before the agent can
        hand it back, and keep it across reloads."""
        await self._load_handles()
        if not self._handles.mint(handle, platform, conversation_type, conversation_id):
            return
        await self.put_kv_data(_HANDLES_KEY, self._handles.rows())

    def _outbox_running(self) -> bool:
        task = self._outbox_task
        return task is not None and not task.done()

    # ---------- inbound: AstrBot event -> neutral event ----------

    @filter.event_message_type(filter.EventMessageType.ALL, priority=sys.maxsize)
    async def forward_bare_mention(self, event: AstrMessageEvent):
        # Only "@bot": AstrBot's own handler (maxsize - 1) would take it, wait a
        # minute and read whatever anybody says next as a call.
        if self._bare_mention(event):
            async for result in self._forward(event):
                yield result

    @filter.event_message_type(filter.EventMessageType.ALL)
    async def forward_to_agent(self, event: AstrMessageEvent):
        if not self._bare_mention(event):
            async for result in self._forward(event):
                yield result

    @staticmethod
    def _bare_mention(event) -> bool:
        said = [comp for comp in getattr(event.message_obj, "message", None) or []
                if not (isinstance(comp, Comp.Plain) and not (comp.text or "").strip())]
        return (len(said) == 1 and isinstance(said[0], Comp.At)
                and str(said[0].qq) == str(event.get_self_id()))

    async def _forward(self, event: AstrMessageEvent):
        # ALL also matches OTHER_MESSAGE (system/channel events), which would
        # read as DMs below.
        msg_type = getattr(event.message_obj, "type", None)
        if msg_type not in (MessageType.GROUP_MESSAGE, MessageType.FRIEND_MESSAGE):
            return

        platform = event.get_platform_name()
        if platform in self._excluded():
            return
        raw = getattr(event.message_obj, "raw_message", None)
        if not self._is_chat_message(platform, raw):
            return

        bot_id = str(event.get_self_id())
        sender_id = str(event.get_sender_id())
        if sender_id and sender_id == bot_id:
            return  # never forward the bot's own messages

        group_id = "" if event.is_private_chat() else str(event.get_group_id() or "")
        if (platform == "wecom_ai_bot" and msg_type == MessageType.GROUP_MESSAGE
                and not group_id):
            # The smart-bot adapter types group messages GROUP but leaves the
            # group id only in the raw payload.
            group_id = str(_get(raw, "message_data", "chatid") or "")
        if self._slack_dm(platform, raw):
            group_id = ""
        is_group = bool(group_id)
        if not self._allowed(platform, is_group, group_id, sender_id):
            return
        # "*" forwards everything of that kind, so the agent's lists decide.
        prefiltered = "*" not in self._listed("groups" if is_group else "dm_users")

        self._remember_people(platform, event, raw)
        segments, addressed = await self._map_segments(event, bot_id, platform)
        text = event.message_str or ""
        if self._plain_note(platform, raw, text.strip()) is not None:
            # "Sticker: X", "[voice消息]": the adapter's words, not the person's.
            text = ""
        if platform == "telegram":
            # The adapter marks a reply to the bot with a "/@<bot> " prefix;
            # AstrBot cleans message_str but not the chain.
            text = self._strip_tg_wake_artifact(text, bot_id)
            stripped = False
            for seg in segments:
                if seg.get("type") == "text":
                    before = seg.get("text") or ""
                    seg["text"] = self._strip_tg_wake_artifact(before, bot_id)
                    stripped = seg["text"] != before
                    break
            # With a quote, that prefix is the chain's only sign of a reply
            # to the bot (Reply.sender_id is numeric, bot_id the username).
            # _addressed reads the raw update for photos and voice.
            if is_group and stripped and any(
                    seg.get("type") == "reply" for seg in segments):
                addressed = True
        if is_group and not addressed:
            addressed = self._addressed(platform, event, raw, bot_id, text)

        conversation_id = group_id if is_group else sender_id
        stamped = sent_at(platform, raw)
        if stamped is None:
            stamped = (getattr(event.message_obj, "timestamp", None)
                       or getattr(event.message_obj, "time", None))
        try:
            stamped = seconds(int(stamped))
        except (TypeError, ValueError, OverflowError):
            logger.warning(
                "personagent: dropping event without a valid "
                "time the platform sent it"
            )
            return
        capabilities = []
        if self._outbox_running() and self._can_speak_first(platform, raw):
            capabilities.append("outbox")
        # By configuration, not by whether this message quoted: the agent
        # rewrites its handles file whenever a conversation's capabilities change.
        if self._quote_chars():
            capabilities.append("quote_text")
        if self._drops_images(platform, event):
            capabilities.append("text_only")
        neutral_event = {
            "platform": platform,
            "conversation_type": "group" if is_group else "dm",
            "conversation_id": conversation_id,
            "sender_id": sender_id,
            "sender_name": await self._sender_name(platform, event, raw) or sender_id,
            "bot_id": bot_id,
            "message_id": (native_message_id(platform, raw)
                           or getattr(event.message_obj, "message_id", None)),
            "sent_at": stamped,
            "addressed": addressed,
            "segments": segments,
            "text": text,
            "prefiltered": prefiltered,
            "connector_id": await self._ensure_connector_id(),
            "reply_handle": self._reply_handle(event),
            "capabilities": capabilities,
        }
        group_name = await self._group_name(platform, event, raw) if is_group else ""
        if group_name and group_name != group_id:
            neutral_event["conversation_name"] = group_name
        if not neutral_event["reply_handle"]:
            del neutral_event["reply_handle"]
        elif "outbox" in capabilities:
            await self._mint_handle(neutral_event["reply_handle"], platform,
                                    neutral_event["conversation_type"], conversation_id)

        rules = rules_for(platform)
        temps: list = []
        thread = _get(raw, "root_id") if platform == "mattermost" else None
        typing = None
        if addressed or not is_group:
            # Anything else said in a group may well go unanswered.
            await self._typing(event, True)
            typing = asyncio.create_task(self._keep_typing(event))
        try:
            _replied, owned, replies = await self._post_to_agent(neutral_event)
            send = self._event_sender(event, platform, raw) if replies else None
            chains = self._render(
                replies, platform, is_group, conversation_id, temps,
                umo=neutral_event.get("reply_handle"))
            first = True
            for chain, _done in chains:
                if not first:
                    # A pause between bubbles, so they do not arrive as a burst.
                    await self._typing(event, True)
                    await asyncio.sleep(random.uniform(0.8, 1.8))
                first = False
                if platform == "lark" and await self._say_in_lark(event, raw, chain):
                    continue
                if thread:
                    # The adapter posts into the thread whose root a Reply names.
                    chain = [Comp.Reply(id=thread), *chain]
                if send is None:
                    yield self._result(event, chain, rules)
                    continue
                event.should_call_llm(True)  # which means: AstrBot's own model stays quiet
                try:
                    await send(chain)
                except Exception as e:
                    logger.warning(f"personagent: {platform} refused a reply: {e}")
                    break
        finally:
            if typing is not None:
                typing.cancel()
            _remove_files(temps)
            await self._typing(event, False)

        if owned and self.config.get("block_default", True):
            # On ownership, not on a reply: a PASS or a debounce merge in an
            # owned conversation must not fall through to AstrBot's own model.
            event.stop_event()

    def _listed(self, key: str) -> list:
        return [str(v) for v in (self.config.get(key) or [])]

    def _excluded(self) -> list:
        return self._listed("excluded_platforms")

    def _allowed(self, platform: str, is_group: bool, conversation_id: str,
                 sender_id: str) -> bool:
        """The plugin's own filter, for an incoming message and again for an
        outbox delivery: the lists may have changed since it was queued.
        An empty list forwards nothing of its kind; "*" forwards all of it."""
        if platform in self._excluded():
            return False
        allow = self._listed("groups" if is_group else "dm_users")
        raw_id = conversation_id if is_group else sender_id
        return ("*" in allow or raw_id in allow or f"{platform}:{raw_id}" in allow
                or f"{platform}:*" in allow)

    @staticmethod
    def _is_chat_message(platform: str, raw) -> bool:
        """Something a person wrote, not a platform event the adapter types
        as a message."""
        if platform == "aiocqhttp" and raw is not None:
            # Notices (poke, recall, input status, member joins) and friend or
            # group requests arrive typed as messages with an empty chain.
            post_type = _get(raw, "post_type")
            return post_type in (None, "message")
        if platform == "slack" and isinstance(raw, dict):
            # Joins, topic changes and other subtypes are not someone talking.
            return raw.get("subtype") in (None, "file_share", "thread_broadcast", "me_message")
        if platform == "wecom" and isinstance(raw, dict) and "_wechat_kf_flag" in raw:
            # Customer service: origin 3 is the customer; 4 is a system event
            # and 5 a human agent writing from WeCom.
            return raw.get("origin") in (None, 3)
        # Other bots and webhooks: answering them can go on forever.
        if platform == "mattermost":
            return "true" not in (_get(raw, "props", "from_bot"), _get(raw, "props", "from_webhook"))
        if platform == "misskey":
            return not _get(raw, "fromUser", "isBot")
        if platform == "kook":
            # Two bots that answer each other never stop, and KOOK may ban them.
            return not _get(raw, "extra", "author", "bot")
        return True

    @staticmethod
    def _slack_dm(platform: str, raw) -> bool:
        """The adapter types a DM as a group when Slack does not answer its
        question about the channel; the event says it too."""
        return platform == "slack" and _get(raw, "channel_type") == "im"

    def _can_speak_first(self, platform: str, raw=None, inst=None) -> bool:
        if not rules_for(platform).outbox:
            return False
        if platform == "wecom":
            # Customer-service mode refuses send_by_session.
            if isinstance(raw, dict) and "_wechat_kf_flag" in raw:
                return False
            if inst is not None and hasattr(getattr(inst, "client", None), "kf_message"):
                return False
        return True

    def _reply_handle(self, event) -> str:
        """Where the outbox can reach this conversation later: AstrBot's
        unified_msg_origin. With unique_session on, AstrBot rewrites a group
        event's session to one member; DingTalk, QQ official and Misskey then
        send to that member instead of the group, so the group's own session
        (kept on message_obj) is used."""
        umo = str(getattr(event, "unified_msg_origin", "") or "")
        obj = event.message_obj
        msg_type = getattr(obj, "type", None)
        session = str(getattr(obj, "session_id", "") or "")
        if self._slack_dm(event.get_platform_name(), getattr(obj, "raw_message", None)):
            return f"{event.get_platform_id()}:{MessageType.FRIEND_MESSAGE.value}:{event.get_sender_id()}"
        if msg_type == MessageType.GROUP_MESSAGE and session:
            platform_id = str(event.get_platform_id())
            if platform_id:
                return f"{platform_id}:{msg_type.value}:{session}"
        return umo

    def _platform_inst_now(self, platform_id: str):
        return self.context.get_platform_inst(platform_id)

    def _event_inst(self, event):
        return self._platform_inst_now(str(event.get_platform_id()))

    def _remember_people(self, platform: str, event, raw) -> None:
        """Keep the usernames the outbound side needs to mention someone."""
        if platform == "telegram":
            for path in (("message", "from_user"),
                         ("message", "reply_to_message", "from_user")):
                user = _get(raw, *path)
                if user is not None and _get(user, "id") is not None:
                    self._people.see(platform, _get(user, "id"),
                                     _get(user, "username"), _get(user, "full_name"))
        elif platform == "mattermost":
            name = str(event.get_sender_name() or "")
            # Usernames never hold spaces; a display name would not mention.
            if name and not re.search(r"\s", name):
                self._people.see(platform, event.get_sender_id(), name, name)
        elif platform == "slack":
            # The adapter gives the id when Slack did not tell the name.
            if event.get_sender_name() != event.get_sender_id():
                self._people.see(platform, event.get_sender_id(), name=event.get_sender_name())
        elif platform == "misskey":
            user = _get(raw, "fromUser") or _get(raw, "user")
            username = _get(user, "username")
            if username:
                host = _get(user, "host")
                self._people.see(platform, event.get_sender_id(),
                                 f"{username}@{host}" if host else username,
                                 _get(user, "name") or username)

    async def _sender_name(self, platform: str, event, raw) -> str:
        name = ""
        if platform == "kook":
            # The name people see in this server; the adapter gives the username.
            name = str(_get(raw, "extra", "author", "nickname") or "")
        elif platform == "line":
            source = _get(raw, "source") or {}
            user, kind = _get(source, "userId"), _get(source, "type")
            room = _get(source, f"{kind}Id")
            if user:
                name = await self._line_name(event, f"profile/{user}" if kind == "user"
                                             else f"{kind}/{room}/member/{user}")
        return name or event.get_sender_name()

    async def _group_name(self, platform: str, event, raw) -> str:
        if platform == "line":
            group = _get(raw, "source", "groupId")
            return await self._line_name(event, f"group/{group}/summary") if group else ""
        name = str(_get(event.message_obj, "group", "group_name") or "")
        return "" if name == "N/A" else name  # older AstrBot, for a QQ group without one

    async def _line_name(self, event, path: str) -> str:
        """A name LINE's webhook leaves out: the adapter gives the first
        characters of the id in its place."""
        now = time.monotonic()
        name, until = self._line_names.get(path, ("", now))
        token = getattr(getattr(self._event_inst(event), "line_api", None),
                        "channel_access_token", "")
        if now < until or not token:
            return name
        try:
            self._client = self._client or httpx.AsyncClient()
            response = await self._client.get(
                f"https://api.line.me/v2/bot/{path}", timeout=5,
                headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            data = response.json()
            name = str(data.get("displayName") or data.get("groupName") or "").strip()
        except (httpx.HTTPError, ValueError) as e:
            logger.debug(f"personagent: LINE gave no name: {e}")
        if len(self._line_names) >= 4096:
            self._line_names.clear()
        self._line_names[path] = (name, now + (_NAME_TTL_S if name else _NO_NAME_TTL_S))
        return name

    def _drops_images(self, platform: str, event) -> bool:
        """This AstrBot is set up so that the adapter loses every picture."""
        if platform == "line":
            # LINE fetches a picture from a public https address.
            base = self.context.get_config().get("callback_api_base")
            return not str(base or "").startswith("https://")
        if platform == "wecom_ai_bot":
            inst = self._event_inst(event)
            return (getattr(inst, "connection_mode", "") == "long_connection"
                    and not getattr(inst, "webhook_client", None))
        return False

    async def _say_in_lark(self, event, raw, chain) -> bool:
        """Send a bubble to the chat itself: the adapter answers an event by
        quoting it, in every bubble. False where that is wanted, in a thread,
        or when the send failed, which AstrBot reports from 4.29 on."""
        chat = _get(raw, "chat_id")
        if not chat or _get(raw, "thread_id"):
            return False
        # A direct chat has a chat id too, and Feishu takes it like a group's.
        session = f"{event.get_platform_id()}:{MessageType.GROUP_MESSAGE.value}:{chat}"
        try:
            sent = await self.context.send_message(session, MessageChain(chain=chain))
        except Exception as e:
            logger.warning(f"personagent: could not write to the chat, replying instead: {e}")
            return False
        if sent:
            # AstrBot's own model answers where no plugin result was sent.
            event.should_call_llm(True)
        return bool(sent)

    def _addressed(self, platform: str, event, raw, bot_id: str,
                   text: str) -> bool:
        """The platform's own ways of addressing the bot that leave no At or
        Reply in the chain."""
        if platform == "telegram":
            replied = _get(raw, "message", "reply_to_message", "from_user", "username")
            return bool(replied and bot_id and str(replied).lower() == bot_id.lower())
        if platform == "discord":
            if any(str(_get(m, "id")) == bot_id for m in _get(raw, "mentions") or []):
                return True  # the adapter strips a leading <@bot> from the text
            bot_roles = {str(_get(r, "id")) for r in _get(raw, "guild", "me", "roles") or []}
            if any(str(_get(r, "id")) in bot_roles for r in _get(raw, "role_mentions") or []):
                return True
            author = _get(raw, "reference", "resolved", "author", "id")
            return author is not None and str(author) == bot_id
        if platform == "kook":
            author = _get(raw, "extra", "quote", "author", "id")
            return author is not None and str(author) == bot_id
        if platform == "satori":
            quoted = _get(raw, "message", "quote", "user", "id")
            return quoted is not None and str(quoted) == bot_id
        if platform == "line":
            mentionees = _get(raw, "message", "mention", "mentionees") or []
            return any(isinstance(m, dict) and m.get("isSelf") for m in mentionees)
        if platform == "dingtalk":
            return bool(_get(raw, "is_in_at_list"))
        if platform == "wecom_ai_bot":
            return True  # WeCom delivers only group messages that @ the bot
        if platform == "misskey":
            # The adapter only sees a mention at the very start of a room text.
            name = getattr(self._event_inst(event), "_bot_username", "") or ""
            return bool(name) and re.search(
                rf"@{re.escape(name)}(?![\w.-])", text, re.I) is not None
        return False

    @staticmethod
    async def _typing(event, on: bool) -> None:
        try:
            if event.get_platform_name() == "mattermost":  # the adapter has none
                raw = event.message_obj.raw_message
                if on:
                    await event.client.post_json("users/me/typing", {
                        "channel_id": _get(raw, "channel_id"), "parent_id": _get(raw, "root_id") or ""})
            elif on:
                await event.send_typing()
            else:
                await event.stop_typing()
        except Exception as e:  # an indicator must never cost a reply
            logger.debug(f"personagent: typing indicator failed: {e}")

    async def _keep_typing(self, event) -> None:
        while True:
            await asyncio.sleep(_TYPING_EVERY_S)
            await self._typing(event, True)

    @staticmethod
    def _event_sender(event, platform: str, raw):
        """How a reply to this event goes out where the adapter's own send
        loses something, else None."""
        if platform == "slack":
            return sender_for(platform, event.web_client, _get(raw, "channel"), _get(raw, "thread_ts"))
        if platform == "misskey":
            return sender_for(platform, event.client.api, event.message_obj.session_id)
        return None

    def _quote_chars(self) -> int:
        if not self.config.get("forward_quoted_text", True):
            return 0
        return int(self.config.get("quote_max_chars", DEFAULT_QUOTE_MAX_CHARS))

    def _reply_segment(self, message_id=None, text=None, sender_id=None,
                       sender_name=None) -> dict:
        seg = {"type": "reply"}
        if message_id not in (None, ""):
            seg["message_id"] = str(message_id)
        limit = self._quote_chars()
        if not limit:
            return seg
        text = str(text or "").strip()
        if text:
            seg["text"] = text if len(text) <= limit else text[:limit].rstrip() + "…"
        if sender_id not in (None, "", 0, "0"):
            seg["sender_id"] = str(sender_id)
        name = str(sender_name or "").strip()
        # Lark gives the first 8 characters of the sender's id as its name.
        if name and not (seg.get("sender_id") or "").startswith(name):
            seg["sender_name"] = name
        return seg

    async def _map_segments(self, event: AstrMessageEvent, bot_id: str, platform: str = ""):
        """Map AstrBot message components to neutral segments."""
        segments = []
        addressed = False
        obj = event.message_obj
        raw = getattr(obj, "raw_message", None)
        components = getattr(obj, "message", None) or []
        # OneBot keeps what AstrBot's components drop: face names, sticker
        # flags and store stickers (mface) are read from the raw segments.
        onebot = []
        if platform == "aiocqhttp":
            onebot = [s for s in (_get(raw, "message") or []) if isinstance(s, dict)]
        raw_faces = iter([s.get("data") or {} for s in onebot if s.get("type") == "face"])
        raw_images = iter([s.get("data") or {} for s in onebot if s.get("type") == "image"])
        sticker = _get(raw, "message", "sticker") if platform == "telegram" else None
        budget = [_EVENT_B64_BUDGET]
        appid = None
        if platform == "lark" and any(isinstance(c, Comp.Reply) for c in components):
            # A message the bot sent names the app id as its sender.
            appid = getattr(self._event_inst(event), "appid", None)
        if platform == "slack" and _get(raw, "text"):
            # Slack's own text: the adapter turns links into markdown, leaves
            # names out, and drops @here and user groups.
            segments = slack_segments(raw["text"], await self._slack_names(event, raw["text"]))
            addressed = any(seg.get("user_id") == bot_id for seg in segments)
            components = [c for c in components if not isinstance(c, (Comp.Plain, Comp.At))]
        elif platform == "misskey" and str(_get(raw, "file", "type") or "").startswith("image/"):
            # A chat message carries one `file`; the adapter looks for `files`.
            url = raw["file"]["url"]
            components = [*components, Comp.Image(file=url, url=url)]
        for comp in components:
            if _comp_is(comp, "File"):
                kind = self._file_kind(platform, raw, comp)
                segments.append(_media(kind) if kind else _media(
                    "file", name=str(getattr(comp, "name", "") or "").strip()))
                continue
            if _comp_is(comp, "Video"):
                segments.append(_media("video"))
                continue
            if _comp_is(comp, "Record"):
                said = self._voice_transcript(platform, event, raw, components)
                segments.append(_media("voice", transcript=said))
                continue
            if isinstance(comp, Comp.Plain):
                text = comp.text or ""
                if platform == "lark":
                    text = text.replace("@_all", "@all")  # Feishu's placeholder
                note = self._plain_note(platform, raw, text.strip())
                segments.extend(note if note is not None else [{"type": "text", "text": text}])
            elif isinstance(comp, Comp.At):
                target = str(comp.qq)
                name = str(getattr(comp, "name", "") or "")
                # Mentions arrive as typed; the agent matches bot_id exactly.
                if bot_id and target.lower() == bot_id.lower():
                    addressed = True
                    target = bot_id
                elif platform == "telegram":
                    # Telegram mentions by username but sends by numeric id;
                    # one person should be one id to the agent.
                    target = self._people.id_for(platform, target) or target
                if (platform == "kook" and target in ("all", "here")) or (
                        platform == "lark" and not target):
                    # Everyone, who has no id.
                    segments.append({"type": "text", "text": f"@{name or target} "})
                    continue
                segments.append({"type": "mention", "user_id": target, "name": name})
            elif isinstance(comp, Comp.Image):
                raw_image = next(raw_images, None)
                if sticker is not None and (_get(sticker, "is_animated")
                                            or _get(sticker, "is_video")):
                    continue  # .tgs / .webm: nothing the agent can look at
                seg = await self._image_segment(comp, platform, budget, raw)
                if seg is None:
                    continue
                if seg.get("type") == "image" and (
                        sticker is not None
                        or str((raw_image or {}).get("sub_type", "")) == "1"):
                    seg["sticker"] = True
                segments.append(seg)
            elif isinstance(comp, Comp.Face):
                data = next(raw_faces, None) or {}
                face_text = str(_get(data, "raw", "faceText") or data.get("faceText") or "")
                fid = str(getattr(comp, "id", "") or "")
                segments.append({"type": "emoji", "name": face_text.lstrip("/") or fid, "id": fid})
            elif isinstance(comp, Comp.Reply):
                # Quoting the bot addresses it (Telegram: see forward_to_agent).
                sender = str(getattr(comp, "sender_id", "") or "")
                name = getattr(comp, "sender_nickname", "")
                text = (getattr(comp, "message_str", "") or getattr(comp, "text", "")
                        or _outline(getattr(comp, "chain", None)))
                if platform == "satori":
                    # The adapter reads the quote's author from a field
                    # Satori v1 does not send, and fills the gaps with
                    # placeholders of its own.
                    user = _get(raw, "message", "quote", "user")
                    if _get(user, "id"):
                        sender = str(_get(user, "id"))
                        name = _get(user, "nick") or _get(user, "name") or name
                    elif name == "内容":
                        name = ""
                    if text == "[引用消息]":
                        text = _outline(getattr(comp, "chain", None))
                elif platform == "discord":
                    text = _flatten(_discord_text(text, _get(raw, "reference", "resolved")))
                if sender and (sender == bot_id or (appid and sender == appid)):
                    addressed = True
                segments.append(self._reply_segment(
                    getattr(comp, "id", None), text, sender, name))
            # Any other component type carries nothing the agent understands.

        if onebot:
            if not addressed and any(
                    s.get("type") == "at" and str((s.get("data") or {}).get("qq")) == bot_id
                    for s in onebot):
                addressed = True  # the adapter drops an At it cannot look up
            for s in onebot:
                if s.get("type") == "mface":
                    data = s.get("data") or {}
                    summary = str(data.get("summary") or "").strip("[]")
                    segments.append({"type": "emoji", "name": summary or "sticker",
                                     "id": str(data.get("emoji_id") or "")})
        if platform == "dingtalk" and not any(s.get("type") == "media" for s in segments):
            # Without the file, a voice message still has its words.
            said = self._voice_transcript(platform, event, raw, components)
            if said:
                segments.append(_media("voice", transcript=said))
        segments = _adapt_inbound(platform, event, segments)
        segments.extend(self._raw_stickers(platform, raw))
        if platform == "lark" and _get(raw, "message_type") == "merge_forward":
            segments.append({"type": "forward", "name": ""})
            segments.extend(await self._lark_forward(event, raw))
        if platform in ("slack", "mattermost"):
            author, reply = await self._thread_root(event, platform, raw)
            addressed = addressed or (author is not None and author == bot_id)
        elif any(seg.get("type") == "reply" for seg in segments):
            reply = None
        else:
            reply = self._raw_reply(platform, raw)
        if reply is not None:
            segments.insert(0, reply)
        if platform == "slack":
            segments.extend(await self._slack_forwards(event, raw))
        return segments, addressed

    async def _slack_names(self, event, text: str) -> dict:
        """Names for the people and channels in a Slack text, which holds
        only their ids."""
        names = {}
        for kind, sid in set(_SLACK_ID.findall(text)):
            names[sid] = self._people.name("slack", sid)
            if names[sid]:
                continue
            try:
                if kind == "@":
                    user = (await event.web_client.users_info(user=sid))["user"]
                    names[sid] = user.get("real_name") or user.get("name")
                else:
                    names[sid] = (await event.web_client.conversations_info(channel=sid))["channel"].get("name")
            except Exception as e:  # a private channel, say
                logger.debug(f"personagent: Slack did not name {sid}: {e}")
            else:
                self._people.see("slack", sid, name=names[sid])
        return names

    async def _slack_forwards(self, event, raw) -> list:
        """Messages shared from elsewhere in Slack, which arrive as attachments."""
        out = []
        for shared in _get(raw, "attachments") or []:
            if shared.get("is_share"):
                text = shared.get("text") or ""
                words = _flatten(slack_segments(text, await self._slack_names(event, text)))
                out += [{"type": "forward", "name": shared.get("author_name") or ""},
                        {"type": "text", "text": words}]
        return out

    async def _thread_root(self, event, platform: str, raw) -> tuple:
        """(author id, reply segment) of the message a thread hangs from, or
        (None, None) outside a thread. The event names its id only."""
        root = _get(raw, "thread_ts") if platform == "slack" else _get(raw, "root_id")
        if not root or root == _get(raw, "ts"):
            return None, None
        key = (_get(raw, "channel"), root)  # Slack's ts is unique within a channel only
        if key not in self._roots:
            try:
                if platform == "slack":
                    page = await event.web_client.conversations_replies(
                        channel=raw["channel"], ts=root, limit=1)
                    message = page["messages"][0]
                    author, text = message.get("user"), message.get("text") or ""
                    text = _flatten(slack_segments(text, await self._slack_names(event, text)))
                    media = message.get("files")
                else:
                    message = await event.client.get_json(f"posts/{root}")
                    author, text = message.get("user_id"), message.get("message")
                    media = message.get("file_ids")
            except Exception as e:
                logger.debug(f"personagent: could not read the start of a {platform} thread: {e}")
                author = _get(raw, "parent_user_id")
                return author, self._reply_segment(root, None, author)
            self._roots[key] = (author, text or ("[attachment]" if media else ""))
            if len(self._roots) > 512:
                self._roots.popitem(last=False)
        author, text = self._roots[key]
        return author, self._reply_segment(root, text, author, self._people.name(platform, author))

    def _plain_note(self, platform: str, raw, text: str):
        """Segments for a text the adapter wrote in place of something it
        did not map, or None when the text is the person's own."""
        if not text:
            return None
        if platform == "telegram":
            emoji = _get(raw, "message", "sticker", "emoji")
            if emoji and text == f"Sticker: {emoji}":
                return [{"type": "emoji", "name": str(emoji)}]
        elif platform == "wecom_ai_bot":
            kind = str(_get(raw, "message_data", "msgtype") or "")
            if text == f"[{kind}消息]" and text in WECOM_AI_MEDIA_KINDS:
                # WeCom sends a voice message as what it heard.
                said = str(_get(raw, "message_data", kind, "content") or "").strip()
                return [_media(WECOM_AI_MEDIA_KINDS[text], transcript=said)]
        elif platform == "line":
            message = _get(raw, "message") or {}
            kind = str(_get(message, "type") or "")
            if kind == "sticker" and text == "[sticker]":
                keywords = _get(message, "keywords") or []
                sticker_id = str(_get(message, "stickerId") or "")
                name = str(keywords[0]) if keywords else (sticker_id or "sticker")
                return [{"type": "emoji", "name": name, "id": sticker_id}]
            if kind and kind != "text" and text == f"[{kind}]":
                if kind in LINE_MEDIA_KINDS:
                    return [_media(LINE_MEDIA_KINDS[kind])]
                # A location, say: the protocol has no media kind for it.
                return [sent_note(kind, _get(message, "title") or _get(message, "address"))]
        return None

    @staticmethod
    def _file_kind(platform: str, raw, comp) -> str | None:
        """The media kind of voice or video an adapter hands over as a generic File."""
        name = str(getattr(comp, "name", "") or "")
        url = str(getattr(comp, "url", "") or "")
        if platform == "discord":
            for att in _get(raw, "attachments") or []:
                if (url and str(_get(att, "url")) == url) or str(_get(att, "filename")) == name:
                    return media_kind(str(_get(att, "content_type") or ""))
        elif platform == "slack" and isinstance(raw, dict):
            for f in raw.get("files") or []:
                if isinstance(f, dict) and f.get("name") == name:
                    return media_kind(str(f.get("mimetype") or ""))
        return None

    @staticmethod
    def _voice_transcript(platform: str, event, raw, components) -> str:
        """What a voice message said, where the platform transcribes it."""
        said = None
        if platform == "wecom":
            said = _get(raw, "recognition")
        elif platform == "weixin_official_account":
            said = _get(raw, "message", "recognition")
        elif platform == "dingtalk":
            said = _get(raw, "extensions", "content", "recognition")
        elif platform == "weixin_oc" and not any(
                isinstance(c, Comp.Plain) for c in components):
            said = event.message_str  # the adapter's message_str is the transcript
        return str(said or "").strip()

    async def _image_segment(self, comp, platform: str, budget: list, raw=None):
        """An image as the agent can fetch it: a public URL, or the bytes.
        Telegram URLs carry the bot token, and local paths, data: URIs and
        private hosts are out of the agent's reach, so those are inlined."""
        url = str(getattr(comp, "url", "") or "")
        file = str(getattr(comp, "file", "") or "")
        b64 = None
        if file.startswith("base64://"):
            b64 = file[len("base64://"):]
        else:
            src = url or file
            if not src:
                return None
            if src.startswith("data:"):
                head, _, data = src.partition(",")
                b64 = data if head.endswith(";base64") else None
            elif (src.startswith(("http://", "https://")) and platform != "telegram"
                    and not is_private_url(src)):
                return {"type": "image", "url": src}
            else:
                if platform == "telegram":
                    b64 = await self._telegram_download(raw, src)
                if not b64:
                    try:
                        b64 = await comp.convert_to_base64()
                    except Exception as e:
                        logger.debug(f"personagent: could not read an image: {e}")
        # The source stays here: the agent could not fetch it either.
        if not b64:
            return _media("photo")
        cap = min(int(self.config.get("max_inline_image_bytes", DEFAULT_MAX_INLINE_IMAGE_BYTES)),
                  budget[0] * 3 // 4)
        if len(b64) * 3 // 4 > cap:
            # A photo straight from a phone: a smaller copy shows the same thing.
            try:
                small = await asyncio.to_thread(smaller_image, base64.b64decode(b64), cap)
            except Exception as e:
                logger.debug(f"personagent: could not shrink an image: {e}")
                small = None
            if not small:
                return _media("photo")
            b64 = base64.b64encode(small).decode()
        budget[0] -= len(b64)
        return {"type": "image", "b64": b64}

    @staticmethod
    async def _telegram_download(raw, url: str):
        """Fetch a Telegram file through the adapter's own bot, so the proxy
        it is configured with applies."""
        try:
            bot = _get(raw, "message").get_bot()
            data = await bot.request.retrieve(url)
            return base64.b64encode(bytes(data)).decode()
        except Exception as e:
            logger.debug(f"personagent: telegram download failed: {e}")
            return None

    @staticmethod
    def _raw_stickers(platform: str, raw) -> list:
        """Stickers and files the adapter drops."""
        out = []
        if platform == "discord":
            for st in _get(raw, "stickers") or []:
                name = str(_get(st, "name") or "sticker")
                out.append({"type": "emoji", "name": name, "id": str(_get(st, "id") or "")})
                fmt = str(_get(st, "format", "name") or _get(st, "format") or "").lower()
                url = str(_get(st, "url") or "")
                if url and "lottie" not in fmt:
                    out.append({"type": "image", "url": url, "sticker": True})
        elif platform == "lark":
            out.extend(lark_unmapped(raw))
        elif platform == "dingtalk" and _get(raw, "message_type") == "video":
            out.append(_media("video"))
        elif platform == "misskey" and _get(raw, "file"):
            mime = str(raw["file"].get("type") or "")
            if not mime.startswith("image/"):
                kind = media_kind(mime)
                out.append(_media(kind) if kind else _media("file", name=raw["file"].get("name")))
        elif platform == "satori":
            content = str(_get(raw, "message", "content") or "")
            if "<video" in content:
                out.append(_media("video"))
        return out

    async def _lark_forward(self, event, raw) -> list:
        """What was forwarded: the event itself only says that something was."""
        try:
            from lark_oapi.api.im.v1 import GetMessageRequest
            request = GetMessageRequest.builder().message_id(_get(raw, "message_id")).build()
            response = await self._event_inst(event).lark_api.im.v1.message.aget(request)
        except Exception as e:
            logger.warning(f"personagent: could not read a forwarded Feishu message: {e}")
            return []
        if not response.success():
            logger.warning("personagent: Feishu did not show a forwarded message "
                           f"({response.code}: {response.msg}); it needs im:message:readonly, "
                           "and in a group im:message.group_msg too")
            return []
        return lark_forwarded(_get(response, "data", "items"))[:100]

    def _raw_reply(self, platform: str, raw):
        """A quote the adapter left in its raw message only."""
        if platform == "discord":
            ref = _get(raw, "reference")
            if ref is None:
                return None
            resolved = _get(ref, "resolved")
            content = _get(resolved, "content")
            text = _flatten(_discord_text(content, resolved)) if content else ""
            if not text and _get(resolved, "attachments"):
                text = "[attachment]"
            return self._reply_segment(
                _get(ref, "message_id"), text, _get(resolved, "author", "id"),
                _get(resolved, "author", "display_name"))
        if platform == "kook":
            quote = _get(raw, "extra", "quote")
            if not isinstance(quote, dict):
                return None
            content = quote.get("content")
            text = _flatten(kook_segments(content)) if isinstance(content, str) else ""
            return self._reply_segment(
                quote.get("id") or quote.get("rong_id"), text,
                _get(quote, "author", "id"),
                _get(quote, "author", "nickname") or _get(quote, "author", "username"))
        if platform == "telegram":
            # A voice message replaces the adapter's chain, Reply included.
            quoted = _get(raw, "message", "reply_to_message")
            if quoted is None or (_get(raw, "message", "is_topic_message") and _get(
                    raw, "message", "message_thread_id") == _get(quoted, "message_id")):
                return None
            user = _get(quoted, "from_user")
            return self._reply_segment(
                _get(quoted, "message_id"),
                _get(quoted, "text") or _get(quoted, "caption"),
                _get(user, "id"), _get(user, "username") or _get(user, "full_name"))
        if platform == "line":
            quoted = _get(raw, "message", "quotedMessageId")
            return self._reply_segment(quoted) if quoted else None
        if platform == "dingtalk":
            quoted = dingtalk_quote(raw)
            return self._reply_segment(*quoted) if quoted else None
        if platform == "wecom_ai_bot":
            text = wecom_ai_quote(_get(raw, "message_data", "quote"))
            return self._reply_segment(None, text) if text and self._quote_chars() else None
        return None

    @staticmethod
    def _strip_tg_wake_artifact(text: str, bot_id: str) -> str:
        """Strip the Telegram adapter's reply-to-bot prefix ("/@<bot> " or
        "/ ") from a text."""
        if not text:
            return text
        if bot_id:
            marker = f"/@{bot_id.lower()}"
            low = text.lower()
            if low.startswith(marker + " "):
                return text[len(marker) + 1:]
            if low == marker:
                return ""
        if text.startswith("/ "):
            return text[2:]
        return text

    # ---------- transport ----------

    @staticmethod
    def _endpoint_is_allowed(url: str, token: str) -> tuple[bool, str]:
        """Reject credential-free or cleartext forwarding beyond loopback."""
        try:
            parsed = urlsplit(url)
        except ValueError:
            return False, "personagent_url must be an absolute HTTP(S) URL"
        host = (parsed.hostname or "").lower()
        if not host or parsed.scheme not in ("http", "https"):
            return False, "personagent_url must be an absolute HTTP(S) URL"
        if host in ("localhost", "127.0.0.1", "::1"):
            return True, ""
        if parsed.scheme != "https":
            return False, (
                "off-host personagent_url must use HTTPS (or a private tunnel "
                "terminating at a loopback URL)"
            )
        if not token:
            return False, "off-host personagent_url requires a non-empty connector_token"
        return True, ""

    @staticmethod
    def _log_http_failure(exc, status: int) -> None:
        """Log a failed agent call with the agent's own error text: a 403
        can be the allowlist, the signature or a drifting clock."""
        try:
            detail = str(exc.response.json().get("error") or "")
        except ValueError:
            detail = ""
        if status == 403:
            logger.error(
                "personagent: agent refused the request (403): "
                + (detail or "check connector_token, the peer allowlist, and "
                             "this host's clock"))
        elif status == 413:
            logger.warning(
                "personagent: agent rejected the body as too large "
                f"(413){': ' + detail if detail else ''} -- usually an "
                "oversized inline image")
        elif status == 429:
            logger.info(
                "personagent: agent at capacity (429); this turn was dropped")
        elif status == 400:
            logger.warning(
                "personagent: agent rejected the event schema (400)"
                f"{': ' + detail if detail else ''}")
        else:
            logger.warning(
                f"personagent: agent request failed ({status})"
                f"{': ' + detail if detail else ''}")

    @staticmethod
    def _retry_wait(response, status: int, attempt: int) -> float:
        """Seconds to wait before resending; a 429 says how long."""
        if status == 429:
            try:
                wait = float(response.headers.get("Retry-After"))
            except (TypeError, ValueError, AttributeError):
                wait = None
            if wait is not None and 0 <= wait < float("inf"):
                return wait
        return _RETRY_BACKOFFS_S[attempt]

    def _base_url(self) -> str:
        """The agent's base URL; the endpoint paths are appended to it."""
        return str(self.config.get("personagent_url") or DEFAULT_PERSONAGENT_URL)

    def _timeout(self) -> float:
        return float(self.config.get("timeout_s") or DEFAULT_TIMEOUT_S)

    def _connector(self, base: str, token: str) -> sdk.Connector:
        """One for events and outbox: an answered pull also shows that the
        agent is back."""
        if self._agent is None:
            self._client = self._client or httpx.AsyncClient()
            self._agent = sdk.Connector(base, token, connector_id=self._connector_id,
                                        timeout_s=self._timeout(), resend_s=_AGENT_AWAY_S,
                                        client=self._client)
        return self._agent

    async def _post_to_agent(
            self, neutral_event: dict) -> tuple[bool, bool, list]:
        """POST one event; return (replied, owned, reply items). An agent
        older than the `owned` field answers with `handled` alone."""
        base = self._base_url()
        timeout = self._timeout()
        token = str(self.config.get("connector_token") or "")
        allowed, reason = self._endpoint_is_allowed(base, token)
        if not allowed:
            logger.warning(f"personagent: refusing unsafe personagent_url: {reason}")
            return False, False, []
        attempts = len(_RETRY_BACKOFFS_S) + 1
        for attempt in range(attempts):
            try:
                data = await self._connector(base, token).send_event(neutral_event)
                break
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status in _RETRYABLE_STATUSES and attempt < attempts - 1:
                    await asyncio.sleep(self._retry_wait(e.response, status, attempt))
                    continue
                self._log_http_failure(e, status)
                return False, False, []
            except (httpx.ReadTimeout, httpx.WriteTimeout):
                # Read/write only: the request reached the agent, which still
                # finishes the turn.
                logger.error(
                    "personagent: timed out waiting for the agent "
                    f"(timeout_s={timeout:.0f}); that reply is lost. Keep "
                    "3 x LLM_TIMEOUT_S under timeout_s."
                )
                return False, False, []
            except httpx.HTTPError as e:
                logger.warning(f"personagent: agent request failed: {e}")
                return False, False, []
        handled = bool(data.get("handled"))
        return handled, bool(data.get("owned", handled)), data.get("replies") or []

    # ---------- outbox: messages nobody asked for ----------

    async def _run_outbox(self) -> None:
        url = self._base_url()
        token = str(self.config.get("connector_token") or "")
        allowed, reason = self._endpoint_is_allowed(url, token)
        if not allowed:
            logger.warning(f"personagent: outbox off: {reason}")
            return
        wait_s = min(30, max(1, int(self.config.get("outbox_wait_s") or 25)))
        await self._ensure_connector_id()
        await self._connector(url, token).run_outbox(self._deliver, wait_s=wait_s, stop=self._outbox_stop)

    async def _platform_inst(self, platform_id: str):
        """The running adapter instance, waiting a little for one that is
        still starting."""
        if self._starting_until is not None and time.monotonic() > self._starting_until:
            return self._platform_inst_now(platform_id)
        for _ in range(_PLATFORM_WAIT_S):
            inst = self._platform_inst_now(platform_id)
            if inst is not None or self._outbox_stop.is_set():
                return inst
            await asyncio.sleep(1)
        return self._platform_inst_now(platform_id)

    async def _deliver(self, delivery: dict) -> tuple[str, int]:
        """Send one outbox delivery; return (ack status, items sent)."""
        handle = str(delivery.get("reply_handle") or "")
        items = delivery.get("items") or []
        try:
            # AstrBot's own parse, the one context.send_message applies.
            session = MessageSession.from_str(handle)
        except ValueError:
            return "unsupported", 0
        platform_id = session.platform_id
        if not platform_id:
            return "unsupported", 0
        conversation_type = str(delivery.get("conversation_type") or "")
        is_group = conversation_type == "group"
        conversation_id = str(delivery.get("conversation_id") or "")
        await self._load_handles()
        bound = self._handles.bound(handle)
        # The agent hands back whatever handle an admitted event carried, and
        # the lists below name only the conversation: the handle must be one
        # this plugin took from that very conversation.
        if bound is None or bound[1:] != (conversation_type, conversation_id) or (
                session.message_type != (MessageType.GROUP_MESSAGE if is_group
                                         else MessageType.FRIEND_MESSAGE)):
            logger.warning(
                f"personagent: outbox: {handle!r} is not an address of "
                f"{conversation_type} {conversation_id!r}; refused")
            return "refused", 0
        inst = await self._platform_inst(platform_id)
        if inst is None:
            logger.warning(
                f"personagent: outbox: no running platform {platform_id!r}")
            return "failed", 0
        platform = str(inst.meta().name)
        wanted = str(delivery.get("platform") or "")
        # QQ's ids may be spelled under "qq" (docs/connectors.md, Addressing).
        if platform != bound[0] or (wanted and wanted != platform
                                    and not (wanted == "qq" and platform == "aiocqhttp")):
            logger.warning(
                f"personagent: outbox: {platform_id!r} is {platform}, "
                f"not {wanted or bound[0]}; refused")
            return "refused", 0
        if not self._allowed(platform, is_group, conversation_id, conversation_id):
            return "refused", 0
        if not self._can_speak_first(platform, inst=inst):
            return "unsupported", 0
        if platform == "wecom" and not getattr(inst, "agent_id", None):
            # Learnt from the first message after a restart; until then the
            # adapter drops the send and still reports success.
            return "failed", 0
        temps: list = []
        rules = rules_for(platform)
        chains = self._render(items, platform, is_group, conversation_id, temps, umo=handle)
        send = (sender_for(platform, inst.get_client(), session.session_id)
                if platform in ("slack", "misskey") else None)
        sent = 0
        try:
            for n, (chain, done) in enumerate(chains):
                if n:
                    await asyncio.sleep(random.uniform(0.8, 1.8))
                try:
                    if send is not None:
                        await send(chain)
                        ok = True
                    else:
                        ok = await self.context.send_message(
                            handle, self._flagged(MessageChain(chain=chain), rules))
                except Exception as e:
                    logger.warning(f"personagent: outbox send failed: {e}")
                    ok = False
                if not ok:
                    return ("partial", sent) if sent else ("failed", 0)
                sent = done
        finally:
            _remove_files(temps)
        return "sent", len(items)

    # ---------- outbound: neutral reply items -> AstrBot chains ----------

    @classmethod
    def _result(cls, event, chain, rules: Rules):
        return cls._flagged(event.chain_result(chain), rules)

    @staticmethod
    def _flagged(result, rules: Rules):
        # A persona's bubble is chat, not a picture of text, and on QQ
        # official and DingTalk not the markdown the adapter defaults to.
        for method, arg in (("use_t2i", False),) + (
                (("use_markdown", False),) if rules.plain_text else ()):
            fn = getattr(result, method, None)
            if callable(fn):
                fn(arg)
        return result

    def _forward_threshold(self, umo=None) -> int:
        """Above this many characters AstrBot turns a QQ reply into a
        merged-forward card, which no person would send."""
        conf = self.context.get_config(umo) if umo else self.context.get_config()
        value = (conf.get("platform_settings") or {}).get("forward_threshold",
                                                          DEFAULT_FORWARD_THRESHOLD)
        return max(int(value), 50)

    def _render(self, items: list, platform: str, is_group: bool,
                conversation_id: str, temps: list, umo=None) -> list:
        """Reply items as the chains to send, each with how many items are
        complete once it is out: [(chain, items_done), ...]."""
        rules = rules_for(platform)
        max_chars = rules.max_chars
        if platform == "aiocqhttp":
            max_chars = self._forward_threshold(umo)
        bubbles = []
        for index, item in enumerate(items, 1):
            parts = self._item_bubbles(item, platform, rules, is_group,
                                       conversation_id, max_chars, temps)
            for n, comps in enumerate(parts, 1):
                # A split item is done only once its last part is out.
                bubbles.append((comps, index if n == len(parts) else index - 1))
        if rules.merge and bubbles:
            texts = [c.text for comps, _ in bubbles for c in comps if isinstance(c, Comp.Plain)]
            rest = [c for comps, _ in bubbles for c in comps if not isinstance(c, Comp.Plain)]
            chain = ([Comp.Plain("\n".join(texts))] if texts else []) + rest
            return [(chain, bubbles[-1][1])]
        if rules.batch:
            packed = []
            for comps, index in bubbles:
                if packed and len(packed[-1][0]) + len(comps) <= rules.batch:
                    packed[-1] = (packed[-1][0] + comps, index)
                else:
                    packed.append((list(comps), index))
            return packed
        return bubbles

    def _item_bubbles(self, item: dict, platform: str, rules: Rules, is_group: bool,
                      conversation_id: str, max_chars: int, temps: list) -> list:
        """One reply item as the messages it takes on this platform."""
        at = self._resolve_at(item.get("mention_user_id"), platform) if is_group else None
        reply_id = self._resolve_reply_id(
            item.get("reply_to_message_id"), platform, conversation_id
        ) if rules.quote else None
        prefix = [Comp.Reply(id=reply_id)] if reply_id else []
        rtype = item.get("type")
        if rtype == "text":
            text = item.get("text") or ""
            # The mention and the escapes count toward the platform's limit.
            reserve = self._mention_len(self._with_mention(at, "", platform, rules))
            kind = rules.escape if rules.escape_counts else ""
            out = []
            for n, chunk in enumerate(split_text(text, max_chars, rules.max_bytes,
                                                 kind, reserve)):
                body = escape(chunk, rules.escape)
                if n == 0:
                    out.append(prefix + self._with_mention(at, body, platform, rules))
                else:
                    out.append([Comp.Plain(body)])
            return out
        if rtype == "image":
            chain = list(prefix)
            if at and rules.mention in ("at", "at_spaced", "lark"):
                chain.append(Comp.At(qq=at, name=at))
            chain.append(self._outbound_image(item["b64"], platform, temps))
            return [chain]
        return []

    @staticmethod
    def _mention_len(comps) -> int:
        """Characters a mention adds in front of a text. An At renders as its
        name or id with at most three more ('<@id>', '@name ')."""
        n = 0
        for comp in comps:
            if isinstance(comp, Comp.Plain):
                n += len(comp.text or "")
            elif isinstance(comp, Comp.At):
                n += len(str(comp.name or comp.qq)) + 3
        return n

    def _with_mention(self, at, body: str, platform: str, rules: Rules) -> list:
        """A text, naming `at` the way this platform renders a mention."""
        mode = rules.mention if at else "none"
        if mode == "at_spaced":
            # The adapter puts its own space after an At.
            return [Comp.At(qq=at, name=at), Comp.Plain(body)]
        if mode == "at":
            # name= matters: several send paths render a mention from At.name.
            return [Comp.At(qq=at, name=at), Comp.Plain(" " + body)]
        if mode == "slack":
            # The Slack adapter drops At; its mrkdwn mention is text.
            return [Comp.Plain(f"<@{at}> {body}")]
        if mode == "kook":
            # An At would go out as a message of its own.
            return [Comp.Plain(f"(met){at}(met) {body}")]
        if mode == "lark":
            # An At would share its line with a Markdown text, which Feishu
            # wants alone in a paragraph.
            return [Comp.Plain(f'<at user_id="{at}"></at> {body}')]
        if mode == "telegram":
            # The adapter writes "@" + At.name, which only a username turns
            # into a mention; a user without one is linked by id instead.
            handle = self._people.handle(platform, at)
            if handle or not at.isdigit():
                handle = handle or at
                return [Comp.At(qq=handle, name=handle), Comp.Plain(body)]
            name = self._people.name(platform, at)
            if name:
                label = escape(name, "telegram")
                return [Comp.Plain(f"[{label}](tg://user?id={at}) {body}")]
            return [Comp.Plain(body)]
        if mode == "name":
            handle = self._people.handle(platform, at)
            if handle:
                return [Comp.At(qq=at, name=handle), Comp.Plain(" " + body)]
        return [Comp.Plain(body)]

    @staticmethod
    def _outbound_image(b64: str, platform: str, temps: list):
        if platform in ("kook", "misskey"):
            # The KOOK client uploads base64 only for JPEG, and Misskey's
            # uploads files alone; a file path takes any format.
            data = base64.b64decode(b64)
            fd, path = tempfile.mkstemp(prefix="persona_", suffix=image_suffix(data))
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            temps.append(path)
            return Comp.Image.fromFileSystem(path)
        return Comp.Image.fromBase64(b64)

    @staticmethod
    def _resolve_at(mention_user_id, platform: str):
        """The raw id in a "<platform>:<raw id>" mention target, or None."""
        if not mention_user_id:
            return None
        target = str(mention_user_id)
        prefix = f"{platform}:"
        if target.startswith(prefix):
            raw = target[len(prefix):]
            return raw or None
        return None

    @staticmethod
    def _resolve_reply_id(reply_to, platform: str, conversation_id: str):
        """The raw message id in a "<platform>:<conversation>:<raw mid>"
        reply_to_message_id of this conversation, or None."""
        if not reply_to:
            return None
        target = str(reply_to)
        prefix = f"{platform}:{conversation_id}:"
        if target.startswith(prefix):
            raw = target[len(prefix):]
            return raw or None
        return None
