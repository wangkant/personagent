# astrbot_plugin_personagent

English | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

This plugin connects [AstrBot](https://github.com/AstrBotDevs/AstrBot) to [personagent](https://github.com/wangkant/personagent): it forwards the chats you list to the character and sends the replies back.

You need it only if you already run AstrBot. Platforms added under **Chat apps** on personagent's page are set up without it, or install it by themselves.

## Install

AstrBot must have been started once, and personagent must be installed.

**On the same computer.** Run:

```bash
personagent connect astrbot                 # asks for the folder, the groups and the people
personagent connect astrbot <data folder>   # asks nothing; the lists start empty
```

`<data folder>` is AstrBot's folder `data`. The command copies the plugin, writes the same token on both sides and keeps your lists when you run it again. Run it after each update of personagent. Useful options, each together with the data folder:

| Option | Effect |
|---|---|
| `--qq`, `--no-qq` | Forward QQ through NapCat, or stop |
| `--platform <name> --token <token>` | Also turn on Telegram, Discord, Slack, KOOK, Lark or QQ in AstrBot |
| `--url https://...` | The address of a personagent elsewhere |

**On another computer.** Download `astrbot_plugin_personagent.zip` from the [latest release](https://github.com/wangkant/personagent/releases/latest) and upload it under **Install from File** on AstrBot's plugin page. Then set `personagent_url` and `connector_token`. Update the same way; before AstrBot 4.29, uninstall the old version first and keep its configuration file.

Then restart AstrBot, start personagent (`personagent up` or `personagent run`) and write the character's name in a listed group.

## Settings

| Key | Default | Meaning |
| --- | --- | --- |
| `groups` | `[]` | Groups to forward. While empty, no group is forwarded |
| `dm_users` | `[]` | People whose private messages are forwarded. While empty, none are |
| `personagent_url` | `http://127.0.0.1:8080` | Address of personagent. Loopback, or HTTPS with a token |
| `connector_token` | `""` | The `CONNECTOR_TOKEN` of personagent |
| `timeout_s` | `420` | Seconds to wait for a reply. Keep it above three times personagent's `LLM_TIMEOUT_S` |
| `excluded_platforms` | `["aiocqhttp"]` | Adapters that are never forwarded. `aiocqhttp` is QQ through NapCat |
| `block_default` | `true` | Keeps AstrBot's own model quiet in the character's chats |
| `forward_quoted_text` | `true` | Sends the text and author of a quoted message |
| `quote_max_chars` | `200` | Longest quoted text |
| `max_inline_image_bytes` | `4000000` | Largest image sent along; a larger one is sent as a smaller copy |
| `outbox_enabled` | `true` | Delivers messages the character sends on its own |
| `outbox_wait_s` | `25` | Seconds one request for such messages may wait, at most 30 |
| `connector_id` | `""` | Name of this AstrBot. Blank: generated once and kept. Two AstrBots need two names |

In a chat, `/sid` shows its IDs. In `groups` and `dm_users`, a plain ID applies to every adapter, `telegram:ID` to one adapter, and `telegram:*` forwards all chats of that kind on it. A single `*` forwards everything; personagent's own `ACCESS_GROUPS` and `ACCESS_DM_USERS` then decide.

### Where personagent can run

- **Same computer:** keep the default address.
- **Another computer:** HTTPS and the same token on both sides. Plain HTTP to another host is refused.
- **AstrBot in Docker:** inside the container, `127.0.0.1` is the container. Give it host networking (`network_mode: host`; Docker Desktop 4.34 or later, with host networking enabled) or use an HTTPS address.

## QQ through NapCat

QQ official bots need neither AstrBot nor NapCat. NapCat was discontinued in November 2026 and can no longer be downloaded. For a QQ account run through a copy you already have:

1. Run `personagent connect astrbot <data folder> --qq`. It removes `aiocqhttp` from `excluded_platforms` and sets `CONNECTOR_QQ_PLATFORMS=aiocqhttp` in personagent; keep both, or the memory of the QQ chats is no longer found.
2. Set `QQ_BOT_ID` in personagent's `.env` to the account's number.
3. List the groups in `groups`. If personagent's `ACCESS_GROUPS` lists QQ groups, add them there as well. Private messages are answered only from accounts in `ADMIN_IDS` or `ACCESS_DM_USERS`.
4. For busy groups, raise `platform_settings.rate_limit` in AstrBot or turn it off: by default it delays messages beyond 30 a minute.

[Deploying personagent](https://github.com/wangkant/personagent/blob/main/docs/deploy.md#qq-through-napcat-onebot) has the steps in NapCat and the risk for the account.

## Platforms

The character receives text, mentions, quotes, images, stickers and voice messages as far as the platform delivers them, and replies in the platform's own form. Limits of the platforms and of AstrBot's adapters:

| Adapter | Limits |
| --- | --- |
| `aiocqhttp` | Markdown is shown as typed |
| `qq_official`, `qq_official_webhook` | Groups deliver only messages that mention the bot. Names only where QQ sends them, and no mentions; replies only within 60 minutes, and nothing on its own |
| `telegram` | With BotFather's privacy mode on, groups deliver only commands, mentions and replies. Animated stickers cannot be viewed. A mentioned person is recognised once they have written |
| `discord` | Needs the Message Content intent |
| `slack` | Messages on its own go to the channel, not to a thread |
| `kook` | AstrBot 4.25.5 drops messages that contain only an image, a file, a voice message or a video; 4.30.5 passes them on |
| `lark` | Without the permission to read all group messages, only messages that mention the bot arrive. Names, quotes, forwarded messages and images each need a permission; personagent's page lists them |
| `dingtalk` | Groups deliver only messages that mention the bot. No mentions or quotes in replies |
| `line` | No quoted text, and no mentions in replies. Outgoing images need a public HTTPS `callback_api_base`. Messages on its own count against the push quota |
| `mattermost` | Messages of other bots and webhooks are not forwarded |
| `misskey` | Chats and rooms only; public notes are not forwarded. A new account receives messages only from mutual followers until its privacy settings change |
| `satori` | All channels of a server share one conversation |
| `webchat` | One to one only |
| `wecom` | One to one only, no quotes. Customer service mode cannot send on its own |
| `wecom_ai_bot` | Groups deliver only messages that mention the bot. No mentions, and nothing on its own. Over a long connection, images need a `msg_push_webhook_url`. Set `wecom_ai_bot_name` in AstrBot |
| `weixin_official_account` | One to one only. In passive mode, one reply per message within 5 seconds and no images. Nothing on its own |
| `weixin_oc` | One to one only |

## Troubleshooting

The plugin's lines in AstrBot's log start with `personagent:`.

| Log message | What to do |
| --- | --- |
| `refusing unsafe personagent_url`, `outbox off` | Use loopback, or HTTPS with `connector_token` |
| `agent refused the request (403): invalid request envelope` | Make both tokens equal, set both clocks, and let no proxy change the body |
| `agent refused the request (403): stale or invalid sent_at` | The message is older than personagent's `CONNECTOR_MAX_EVENT_AGE_S`, usually after a long stop |
| `agent refused the request (403): authentication required`, `only local requests accepted` | Set the same token on both sides |
| `agent at capacity (429)` | Raise personagent's `CONNECTOR_MAX_INFLIGHT` |
| `agent rejected the body as too large (413)` | Raise personagent's `SERVER_MAX_BODY_BYTES` |
| `timed out waiting for the agent` | Raise `timeout_s`, or choose a faster model |
| `agent request failed` | personagent is not running, or the address is wrong. It is the base address, without `/v1/events` |
| `outbox: agent has no outbox` | `CONNECTOR_OUTBOX_ENABLED` is off in personagent |
| `outbox: no running platform` | The adapter was turned off or renamed in AstrBot |

If AstrBot's own model answers, personagent was not reached or the chat is not on its lists. If nobody answers, the character chose to stay quiet or the chat waits for approval (`personagent access`). Run `personagent doctor`, then read personagent's log.

The protocol is described in [docs/connectors.md](https://github.com/wangkant/personagent/blob/main/docs/connectors.md).
