# Connector protocol

English | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | [Español](connectors.es.md) | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

A connector joins one chat platform, or a program that covers several, to personagent. It turns each message into a common event, posts the event to `POST /v1/events` and sends the replies in the response back to the chat. Messages the character sends on its own, such as an opening line, are collected from `POST /v1/outbox`.

| Connector | Platforms | Code |
|---|---|---|
| Built in | QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat | `persona_agent/direct/` |
| [AstrBot plugin](../integrations/astrbot/astrbot_plugin_personagent/README.md) | The platforms of AstrBot | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.md) | The platforms of a Satori server, such as Koishi | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.md) | Encrypted Matrix rooms, and WhatsApp, Signal and others through mautrix bridges | `integrations/matrix/` |

## Writing a connector

1. Receive a message. Skip the bot's own messages and events that are not messages.
2. Build the [event](#events-post-v1events) and post it.
3. Send the `replies` in order, each as its own message. When `owned` is true, let no other bot answer.
4. If the platform lets a bot speak first, also run the [outbox](#outbox-post-v1outbox) loop.

The Python helper [`integrations/sdk`](../integrations/sdk/README.md) signs requests, keeps the messages of a chat in order, waits out a restart of personagent and runs the outbox loop; its README contains a complete connector.

A platform built into personagent is one module in `persona_agent/direct/` that implements `Platform` from `base.py`. It is registered in `persona_agent/direct/__init__.py` and described, with its fields and steps for the page, in `persona_agent/connections.py`. `zulip.py` is a compact example.

To try a connector, use the running `personagent up`, or `personagent run` for the character alone, and check `curl http://127.0.0.1:8080/health`. The port is `SERVER_PORT` in `.env`; `up` writes another one there when 8080 is taken.

## Addresses and signature

Post to a loopback address, or to HTTPS with a token; refuse everything else. [Exposing the endpoints](deploy.md#exposing-the-endpoints) covers the server side.

The page and `personagent up` create `CONNECTOR_TOKEN` in `.env`. While it is blank, only programs on the same computer are accepted, without headers. With it, every request carries:

| Header | Value |
|---|---|
| `X-Personagent-Token` | The token |
| `X-Personagent-Timestamp` | Unix seconds, at most five minutes from personagent's clock |
| `X-Personagent-Nonce` | A new random value, at most 128 characters |
| `X-Personagent-Signature` | `sha256=` and the hex HMAC-SHA256 of `timestamp + "." + nonce + "." + body`, keyed with the token |

The signature covers the body bytes exactly as sent. The token is also the key, so keep it out of logs.

personagent stores IDs as `platform:id`, such as `telegram:-1001234`. Send raw IDs; it adds the prefix. Choose one lowercase platform name without `:` and keep it, because memory is filed under it. Only platforms listed in `CONNECTOR_QQ_PLATFORMS` keep bare IDs, which are QQ numbers.

## Events: `POST /v1/events`

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "Climbing",
  "sender_id": "42",
  "sender_name": "Alex",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "Nova, how was your day?"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| Field | Meaning |
|---|---|
| `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at` | Required. `conversation_type` is `group` or `dm`; `sent_at` is in unix seconds |
| `conversation_id` | Required for a group |
| `conversation_name`, `sender_name`, `bot_id` | Names as people see them, and the bot's own ID |
| `conversation_link` | The `https://` address that opens the group, at most 512 characters. The page shows it with the chat, and keeps it while later messages leave it out |
| `parent_id` | The group this conversation is a thread of, as on Discord. The thread keeps its own context and memory, and is answered, held for approval, declined or muted as the group is, unless it is listed itself. Send the group's name as `conversation_name` |
| `thread_name` | The name of the thread, at most 127 characters. The page shows it after the group's name |
| `addressed` | True when the message mentions the bot or replies to it. A mention inside a forwarded message does not count |
| `segments` | The content, in order; see below |
| `connector_id`, `reply_handle` | Strings, needed for the outbox. The first is a fixed ID, different for each connector, at most 128 characters; the second is what you need to reach the chat later, at most 512. Anything else is ignored without an error |
| `capabilities` | `outbox`: polls the outbox. `quote_text`: sends the quoted text. `text_only`: the chat cannot show images |
| `prefiltered` | Default true: everyone you forward is answered, unless `ACCESS_GROUPS` or `ACCESS_DM_USERS` has entries for the platform. False: only those entries are answered. To have new chats ask for approval, add the platform's name to `ACCESS_APPROVAL_PLATFORMS` in `.env` |
| `proactive` | See [Speaking first without the outbox](#speaking-first-without-the-outbox) |

| Segment | Fields |
|---|---|
| `text` | `text` |
| `mention` | `user_id`, `name`. It is the bot when `user_id` equals `bot_id` |
| `image` | `url` or `b64`; `sticker: true` for a sticker sent as an image |
| `emoji` | `name`, `id` of a custom emoji or platform sticker |
| `media` | `kind`: `voice`, `video`, `file`, `photo` or `sticker`; `name` of a file, `transcript` of a voice message, `emoji` of a sticker. For content the character cannot see |
| `forward` | `name` of the original author. The segments after it are forwarded, not the sender's words |
| `reply` | `message_id`, `text`, `sender_id`, `sender_name` of the quoted message |

Describe media with a `media` segment, never with words such as "(voice message)", which would read as typed by the sender.

The response:

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`: personagent took the message, even if it chose to stay quiet and `replies` is empty. False means that the chat is not on its lists or that it cannot answer; another bot may then.
- `mention_user_id`: mention this person. The value is `platform:id`; remove the prefix before you use it.
- `reason: "excuse"` marks a short message sent because the model failed. Send it like any other.
- `handled`: something was delivered. For statistics only.

Rules:

- **Time limit.** The request lasts for the whole turn. Allow at least three times `LLM_TIMEOUT_S`, 360 seconds by default, because a message may first wait for the one before it.
- **Messages in quick succession** become one turn. Only the request of the last message carries the replies; the others return `owned: true` without any.
- **Repeated messages** are not answered again; they return `owned: true` without replies. After a timeout, do not send the message again; when the connection fails, as during a restart, send the same event with the same `message_id` again.
- **Memory commands** during a running turn are answered later through the outbox, or in the response of a waiting request.
- **Old messages.** A group message older than 10 minutes that arrives just after a start is read, not answered.

## Outbox: `POST /v1/outbox`

personagent holds the request until a message is waiting or `wait_s` (at most 30) has passed. The next request carries the results of the previous one.

```json
{"kind": "outbox.pull", "connector_id": "my-bot-1", "wait_s": 25, "max_deliveries": 10,
 "acks": [{"delivery_id": "d_5c1f", "status": "sent", "sent_items": 1}]}
```

```json
{"deliveries": [{
  "delivery_id": "d_9a07",
  "conversation_key": "telegram:-1001234",
  "reply_handle": "-1001234",
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "reason": "proactive",
  "expires_in_s": 300,
  "items": [{"type": "text", "text": "anyone still up?"}]
}], "next_wait_s": 25}
```

`items` has the form of `replies`. `reason` is `proactive`, `follow_up` or `excuse`. A chat can be reached once it has sent a message with a `reply_handle`.

| `status` | Meaning |
|---|---|
| `sent` | Everything was sent |
| `partial` | The first `sent_items` items were sent |
| `failed` | Nothing was sent |
| `expired` | Not started within `expires_in_s` |
| `refused` | The connector no longer serves this chat |
| `unsupported` | The platform does not allow it here; personagent stops trying until the `reply_handle` changes |

- A delivery is handed out once. Never send the same `delivery_id` twice.
- Send the deliveries of one chat in order, then pull again at once. Only acknowledged messages count as said.
- A connector that has not pulled for 90 seconds counts as gone, and nothing is queued for it.
- After `404` with `outbox_disabled`, wait about ten minutes before the next pull.

## Speaking first without the outbox

A scheduler of your own can open a private chat: post a `dm` event with `"proactive": true` and a new `message_id`. The text is a cue for the character, such as "their exam was this morning", at most 500 characters, and is not stored as the person's words. The character may stay quiet. The cue counts toward `PROACTIVE_DM_COOLDOWN_S`. In groups the flag has no effect.

## Errors

An error answers `{"error": "...", "code": "..."}`. The `code` is stable; the sentence may change.

| Status | `code` | Cause |
|---|---|---|
| 400 | `invalid_schema` | A field is missing or wrong, or the body belongs to the other endpoint; `error` names it |
| 400 | `client_disconnected` | The caller closed the connection while sending |
| 403 | `unauthenticated` | No `CONNECTOR_TOKEN` is set, and the caller is on another computer |
| 403 | `non_local_request` | No `CONNECTOR_TOKEN` is set, and the request came through a browser, a proxy or another host name |
| 403 | `invalid_envelope` | Wrong token or signature, a header missing, clocks more than five minutes apart, or a nonce used before |
| 403 | `forbidden` | `/health/details`: the token is missing or wrong |
| 403 | `stale_event` | `sent_at` is more than `CONNECTOR_MAX_EVENT_AGE_S` away, or in milliseconds |
| 404 | `outbox_disabled` | The outbox or the character is turned off |
| 408 | `body_timeout` | The body took more than 30 seconds |
| 413 | `body_too_large` | More than `SERVER_MAX_BODY_BYTES`, usually an image |
| 429 | `capacity_exceeded` | Too many requests at once; wait for `Retry-After` |

## Other endpoints

- `GET /health` answers `{"status": "ok", "agent_enabled": true}`. False means that no model key is set or that replies are turned off. `GET /health/details` is described under [Exposing the endpoints](deploy.md#exposing-the-endpoints).
- `/api/dashboard/` serves the page and `personagent memory` on the same computer. It needs the token in `runtime/dashboard.token` and is not a public interface; its form can change with any version. For scripts, use `personagent memory list --json`.

## Scripts in `tools/`

For people working from a clone. The head of each file explains its use.

| Script | Purpose | Model requests |
|---|---|---|
| `behavior_eval.py` | Measures when the character speaks, how well it keeps its character, learning and memory, on the cases in `tools/evals/`. The suites `persona` and `learning` need a second model as judge (`BENCH_JUDGE_MODEL`) | Many; none with `--suite memory` |
| `import_stickers_folder.py` | Adds a folder of images to the sticker library | One per image; none with `--no-tag` or `--dry-run` |
| `bootstrap_from_history.py` | Collects stickers and message lengths from QQ groups through NapCat | None |
| `sticker_holdout_eval.py` | Checks the choice of stickers against your own labels | Several per image |
| `package_smoke.py`, `welcome_smoke.py`, `window_smoke.py`, `docker_smoke.py` | Try an installed package, the page, the app window and the image from start to finish | None |
| `locale_gaps.py`, `release_notes.py`, `make_app_icon.py`, `make_figures.py` | Missing translations, the notes of a release, the app icon, the poses of the characters | None |
