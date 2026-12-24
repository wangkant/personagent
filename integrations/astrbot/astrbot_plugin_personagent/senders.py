"""Sends that go out through a platform's own client.

On two platforms AstrBot's adapter loses something a person in the chat would
miss. Slack answers land outside the thread they belong to, and arrive as
blocks without the text a notification shows. Misskey chat messages start
with the reader's own "@name", a room gets no picture, and a refused message
is reported as sent.
"""
from __future__ import annotations

import base64
import copy
import functools
import os

import astrbot.api.message_components as Comp

from .platforms import image_suffix


def sender_for(platform: str, client, session_id: str, thread=None):
    """An async function that sends one chain to the session, or None where
    AstrBot's adapter does it."""
    if platform == "slack":
        return functools.partial(_slack, client, session_id, thread)
    if platform == "misskey":
        return functools.partial(_misskey, client, session_id)
    return None


def patient(client):
    """A copy of Slack's client that waits out a 429 instead of losing the
    message. A copy, since the adapter reads arriving messages one by one
    through its own: a lookup that waits there holds all of them back."""
    from slack_sdk.http_retry.builtin_async_handlers import AsyncRateLimitErrorRetryHandler

    client = copy.copy(client)
    client.retry_handlers = [*client.retry_handlers,
                             AsyncRateLimitErrorRetryHandler(max_retry_count=2)]
    return client


async def _slack(client, channel: str, thread, chain: list) -> None:
    client = patient(client)
    for comp in chain:
        if isinstance(comp, Comp.Image):
            if channel.startswith(("U", "W")):
                # A file goes to a conversation, not to a person.
                channel = (await client.conversations_open(users=channel))["channel"]["id"]
            data = base64.b64decode(await comp.convert_to_base64())
            await client.files_upload_v2(channel=channel, thread_ts=thread, file=data,
                                         filename="image" + image_suffix(data))
        else:
            await client.chat_postMessage(channel=channel, thread_ts=thread, text=comp.text)


async def _misskey(api, session_id: str, chain: list) -> None:
    kind, _, target = session_id.partition("%")
    send, place = ((api.send_room_message, {"toRoomId": target}) if kind == "room"
                   else (api.send_message, {"toUserId": target}))
    text = ""
    for comp in chain:
        if isinstance(comp, Comp.Image):
            uploaded = await api.upload_file(comp.path, os.path.basename(comp.path))
            await send({**place, "fileId": uploaded["id"]})
        else:
            text += f"@{comp.name}" if isinstance(comp, Comp.At) else comp.text
    if text:
        await send({**place, "text": text})
