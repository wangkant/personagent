# Satori connector

English | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

This connector links [personagent](https://github.com/wangkant/personagent)
to a [Satori](https://satori.chat) server. Satori is a cross-platform chat
protocol. A server such as [Koishi](https://koishi.chat) (with its
`server-satori` plugin) or LuckyLilliaBot logs in to the chat platforms, and
a client like this one receives every message from every login over one
websocket. One connector process therefore puts the character on every
platform the server has an adapter for.

Satori and Koishi are third-party software. personagent does not need them
for QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK or
Stoat, which it connects itself, or for the platforms its page sets
up through AstrBot. Use this connector when you already run Koishi, or when
you want a platform that only Koishi reaches. **Chat apps > Satori** on the
page also connects such a server, but all channels of one server then share
one conversation; this connector keeps them apart and lets you choose which
chats are forwarded.

The connector forwards each allowed message to personagent's
`POST /v1/events` as a neutral event ([docs/connectors.md](../../docs/connectors.md))
and sends the replies back through Satori. It also pulls personagent's outbox,
so scheduled openers, follow-up questions and excuses reach the chat.

[satori-python](https://github.com/RF-Tar-Railt/satori-python) handles the
Satori side: the websocket, the login list and the HTTP API. This connector
maps between Satori and personagent's event format, and uses
[`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py)
for signing and the outbox loop.

## Setup, with Koishi

1. **Koishi.** Install Koishi with the desktop launcher or
   `npm init koishi@latest`. In its console, add and configure an adapter
   for your platform, such as `adapter-telegram` or `adapter-discord`, and
   make sure the bot is online. Enable the `server` and `server-satori`
   plugins. Koishi then serves Satori at `http://127.0.0.1:5140/satori`.
   Give `server-satori` a `token` if anything other than this machine can
   reach that port.

   Koishi keeps running its other plugins. If one of them also answers
   messages, such as a chat model or a reply plugin, it will answer
   alongside the character, and the connector cannot silence it. Disable that
   plugin, or scope it away from the conversations you forward.

2. **personagent.** Run it with `personagent up`; see the
   [deployment guide](../../docs/deploy.md). If
   the connector and personagent are on different hosts, set
   `CONNECTOR_TOKEN` in personagent's `.env` and put personagent behind HTTPS.
   Set the token before you add any proxy or tunnel, even on a single host.

3. **The connector.** The connector is a script in this repository, so it
   needs a copy of the repository (a clone, or the ZIP from GitHub) and a
   Python environment of its own, because `satori-python` is not one of
   personagent's dependencies. In a clone that already has personagent's
   `.venv`, install into that environment:

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   If you installed personagent from PyPI with pip, or run it with uvx,
   create a separate venv next to the copy:

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   On Windows the interpreter is `.venv\Scripts\python.exe` or
   `connector-venv\Scripts\python.exe`. Next, copy the settings file:

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   In `integrations/satori/.env`, set the Satori server's URL and token, the
   agent's base URL and `CONNECTOR_TOKEN`, and the conversations to forward
   (see [Allow lists](#allow-lists)). Then start the connector with the same
   interpreter:

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` reads a different settings file. Any setting can also be
   given as an environment variable, which takes precedence over the file.

4. **Check that it works.** For each bot the server holds, the log shows a
   line such as `Satori login telegram:7000 is ONLINE`. Mention the bot in a
   forwarded group. personagent's log shows the turn, and the reply appears in
   the chat. If nothing happens, set `SATORI_LOG_LEVEL=DEBUG`.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | The Satori server. A trailing `/v1` is optional. LuckyLilliaBot's default is `http://127.0.0.1:5600`. |
| `SATORI_TOKEN` | | The server's token (in Koishi, the `token` of `server-satori`). |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | personagent's base URL. `/v1/events` and `/v1/outbox` are appended. |
| `CONNECTOR_TOKEN` | | personagent's `CONNECTOR_TOKEN`. |
| `SATORI_GROUPS` | | Groups to forward, as channel or guild IDs, optionally `platform:id`. Empty forwards none, `*` forwards all. |
| `SATORI_DM_USERS` | | People whose private messages are forwarded, as user IDs, optionally `platform:id`. Empty forwards none, `*` forwards all. |
| `SATORI_PLATFORMS` | all | Limits the connector to these Satori platforms. |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | Renames platforms as personagent sees them: `satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | Pull personagent's outbox. |
| `SATORI_CONNECTOR_ID` | from `SATORI_URL` | This connector's ID at personagent. Keep it stable. |
| `SATORI_TIMEOUT_S` | `420` | How long one turn may take. Keep it above 3 × personagent's `LLM_TIMEOUT_S`. |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | Download public image URLs in the connector instead of passing the URL to personagent. |
| `SATORI_LOG_LEVEL` | `INFO` | |

`PERSONAGENT_URL` must be a loopback address, or HTTPS with `CONNECTOR_TOKEN`
set. Otherwise the connector refuses to start. If `SATORI_TOKEN` would be
sent over plain `http` to another host, the connector logs a warning.

## Allow lists

The connector denies by default. With empty lists it forwards nothing.

- A group is a Satori channel. It is forwarded when its channel ID or its
  guild ID is in `SATORI_GROUPS`. On Discord or KOOK, one guild ID therefore
  admits every channel in that guild, and each channel is still a separate
  conversation.
- A private message is forwarded when the sender's user ID is in `SATORI_DM_USERS`.
- An entry can name its platform, as in `telegram:-1001234` or
  `discord:4242`, and then matches only on that platform. A bare entry
  matches on every platform.
- `*` forwards every group (or every private chat) and marks the event
  `prefiltered: false`. personagent's own `ACCESS_GROUPS` and
  `ACCESS_DM_USERS` then decide, and a platform with no entries there is
  refused.

Koishi's `inspect` plugin prints the platform, channel, guild and user IDs
of a message.

## Platform names and QQ

personagent stores IDs as `<platform>:<id>`, where the platform is the
Satori login's platform (`telegram`, `discord`, `onebot` and so on). The log
line from step 4 shows it. Two cases are special:

- **QQ through OneBot** (Koishi's `adapter-onebot`, with NapCat or
  LuckyLilliaBot behind it) uses QQ numbers as IDs. To keep what personagent
  learned on an existing QQ deployment, add the platform to personagent's
  `CONNECTOR_QQ_PLATFORMS` (`CONNECTOR_QQ_PLATFORMS=onebot`). Its IDs are
  then stored bare, like QQ numbers from NapCat, and the QQ entries of
  `ACCESS_GROUPS` and `ACCESS_DM_USERS` apply to them. Do this only for a
  platform whose IDs really are QQ numbers. LuckyLilliaBot's own Satori
  server calls the platform `ntqq`, and its IDs are QQ numbers too.
- **The official QQ bot API** (Koishi's `adapter-qq`) calls its platform
  `qq`, but its IDs are openids, not QQ numbers. The connector renames the
  platform to `qqbot`. `SATORI_PLATFORM_NAMES` overrides the rename. Through
  Koishi it answers in groups only: `server-satori` sends the answer to a
  private chat to the groups' endpoint, and QQ refuses it. personagent can
  also connect official QQ bots itself, without Koishi.

## What works

| Feature | Status |
|---|---|
| Group and private chats | Yes. A private chat is a `DIRECT` channel, or a message without a guild. A Telegram topic belongs to its group's conversation, and answers reach it as replies to the message. |
| Addressed detection (`addressed`) | An `<at>` of the bot (by ID, or by the bot's name when the server gives no ID), and a reply to one of the bot's messages. `@all` counts as text, not a mention. |
| Quoted messages | The quoted text, sender and ID, taken from a `<quote>` element or from `message.quote`. A quote that gives only an ID is looked up on the server. |
| Forwarded messages | Marked as someone else's words, with the name the server gives. A chat history the server did not fetch is only reported as one. |
| Images in | `data:` and `internal:` images, and images on the Satori server, are inlined. Public URLs are passed on for personagent to fetch. An image from a private network, or one that cannot be downloaded, is sent as a `photo` media segment, without its URL. At most 4 downloads and 4 MB of inlined images per message. |
| Stickers and emoji | A sticker whose picture the server sends arrives as an image marked as a sticker. `<emoji>` and QQ `<face>` arrive as emoji, and the character knows it cannot see them. |
| Voice, video, files | Sent as `media` segments (`voice`, `video`, and `file` with its name); personagent decides how the character is told. |
| Replies | Text, and images as `data:` URIs, each sent as a separate message with a short gap. In groups, a mention personagent asks for becomes an `<at>`. A text over 1950 characters is split, because Discord takes no more than 2000. |
| Passive-reply platforms | Replies carry the event's `referrer`. Koishi's adapter for the official QQ bot API does not read it, so for that adapter the connector names the message it answers in a `<passive>` element. QQ allows little else. |
| Outbox | Scheduled openers, follow-ups and excuses go to the channel through the login that received the conversation. The connector signs each reply handle with a key derived from `SATORI_TOKEN` and `CONNECTOR_TOKEN`, and sends only to handles it signed. After you change either token, a conversation becomes reachable again once it has sent a message. An agent with `CONNECTOR_OUTBOX_ENABLED=false` answers 404, and the connector retries every 10 minutes. |
| Typing indicator | No. Satori has no typing API. |
| Not forwarded | Messages of other bots, edits and deletions, and messages sent while the connection to the server was down, which Koishi does not send again. The connector keeps trying to reconnect. |
| `owned` | Honoured: the connector sends nothing else. It cannot stop other Koishi plugins (see step 1). |

Platform rules still apply. The official QQ bot API, for example, strictly
limits the messages a bot may send unprompted, so outbox deliveries there
may come back `failed`.

## Tests

`tests/test_satori_connector.py` runs without satori-python and without a
network. It fakes the element objects, the account and personagent.
