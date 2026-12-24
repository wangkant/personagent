# 连接器协议

[English](connectors.md) | 简体中文 | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | [Español](connectors.es.md) | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

连接器将一个聊天平台，或一个覆盖多个平台的程序，接入 personagent。它把每条消息转换为统一格式的事件，发送到 `POST /v1/events`，再将响应中的回复发回聊天。角色主动发送的消息（例如主动开口的第一句话）从 `POST /v1/outbox` 领取。

| 连接器 | 平台 | 代码 |
|---|---|---|
| 内置 | QQ、微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat | `persona_agent/direct/` |
| [AstrBot 插件](../integrations/astrbot/astrbot_plugin_personagent/README.zh-CN.md) | AstrBot 支持的平台 | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.zh-CN.md) | Satori 服务器（例如 Koishi）支持的平台 | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.zh-CN.md) | 加密的 Matrix 房间，以及经 mautrix 桥接的 WhatsApp、Signal 等 | `integrations/matrix/` |

## 编写连接器

1. 接收消息，跳过机器人自己的消息和不属于消息的事件。
2. 构造[事件](#事件post-v1events)并发送。
3. 按顺序发送 `replies`，每项作为一条独立的消息。`owned` 为 true 时，不要让其他机器人作答。
4. 如果平台允许机器人主动发言，还需运行 [outbox](#outboxpost-v1outbox) 循环。

Python 辅助模块 [`integrations/sdk`](../integrations/sdk/README.zh-CN.md) 负责签名请求、保持同一聊天的消息顺序、等待 personagent 重新启动，以及运行 outbox 循环；其 README 包含一个完整的连接器。

personagent 内置的平台各为 `persona_agent/direct/` 中的一个模块，实现 `base.py` 中的 `Platform`。平台在 `persona_agent/direct/__init__.py` 中注册，其字段和页面上的步骤在 `persona_agent/connections.py` 中描述。`zulip.py` 是一个简短的示例。

试用连接器时，可使用正在运行的 `personagent up`，或以 `personagent run` 仅运行角色，并通过 `curl http://127.0.0.1:8080/health` 检查。端口为 `.env` 中的 `SERVER_PORT`；8080 被占用时，`up` 会在其中写入另一个端口。

## 地址与签名

只向本机回环地址发送，或向带令牌的 HTTPS 地址发送；拒绝其他所有地址。服务器一侧的设置见[对外提供接口](deploy.zh-CN.md#对外提供接口)。

页面和 `personagent up` 会在 `.env` 中自动生成 `CONNECTOR_TOKEN`。该项为空时，只接受同一台电脑上的程序，无需请求头。设置后，每个请求须带有：

| 请求头 | 值 |
|---|---|
| `X-Personagent-Token` | 令牌 |
| `X-Personagent-Timestamp` | Unix 秒，与 personagent 的时钟相差不超过五分钟 |
| `X-Personagent-Nonce` | 新的随机值，最多 128 个字符 |
| `X-Personagent-Signature` | `sha256=` 加上 `timestamp + "." + nonce + "." + body` 的十六进制 HMAC-SHA256，以令牌为密钥 |

签名覆盖实际发送的请求体字节。令牌同时也是密钥，请勿写入日志。

personagent 以 `平台:编号` 的形式保存编号，例如 `telegram:-1001234`。请发送原始编号，前缀由 personagent 添加。平台名称使用小写且不含 `:`，选定后请勿更改，因为记忆按该名称归档。只有 `CONNECTOR_QQ_PLATFORMS` 中列出的平台不带前缀，其编号为 QQ 号。

## 事件：`POST /v1/events`

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "攀岩",
  "sender_id": "42",
  "sender_name": "阿杰",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "小夏，今天过得怎么样？"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| 字段 | 含义 |
|---|---|
| `platform`、`conversation_type`、`sender_id`、`message_id`、`sent_at` | 必填。`conversation_type` 为 `group` 或 `dm`；`sent_at` 以 Unix 秒为单位 |
| `conversation_id` | 群聊必填 |
| `conversation_name`、`sender_name`、`bot_id` | 用户看到的名称，以及机器人自身的编号 |
| `conversation_link` | 可打开该群聊的 `https://` 地址，最多 512 个字符。页面会将其与聊天一同显示；后续消息未带此字段时仍保留 |
| `parent_id` | 该聊天为话题串时所属的群聊，例如在 Discord 中。话题串有自己的上下文和记忆；除非已单独列出，否则是否回复、是否需要允许、是否静音均与所属群聊相同。此时 `conversation_name` 应填写所属群聊的名称 |
| `thread_name` | 话题串的名称，最多 127 个字符。页面将其显示在群聊名称之后 |
| `addressed` | 消息提到机器人或回复机器人时为 true。转发消息中的提及不计入 |
| `segments` | 按顺序排列的内容，见下文 |
| `connector_id`、`reply_handle` | 均为字符串，使用 outbox 时需要。前者固定且各连接器互不相同，最多 128 个字符；后者为之后联系该聊天所需的信息，最多 512 个字符。不符合要求的值会被忽略，且不报错 |
| `capabilities` | `outbox`：会轮询 outbox。`quote_text`：会发送被引用的文字。`text_only`：该聊天无法显示图片 |
| `prefiltered` | 默认为 true：转发的所有聊天均可得到回复，除非 `ACCESS_GROUPS` 或 `ACCESS_DM_USERS` 中有该平台的条目。为 false 时，仅回复这些条目。如需审核新的聊天，请在 `.env` 的 `ACCESS_APPROVAL_PLATFORMS` 中加入平台名称 |
| `proactive` | 见[不使用 outbox 主动发言](#不使用-outbox-主动发言) |

| 内容段 | 字段 |
|---|---|
| `text` | `text` |
| `mention` | `user_id`、`name`。`user_id` 等于 `bot_id` 时表示提到机器人 |
| `image` | `url` 或 `b64`；以图片形式发送的表情包加上 `sticker: true` |
| `emoji` | 自定义表情或平台表情的 `name`、`id` |
| `media` | `kind`：`voice`、`video`、`file`、`photo` 或 `sticker`；文件附 `name`，语音附 `transcript`，表情包附 `emoji`。用于角色无法看到的内容 |
| `forward` | 原作者的 `name`。其后的内容段为转发内容，并非发送者所说 |
| `reply` | 被引用消息的 `message_id`、`text`、`sender_id`、`sender_name` |

请使用 `media` 描述媒体，不要写成“（语音消息）”之类的文字，否则会被视为发送者输入的内容。

响应：

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "还行，下了一下午雨", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`：personagent 已接手该消息，即使它选择不发言、`replies` 为空。为 false 时，表示该聊天不在其名单中，或它无法作答，此时可由其他机器人回复。
- `mention_user_id`：提及此人。其值为 `平台:编号`，使用前请去掉前缀。
- `reason: "excuse"` 表示因模型出错而发送的简短消息，照常发送即可。
- `handled`：已送出内容，仅用于统计。

规则：

- **时限。** 请求持续到整轮处理结束。请至少留出 `LLM_TIMEOUT_S` 的三倍，默认为 360 秒，因为消息可能需要先等待前一条处理完毕。
- **连续发送的消息**合并为一轮。只有最后一条消息的请求带有回复，其余请求返回 `owned: true`，不含回复。
- **重复的消息**不会再次得到回复，返回 `owned: true`，不含回复。超时后请勿重新发送该消息；连接失败时（例如正在重新启动），请以相同的 `message_id` 重新发送同一事件。
- **记忆命令**如在一轮处理期间到达，稍后通过 outbox 回答，或在另一个等待中的请求的响应中回答。
- **较早的消息。** 启动后不久到达、且已超过 10 分钟的群消息只读取，不回复。

## Outbox：`POST /v1/outbox`

personagent 会保持该请求，直到有消息等待发送，或已超过 `wait_s`（最多 30）秒。下一次请求附带上一次的发送结果。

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
  "items": [{"type": "text", "text": "还有人没睡吗？"}]
}], "next_wait_s": 25}
```

`items` 的格式与 `replies` 相同。`reason` 为 `proactive`、`follow_up` 或 `excuse`。某个聊天发送过带有 `reply_handle` 的消息之后，才能联系到该聊天。

| `status` | 含义 |
|---|---|
| `sent` | 已全部发送 |
| `partial` | 已发送前 `sent_items` 项 |
| `failed` | 未发送任何内容 |
| `expired` | 未在 `expires_in_s` 内开始发送 |
| `refused` | 连接器不再为该聊天服务 |
| `unsupported` | 平台不允许在此主动发送；`reply_handle` 改变之前，personagent 不再尝试 |

- 每条消息只交付一次。同一个 `delivery_id` 切勿发送两次。
- 按顺序发送同一聊天的消息，然后立即再次请求。只有已确认的消息才会记为已发送。
- 超过 90 秒未请求的连接器视为已断开，不再为其保留消息。
- 收到 `404` 和 `outbox_disabled` 后，请等待约十分钟再请求。

## 不使用 outbox 主动发言

你自己的定时程序可以在私聊中先开口：发送一个 `dm` 事件，带上 `"proactive": true` 和新的 `message_id`。其中的文字是给角色的提示，例如“他今天上午考试”，最多 500 个字符，不会作为对方说过的话保存。角色可以选择不发言。该提示计入 `PROACTIVE_DM_COOLDOWN_S`。此标记在群聊中无效。

## 错误

出错时返回 `{"error": "...", "code": "..."}`。`code` 保持不变，说明文字可能调整。

| 状态码 | `code` | 原因 |
|---|---|---|
| 400 | `invalid_schema` | 字段缺失或有误，或请求体属于另一个接口；`error` 会指明字段 |
| 400 | `client_disconnected` | 调用方在发送过程中断开连接 |
| 403 | `unauthenticated` | 未设置 `CONNECTOR_TOKEN`，且调用方位于另一台电脑 |
| 403 | `non_local_request` | 未设置 `CONNECTOR_TOKEN`，且请求来自浏览器、代理或其他主机名 |
| 403 | `invalid_envelope` | 令牌或签名有误、缺少请求头、时钟相差超过五分钟，或 nonce 已使用过 |
| 403 | `forbidden` | `/health/details`：缺少令牌或令牌有误 |
| 403 | `stale_event` | `sent_at` 相差超过 `CONNECTOR_MAX_EVENT_AGE_S`，或以毫秒为单位 |
| 404 | `outbox_disabled` | outbox 或角色已关闭 |
| 408 | `body_timeout` | 请求体的接收超过 30 秒 |
| 413 | `body_too_large` | 超过 `SERVER_MAX_BODY_BYTES`，通常是因为图片 |
| 429 | `capacity_exceeded` | 同时发送的请求过多，请按 `Retry-After` 等待 |

## 其他接口

- `GET /health` 返回 `{"status": "ok", "agent_enabled": true}`。为 false 时，表示未设置模型密钥，或回复已关闭。`GET /health/details` 见[对外提供接口](deploy.zh-CN.md#对外提供接口)。
- `/api/dashboard/` 供同一台电脑上的页面和 `personagent memory` 使用。它需要 `runtime/dashboard.token` 中的令牌，不是公开接口，格式可能随版本变化。编写脚本时，请使用 `personagent memory list --json`。

## `tools/` 中的脚本

适用于克隆仓库进行开发的用户，用法见各文件开头的说明。

| 脚本 | 用途 | 模型请求 |
|---|---|---|
| `behavior_eval.py` | 使用 `tools/evals/` 中的用例，衡量角色何时发言、能否保持人设，以及学习和记忆的效果。`persona` 和 `learning` 两组需要另一个模型担任评审（`BENCH_JUDGE_MODEL`） | 较多；使用 `--suite memory` 时没有 |
| `import_stickers_folder.py` | 将一个文件夹中的图片加入表情包库 | 每张图片一次；使用 `--no-tag` 或 `--dry-run` 时没有 |
| `bootstrap_from_history.py` | 通过 NapCat 从 QQ 群收集表情包和消息长度 | 无 |
| `sticker_holdout_eval.py` | 以你自己的标注检验表情包的选取 | 每张图片数次 |
| `package_smoke.py`、`welcome_smoke.py`、`window_smoke.py`、`docker_smoke.py` | 完整试用已安装的软件包、页面、应用窗口和镜像 | 无 |
| `locale_gaps.py`、`release_notes.py`、`make_app_icon.py`、`make_figures.py` | 缺失的翻译、版本的更新说明、应用图标、角色的各个姿态 | 无 |
