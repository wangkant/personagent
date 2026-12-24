# astrbot_plugin_personagent

[English](README.md) | 简体中文 | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

本插件将 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 连接到 [personagent](https://github.com/wangkant/personagent)：把你列出的聊天转发给角色，并将回复发回。

只有已在运行 AstrBot 时才需要本插件。在 personagent 页面的「聊天平台」中添加的平台，要么不需要本插件，要么会自动安装。

## 安装

AstrBot 须至少启动过一次，且已安装 personagent。

**在同一台电脑上。** 运行：

```bash
personagent connect astrbot                # 询问文件夹、群聊和用户
personagent connect astrbot <数据文件夹>   # 不询问，直接安装，名单初始为空
```

`<数据文件夹>` 为 AstrBot 的 `data` 文件夹。该命令会复制插件，在两边写入相同的令牌；再次运行时保留已有名单。每次更新 personagent 后请重新运行。常用选项均须与数据文件夹一同使用：

| 选项 | 作用 |
|---|---|
| `--qq`、`--no-qq` | 转发经 NapCat 接入的 QQ，或停止转发 |
| `--platform <名称> --token <令牌>` | 同时在 AstrBot 中开启 Telegram、Discord、Slack、KOOK、Lark 或 QQ |
| `--url https://...` | 位于其他位置的 personagent 的地址 |

**在另一台电脑上。** 从[最新版本](https://github.com/wangkant/personagent/releases/latest)下载 `astrbot_plugin_personagent.zip`，在 AstrBot 插件页的**从文件安装**中上传，然后设置 `personagent_url` 和 `connector_token`。更新方式相同；AstrBot 4.29 之前的版本须先卸载旧版插件，并保留其配置文件。

随后重新启动 AstrBot，启动 personagent（`personagent up` 或 `personagent run`），并在已列出的群中发送包含角色名字的消息。

## 设置

| 键 | 默认值 | 含义 |
| --- | --- | --- |
| `groups` | `[]` | 要转发的群聊。为空时不转发任何群聊 |
| `dm_users` | `[]` | 私聊消息会被转发的用户。为空时不转发私聊 |
| `personagent_url` | `http://127.0.0.1:8080` | personagent 的地址。须为本机回环地址，或带令牌的 HTTPS 地址 |
| `connector_token` | `""` | personagent 的 `CONNECTOR_TOKEN` |
| `timeout_s` | `420` | 等待回复的秒数。须大于 personagent 的 `LLM_TIMEOUT_S` 的三倍 |
| `excluded_platforms` | `["aiocqhttp"]` | 从不转发的适配器。`aiocqhttp` 为经 NapCat 接入的 QQ |
| `block_default` | `true` | 在角色负责的聊天中，AstrBot 自带的模型不作答 |
| `forward_quoted_text` | `true` | 发送被引用消息的文字和作者 |
| `quote_max_chars` | `200` | 被引用文字的最大长度 |
| `max_inline_image_bytes` | `4000000` | 随消息发送的图片的最大大小；超过时发送缩小的副本 |
| `outbox_enabled` | `true` | 送出角色主动发送的消息 |
| `outbox_wait_s` | `25` | 每次领取此类消息时最多等待的秒数，上限为 30 |
| `connector_id` | `""` | 该 AstrBot 的名称。留空则自动生成并保持不变。两个 AstrBot 须使用不同的名称 |

在聊天中发送 `/sid` 可查看编号。在 `groups` 和 `dm_users` 中，单独的编号适用于所有适配器，`telegram:编号` 仅适用于一个适配器，`telegram:*` 转发该适配器上的所有同类聊天。单独的 `*` 转发全部聊天，此时由 personagent 自身的 `ACCESS_GROUPS` 和 `ACCESS_DM_USERS` 决定。

### personagent 可以运行在哪里

- **同一台电脑：** 保持默认地址。
- **另一台电脑：** 使用 HTTPS，并在两边设置相同的令牌。插件拒绝以未加密的 HTTP 访问其他主机。
- **AstrBot 位于 Docker 中：** 在容器内，`127.0.0.1` 指容器自身。请为其启用主机网络（`network_mode: host`；Docker Desktop 须为 4.34 或更高版本，并开启主机网络），或使用 HTTPS 地址。

## 经 NapCat 接入 QQ

QQ 官方机器人既不需要 AstrBot，也不需要 NapCat。NapCat 已于 2026 年 11 月停止维护，无法再下载。使用经已安装的 NapCat 运行的 QQ 账号时：

1. 运行 `personagent connect astrbot <数据文件夹> --qq`。它会从 `excluded_platforms` 中移除 `aiocqhttp`，并在 personagent 中设置 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`；请保留这两项，否则将找不到原有 QQ 聊天的记忆。
2. 在 personagent 的 `.env` 中将 `QQ_BOT_ID` 设为该账号的 QQ 号。
3. 在 `groups` 中列出群聊。如果 personagent 的 `ACCESS_GROUPS` 中列有 QQ 群，也须在其中加入。私聊仅回复 `ADMIN_IDS` 或 `ACCESS_DM_USERS` 中的账号。
4. 群内消息较多时，请在 AstrBot 中调高或关闭 `platform_settings.rate_limit`：默认每分钟超过 30 条的消息会延迟处理。

NapCat 中的步骤和账号风险见[部署 personagent](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md#经-napcatonebot接入-qq)。

## 平台

在平台能够提供的范围内，角色会收到文字、提及、引用、图片、表情包和语音，并以平台自身的形式回复。平台和 AstrBot 适配器的限制如下：

| 适配器 | 限制 |
| --- | --- |
| `aiocqhttp` | Markdown 按原样显示 |
| `qq_official`、`qq_official_webhook` | 群聊仅提供提到机器人的消息。仅在 QQ 提供时才有名称，没有提及；只能在 60 分钟内回复，且不能主动发送 |
| `telegram` | BotFather 的隐私模式开启时，群聊仅提供命令、提及和回复。无法查看动态表情包。被提及的人在发过言之后才能识别 |
| `discord` | 需要 Message Content intent |
| `slack` | 主动发送的消息出现在频道中，而非消息列内 |
| `kook` | AstrBot 4.25.5 会丢弃仅含图片、文件、语音或视频的消息，4.30.5 会将其转交 |
| `lark` | 没有读取全部群消息的权限时，仅收到提到机器人的消息。名称、引用、转发消息和图片各需一项权限，见 personagent 的页面 |
| `dingtalk` | 群聊仅提供提到机器人的消息。回复中没有提及和引用 |
| `line` | 没有被引用的文字，回复中没有提及。发送图片需要公网 HTTPS 的 `callback_api_base`。主动发送的消息计入推送限额 |
| `mattermost` | 不转发其他机器人和 Webhook 的消息 |
| `misskey` | 仅限聊天和房间，不转发公开帖子。新账号在更改隐私设置之前，只能收到互相关注者的消息 |
| `satori` | 同一服务器的所有频道共用一个对话 |
| `webchat` | 仅限一对一 |
| `wecom` | 仅限一对一，没有引用。客服模式不能主动发送 |
| `wecom_ai_bot` | 群聊仅提供提到机器人的消息。没有提及，也不能主动发送。使用长连接时，发送图片需要 `msg_push_webhook_url`。请在 AstrBot 中设置 `wecom_ai_bot_name` |
| `weixin_official_account` | 仅限一对一。被动模式下，每条消息只能在 5 秒内回复一次，且不能发送图片。不能主动发送 |
| `weixin_oc` | 仅限一对一 |

## 问题排查

插件在 AstrBot 日志中的内容均以 `personagent:` 开头。

| 日志 | 处理方法 |
| --- | --- |
| `refusing unsafe personagent_url`、`outbox off` | 使用本机回环地址，或带 `connector_token` 的 HTTPS 地址 |
| `agent refused the request (403): invalid request envelope` | 使两边的令牌一致，校准两边的时钟，并确保代理不改动请求体 |
| `agent refused the request (403): stale or invalid sent_at` | 消息早于 personagent 的 `CONNECTOR_MAX_EVENT_AGE_S`，通常出现在长时间停机之后 |
| `agent refused the request (403): authentication required`、`only local requests accepted` | 在两边设置相同的令牌 |
| `agent at capacity (429)` | 调高 personagent 的 `CONNECTOR_MAX_INFLIGHT` |
| `agent rejected the body as too large (413)` | 调高 personagent 的 `SERVER_MAX_BODY_BYTES` |
| `timed out waiting for the agent` | 调高 `timeout_s`，或选择更快的模型 |
| `agent request failed` | personagent 未运行，或地址有误。应填写基础地址，不含 `/v1/events` |
| `outbox: agent has no outbox` | personagent 中的 `CONNECTOR_OUTBOX_ENABLED` 已关闭 |
| `outbox: no running platform` | 该适配器在 AstrBot 中已关闭或改名 |

如果作答的是 AstrBot 自带的模型，说明未能连接 personagent，或该聊天不在其名单中。如果没有任何回复，说明角色选择不发言，或该聊天正在等待你允许（`personagent access`）。请运行 `personagent doctor`，再查看 personagent 的日志。

协议说明见 [docs/connectors.md](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-CN.md)。
