# 部署 personagent

[English](deploy.md) | 简体中文 | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | [Español](deploy.es.md) | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

本页说明如何在没有窗口的环境中运行 personagent，包括服务器、NAS 和 Docker，并列出全部设置。安装和日常使用见[使用指南](guide.zh-CN.md)。

## 启动方式

| 命令 | 运行的内容 |
|---|---|
| `personagent` | 在应用窗口或浏览器中打开页面，同时运行角色和已连接的平台，关闭后停止 |
| `personagent start --no-browser` | 同上，但不打开任何窗口，只打印页面链接 |
| `personagent up` | 运行角色和已连接的平台，不提供页面。设置了 `PAGE_HOST`、`PAGE_PORT` 或 `PAGE_PASSWORD`，或加上 `--page` 时，同时提供页面 |
| `personagent run` | 仅运行角色。你自行运行的[连接器](connectors.zh-CN.md)可配合此命令或 `up` 使用 |
| `personagent doctor` | 检查设置、页面、模型和其他服务 |

- **personagent 文件夹。** 所有内容保存在同一个文件夹中，默认为 `~/personagent`，在 Docker 中为 `/data`：设置（`.env`）、角色、`platforms/`（登录信息）和 `runtime/`（记忆与日志）。`--home DIR` 或 `AGENT_HOME` 可指定其他文件夹；每个角色应使用各自的文件夹。该文件夹须可写，且同一时间只能由一个 personagent 使用。
- **日志。** personagent 文件夹下的 `runtime/desktop/` 包含 `agent.log`、`direct.log`（personagent 直接连接的平台）、`astrbot.log`（其他平台）和 `service.log`。
- **设置。** 页面和终端命令会写入 `.env`，手动修改后需重新启动才能生效。`PAGE_` 开头的设置以及 `personagent run` 以环境变量为准；通过页面、`personagent up` 或 Docker 启动的角色，凡 `.env` 中已有的设置（包括留空的）均以 `.env` 为准。保存的其他内容见 [personagent 文件夹中的文件](#personagent-文件夹中的文件)。

## 在服务器、NAS 或 Docker 中运行

### 从零部署到服务器

1. [安装 personagent](guide.zh-CN.md#安装与首次打开)。一行安装命令可在 SSH 中使用。安装后请打开新的终端，或重新登录。
2. 设置页面密码。密码需输入两次，输入时不显示，仅保存其哈希值：

   ```
   personagent page password
   ```

   `personagent page password --random` 会生成一个密码，并只显示一次。
3. 允许其他设备访问页面。在 personagent 文件夹的 `.env` 中加入：

   ```
   PAGE_HOST=0.0.0.0
   ```

4. 运行 `personagent up`。它会打印供其他设备使用的地址，未设置 `PAGE_PORT` 时端口为 8090。
5. 在另一台设备上打开该地址并登录，选择角色，连接模型，然后连接平台。二维码显示在页面上。
6. 按 Ctrl+C 停止，然后运行 `personagent service install`。服务会立即启动，并在每次重启后自动运行，见[保持运行](#保持运行)。

也可以在终端中连接平台，例如 `personagent connect telegram`；QQ 和微信会在终端中显示二维码。不带名称的 `personagent connect` 会列出所有平台。如 personagent 已在运行，连接后请重新启动；以服务运行时，执行 `personagent service restart`。没有浏览器时，`personagent init --terminal` 会在终端中询问模型和角色。在脚本中可使用：

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

可用的值见 `personagent init --help` 和 `personagent connect --help`。

### 从其他设备访问页面

| 设置 | 含义 |
|---|---|
| `PAGE_HOST` | 页面监听的地址。留空：仅限本机。`0.0.0.0` 或 `::`：所有网络。填写本机的某个地址：该网络和本机 |
| `PAGE_PORT` | 留空：仅限本机时使用空闲端口，允许其他设备访问时使用 8090 |
| `PAGE_PASSWORD` | 至少 12 个字符，其中至少 5 个互不相同。`personagent page password` 仅保存哈希值 |
| `PAGE_ALLOWED_HOSTS` | 可用于访问页面的主机名，例如 `nas.local`，以逗号分隔。数字地址和本机名称始终可用 |

- 在本机上，也可以不修改文件，直接使用「设置 > 访问权限 > 其他设备」：设置密码后，页面立即对其他设备开放，并显示访问地址和已登录的设备。
- 没有密码或密码强度不足时，页面不会对其他设备开放，`personagent doctor` 会给出提示。
- 登录有效期为 7 天；「退出登录」、修改密码或重新启动后失效。同一地址在 15 分钟内输错 5 次密码，将被拒绝 15 分钟。
- 在本机上，通过带令牌的链接打开页面无需密码。
- 打开文件夹、桌面图标、随 Windows 启动、退出和更新均作用于运行 personagent 的电脑，在其他设备上不可用。备份、恢复和「全部删除」可以使用，文件保存在那台电脑上。恢复时沿用那台电脑当前的访问设置和密码，不采用备份中的。

### 安全地访问页面

页面使用未加密的 HTTP，在不受你控制的网络中，密码可能在传输途中被读取。请使用以下方式之一：

- **SSH 隧道。** `PAGE_HOST` 留空，设置 `PAGE_PORT=8090`，然后运行 `personagent up`。在你自己的电脑上运行：

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  然后打开 `personagent up` 打印的链接；`personagent start --no-browser` 可重新打印该链接。此方式无需密码。
- **Tailscale、ZeroTier 或其他 VPN。** 设置 `PAGE_HOST=0.0.0.0` 和密码，并将服务器在该网络中的名称加入 `PAGE_ALLOWED_HOSTS`。
- **启用 HTTPS 的反向代理。** 设置 `PAGE_HOST=127.0.0.1`、`PAGE_PORT=8090` 和密码，并将对外的域名加入 `PAGE_ALLOWED_HOSTS`。Caddy：

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx 须转发主机名和协议：

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  代理位于同一台电脑时，按访问者分别计算输错次数。personagent 在 Docker 中运行，或代理位于另一台电脑时，所有访问者视为同一个地址，会一同被拒绝。

### 保持运行

```
personagent service install     # 安装并启动；加上 --dry-run 只打印步骤
personagent service status
personagent service restart
personagent service remove
```

在 Linux 和 macOS 上，该服务为当前 personagent 文件夹运行 `personagent up`。安装前请先完成设置，或设置页面密码，并退出 personagent。如需在服务运行期间使用页面，请在 `.env` 中设置 `PAGE_PORT=8090`，此后 `personagent` 会打开该页面。

| 系统 | 安装的内容 |
|---|---|
| Linux | systemd 用户单元 `~/.config/systemd/user/personagent.service`，失败后自动重新启动。如需在未登录时运行，须开启 lingering；`install` 无权开启时，会打印需要执行的 `sudo` 命令 |
| macOS | LaunchAgent `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`，在你登录期间运行 |
| Windows | 登录 Windows 后，personagent 自动启动。在「设置 > 通用」中开启「后台运行」时，只显示通知区域图标，否则打开窗口。不支持 `restart` |

在 Linux 和 macOS 上，服务沿用安装时所在终端的 `PATH`。通过 `uvx` 运行的副本是临时的，不能安装为服务。

### Docker

使用仓库中的 [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml)：

```
docker compose up -d
docker compose logs personagent      # 显示自动生成的页面密码
```

不使用 Compose：

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

打开 `http://<服务器>:8090/`，使用日志中的密码登录。镜像支持 amd64 和 arm64，以用户 1000 运行，personagent 文件夹为 `/data`；使用绑定挂载时，该目录须允许此用户写入。

- **密码。** 首次启动时生成一个密码，并只打印一次。如需自行指定，请在环境变量中设置 `PAGE_PASSWORD`，或运行 `docker compose exec personagent personagent page password`；不使用 Compose 时，为 `docker exec -it personagent personagent page password`。
- **时区。** 容器使用 UTC 时间。请在「设置 > 回复」中设置角色的时区；角色的时间和夜间安静时段以此为准。
- **其他设置**位于 `/data/.env`。例如，`docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` 可修改其中一项，运行 `docker compose restart` 后生效。
- **网络。** 使用 Docker Desktop 时，页面看到的所有设备都是同一个地址，因此输错密码的次数会合并计算。在不受信任的网络中，请将端口发布为 `127.0.0.1:8090:8090`，并通过 SSH 隧道或同一台电脑上的代理访问。
- **经 AstrBot 连接的平台**同样可用。AstrBot 会下载到卷中，占用数百 MB。
- **自行编写的连接器**须与容器共用网络：在 Compose 中设置 `network_mode: "service:personagent"`，或使用 `--network container:personagent`。连接器发送到 `http://127.0.0.1:8080`，令牌为 `/data/.env` 中的 `CONNECTOR_TOKEN`。

## 更新

personagent 每天最多向 pypi.org 查询一次是否有新版本；设置 `UPDATE_CHECK_ENABLED=false` 可关闭。有新版本时，页面和终端会显示适用于当前安装方式的命令：

| 安装方式 | 命令 |
|---|---|
| 一行安装命令或 `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| 克隆的仓库 | `git pull`，然后 `python -m pip install -e .` |
| Docker，使用 Compose | `docker compose pull && docker compose up -d` |
| Docker，不使用 Compose | `docker pull ghcr.io/wangkant/personagent`，`docker stop personagent && docker rm personagent`，然后以相同方式执行 `docker run`；卷会保留 |

请先在「设置 > 数据」中保存一份备份；在 Docker 中，可用 `docker compose cp personagent:/data/backups .` 将其复制出来。更新前请停止 personagent，更新后重新启动；在 Linux 和 macOS 上以服务运行时，更新后执行 `personagent service restart`。

## 聊天平台

「聊天平台 > 全部平台」列出了所有平台及其连接步骤。QQ、微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 和 Stoat 由 personagent 直接连接，其他平台经由 AstrBot 连接。AstrBot 是第三方程序，由 personagent 下载并运行。大多数平台既不需要公网地址，也不需要其他程序，例外见[下文](#需要公网地址或其他软件的平台)。

### 角色回复哪些人

通过页面或 `personagent connect` 连接的平台上，新的聊天需要你允许后才能得到回复：新的联系人会收到一个验证码，新的群聊只会收到尚未获得允许的说明，其请求等待你处理。可在「聊天」的最上方处理，也可在终端中处理：

```
personagent access                       # 等待处理的请求及其验证码，以及已处理的聊天
personagent access approve CODE          # 拒绝则使用 decline CODE
personagent access admin CODE            # 这是我本人的账号
personagent access undo ID               # 撤销允许或拒绝
personagent access policy telegram open  # 无需允许即回复；改为 approve 可恢复
```

请求在 3 天后过期。「设置 > 访问权限」中的「白名单」列出无需允许的群聊和用户；关闭「新聊天许可」的平台上，只回复为该平台列出的对象。你自己的账号位于「联系人」中你的名字之下。在「聊天」中，群聊「更多」菜单里的「静音此群聊」可停止该群的回复；右上角「更多」菜单里的「暂停」可停止全部回复。

### 机器人使用哪种账号

| 连接方式 | 登录身份 | 注意事项 |
|---|---|---|
| QQ、微信、Telegram、Discord、Zulip、VK、Stoat，以及经 AstrBot 连接的大多数平台 | 平台的机器人，使用平台为机器人提供的接口 | 遵守平台的开发者条款和限额 |
| Matrix、Twitch、IRC | 你为机器人创建的普通账号 | 遵守服务器和频道的规则。例如，Libera.Chat 要求 AI 机器人事先取得频道管理员的许可 |
| OneBot v11（NapCat、LLBot、Lagrange）；经 mautrix 桥接的 WhatsApp、Signal 等 | 由非官方客户端操作的个人账号 | 平台可能限制或封禁该账号。请使用小号，切勿使用主号 |

请告知聊天中的其他人，与他们交谈的是 AI。使用指南说明了[哪些内容会离开本机](guide.zh-CN.md#隐私与知情同意)。

### 需要公网地址或其他软件的平台

前三个平台通过回调端口接收消息。该端口可在连接时修改，且必须能从互联网访问，通常经由启用 HTTPS 的反向代理。

| 平台 | 所需内容 | 默认端口或地址 |
|---|---|---|
| 企业微信应用 | 企业 ID、Secret、回调 Token、EncodingAESKey。仅限私聊 | 6195 |
| 微信公众号 | AppID、AppSecret、Token、EncodingAESKey。仅限私聊 | 6194 |
| QQ（Webhook） | AppID、AppSecret。大多数机器人应改用 QQ 的扫码连接，无需公网地址 | 6196 |
| OneBot v11 | 使用 QQ 小号登录的 NapCat 等程序，见[下文](#经-napcatonebot接入-qq) | `ws://127.0.0.1:6199/ws` |
| Satori | Satori 服务器，例如 Koishi | `http://localhost:5140/satori/v1` |

在 Docker 中，还须发布回调端口，例如 `-p 6195:6195`。

<a id="第三方路线astrbot--napcat"></a><a id="经已在运行的-astrbot"></a>

### 使用已有的 AstrBot

如果你已在运行 AstrBot，personagent 可以通过它回复消息。在同一台电脑上运行：

```
personagent connect astrbot                # 询问文件夹、群聊和用户
personagent connect astrbot <数据文件夹>   # 不询问，直接安装
```

该命令会安装插件，并在两边写入相同的 `CONNECTOR_TOKEN`。随后重新启动 AstrBot，启动 personagent，并在插件的 `groups` 和 `dm_users` 中列出需要转发的聊天；两项均为空时不转发任何消息。每次更新 personagent 后，请重新运行该命令。

如果 AstrBot 位于另一台电脑或容器中，请在 AstrBot 中安装[最新版本](https://github.com/wangkant/personagent/releases/latest)的 `astrbot_plugin_personagent.zip`，将其 `personagent_url` 设为 personagent 的 HTTPS 地址，`connector_token` 设为 `CONNECTOR_TOKEN` 的值；未加密的 HTTP 仅可在同一台电脑内使用。见[对外提供接口](#对外提供接口)。位于同一台电脑的容器中时，也可使用主机网络，见插件的 README。

全部选项见[插件的 README](../integrations/astrbot/astrbot_plugin_personagent/README.zh-CN.md)。Koishi 等 Satori 服务器也可使用 [Satori 连接器](../integrations/satori/README.zh-CN.md)。加密的 Matrix 房间和 mautrix 桥接需要使用 [Matrix 连接器](../integrations/matrix/README.zh-CN.md)。

### 经 NapCat（OneBot）接入 QQ

扫码连接的 QQ 官方机器人无需本节内容。NapCat 登录的是 QQ 小号，其风险见[上文](#机器人使用哪种账号)。

NapCat 已于 2026 年 11 月停止维护，无法再下载，以下步骤适用于已安装的 NapCat。[LLBot](https://luckylillia.com/guide/install_astrbot) 和 Lagrange 使用相同的协议 OneBot v11，尚未与 personagent 一同测试。

1. 在 NapCat 中登录小号，然后自行将该账号加入相应的群。
2. 在「聊天平台」中连接 OneBot v11，端口保持 6199。
3. 在 NapCat 的网页中新建 WebSocket 客户端，URL 填写 `ws://127.0.0.1:6199/ws`，并启用。
4. 在 `.env` 中将 `QQ_BOT_ID` 设为该账号的 QQ 号，然后重新启动 personagent。

使用自己的 AstrBot 时，以 `personagent connect astrbot <数据文件夹> --qq` 代替第 2 步。两种方式都会设置 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`，使 QQ 号不带前缀保存。请保留该设置：记忆按这些编号归档，缺少该设置时，所有聊天都会被视为新的聊天。

`QQ_ONEBOT_URL` 为 NapCat 的 HTTP 服务地址，可不填写。填写后，personagent 还会回复离线期间错过的、一小时以内的 @ 消息。

NapCat 直接向 `/v1/onebot` 发送事件的方式已弃用，在 1.x 中仍可使用。该方式需要 `QQ_BOT_ID` 和 `QQ_ONEBOT_URL`；NapCat 位于另一台电脑时，还需要 `QQ_ONEBOT_SECRET`。同一账号不要同时使用该方式和 AstrBot，否则每条消息都会收到两次。

## 同时接入多个平台

所有平台共用同一个角色。每个聊天各有自己的记忆；你在私聊中告诉角色的内容，由列为你本人的各个账号共用。同一个聊天不要经由两种连接接入，否则每条消息都会得到两次回复。

在平台允许的情况下，角色可以主动开口。例如，`PROACTIVE_PLATFORMS=qq_official` 将主动开口限制在 QQ 官方机器人上。QQ 只允许少量此类消息，用户也可以将其关闭。

## 对外提供接口

`personagent up` 使角色自身的接口仅限本机访问。只有位于另一台电脑上的连接器才需要对外提供接口：

1. 确认 `.env` 中已设置 `CONNECTOR_TOKEN`。页面和 `personagent up` 会自动生成；使用 `personagent run` 时，请填写足够长的随机值。
2. 在同一台电脑上部署启用 HTTPS 的反向代理，转发到 `127.0.0.1:8080`，`personagent up` 可继续运行。仅当代理位于另一台电脑时，才需设置 `SERVER_HOST=0.0.0.0` 并以 `personagent run` 启动，因为 `up` 不使用 `SERVER_HOST`。连接器只向其所在的电脑发送消息，或向带令牌的 HTTPS 地址发送消息。
3. 请求体带有签名，须原样转发；两边的时钟相差不得超过五分钟。

即使只有一台电脑，也应在部署任何代理之前设置令牌，因为代理会使外部请求看似来自本机。

| 接口 | 用途 |
|---|---|
| `POST /v1/events`、`POST /v1/outbox` | 接收消息，以及送出角色主动发送的消息，见[连接器协议](connectors.zh-CN.md) |
| `GET /health` | 服务是否在运行；任何人均可访问，不产生费用 |
| `GET /health/details` | 同时通过少量小请求检查模型和其他服务，每分钟最多一次。令牌通过 `X-Personagent-Token` 发送。模型无响应时返回状态码 503 |

<a id="调优设置"></a>

## 设置

下表列出全部设置及其默认值。名称以 `_S` 结尾的设置以秒为单位。首次设置会填写必需的内容，其余保持默认即可。[`.env.example`](../.env.example) 对常用设置有更详细的说明。

| 设置 | 默认值 | 含义 |
|---|---|---|
| **模型** | | |
| `LLM_API_KEY` | | 模型服务的密钥 |
| `LLM_BASE_URL` | `https://api.deepseek.com` | 任意 OpenAI 兼容服务的地址，也可以是本机服务。首次设置会写入所选的服务 |
| `LLM_MODEL` | `deepseek-flash` | 该服务中的模型名称 |
| `LLM_DM_MODEL` | `LLM_MODEL` | 私聊使用的其他模型 |
| `LLM_JUDGE_MODEL` | 备用模型，否则为 `LLM_MODEL` | 用于快速判断和整理记忆的低成本模型 |
| `LLM_FALLBACK_MODEL` | | 主模型繁忙或出错时使用的备用模型 |
| `LLM_FALLBACK_BASE_URL`、`LLM_FALLBACK_API_KEY` | 与主模型相同 | 备用模型的服务地址和密钥 |
| `LLM_FALLBACK_THINKING` | `false` | 不经测试即向备用服务发送 DeepSeek 的 `thinking` 字段 |
| `LLM_FALLBACK_DURATION_S` | `180` | 备用模型代替的时长，也是出错的模型被跳过的时长 |
| `LLM_RATE_THRESHOLD`、`LLM_RATE_WINDOW_S` | `30`、`120` | 在该时间内达到该请求数后，主动加入时的回复改用备用模型 |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | 返回状态码 429 后跳过该模型的时长 |
| `LLM_TIMEOUT_S` | `120` | 单次请求的时限；一轮回复最长为其 1.5 倍 |
| `LLM_MAX_RETRIES` | `2` | 出现临时错误后的重试次数 |
| **角色** | | |
| `PERSONA_NAME` | | 角色的名字；被叫到名字时会回应 |
| `PERSONA_FILE` | `persona.txt` | personagent 文件夹中的人设文件 |
| `PERSONA_CARD_FILE` | `persona.card.json` | personagent 文件夹中的回复风格文件 |
| `PERSONA_AVATAR` | | 页面上的头像：现成角色的代号，例如 `deepseek`；`own` 表示 personagent 文件夹中你自己的图片（`avatar.png`、`.jpg` 或 `.webp`） |
| `PERSONA_VERSION` | | 更换标签后，不再使用此前从纠正中学到的内容；改回原标签后恢复 |
| `PERSONA_TZ_OFFSET_HOURS` | 本机时区；中文为 `8` | 相对 UTC 的小时数，范围为 `-12` 至 `14` |
| `AGENT_LANG` | `en` | `en`、`zh`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt-BR` 或 `ru` |
| **访问权限** | | 编号格式为 `平台:编号`，以逗号分隔 |
| `ADMIN_IDS` | | 你自己的账号 |
| `ADMIN_NAME`、`ADMIN_RELATIONSHIP` | | 角色对你的称呼，以及你与角色的关系 |
| `ACCESS_APPROVAL_PLATFORMS` | | 新的聊天须先经你允许的平台 |
| `ACCESS_GROUPS`、`ACCESS_DM_USERS` | | 可以得到回复的群聊和用户；某个平台有条目后，仅回复所列对象 |
| `ACCESS_PAUSED_GROUPS` | | 已静音的群聊 |
| `AGENT_ENABLED` | `true` | `false` 表示不回复任何消息 |
| **对话** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | 在群聊中仅在被提到时回复 |
| `CHAT_TRIGGER_COUNT` | `30` | 群聊累计多少条消息后考虑参与 |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | 回复后继续关注对话的时长 |
| `CHAT_CONTEXT_MESSAGES` | `120` | 每个聊天保留的最近消息数；一次回复最多读取 60 条 |
| `PROACTIVE_ENABLED` | `false`；首次设置写入 `me` | 主动开口：`false`（从不）、`me`（仅在私聊中对你）或 `true`（也包括经允许的聊天） |
| `PROACTIVE_PLATFORMS` | 全部 | 允许主动开口的平台 |
| `PROACTIVE_INTERVAL_S` | `1500` | 考虑是否主动开口的间隔 |
| `PROACTIVE_MIN_SILENCE_S`、`PROACTIVE_DM_MIN_SILENCE_S` | `2700`、`14400` | 群聊和私聊须先安静的时长 |
| `PROACTIVE_COOLDOWN_S`、`PROACTIVE_DM_COOLDOWN_S` | `10800`、`86400` | 群聊和私聊中两次主动开口的最短间隔 |
| `PROACTIVE_PROB`、`PROACTIVE_DM_PROB` | `0.25`、`0.2` | 群聊和私聊中每次检查时开口的概率 |
| **记忆** | | |
| `MEMORY_SHARE_ROOMS` | `false` | 将某个群聊中对某人的了解用于其他群聊 |
| `MEMORY_CALLS_PER_DAY` | `40` | 每天用于整理记忆的模型请求数；`0` 表示关闭 |
| `MEMORY_KEEP_RECENT` | `true` | 将最近的消息保留 72 小时，重启后仍可使用 |
| `MEMORY_LOG_DAYS` | `30` | 聊天记录保留的天数；`0` 表示不保留并删除已有记录 |
| `MEMORY_MAX_PER_CONVERSATION`、`MEMORY_EPISODES_MAX` | `50`、`120` | 每个聊天保留的事实数和事件数 |
| `MEMORY_PROMPT_CHARS` | `2400` | 一次回复中记忆的字符数 |
| `MEMORY_TIDY_EVERY` | `8` | 新增多少条记录后开始整理；`0` 表示不整理 |
| `MEMORY_FILE` | `memory.json` | `AGENT_RUNTIME_DIR` 中保存事实的文件 |
| **联网与图片** | | |
| `TAVILY_API_KEY` | | 使用 Tavily 搜索；留空则使用 DuckDuckGo 等搜索引擎 |
| `VISION_MODEL`、`VISION_BASE_URL`、`VISION_API_KEY` | | 图片模型及其服务地址和密钥；留空则不识别图片 |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | 图片的最大大小 |
| `EMBEDDING_MODEL` | | 除按字词外，也按含义查找记忆 |
| `EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY` | 与主模型相同 | 嵌入模型的服务地址和密钥 |
| **从纠正中学习** | | |
| `REACT_LEARN_ENABLED` | `true` | 根据对方的反应判断回复是否合适 |
| `REACT_LEARN_ADMIN_ONLY` | `false` | 仅从你的纠正中学习 |
| `REACT_ELICIT_ENABLED` | `true` | 回复被否定且未再回应对方时，询问一次问题所在 |
| `REACT_ELICIT_DELAY_S`、`REACT_ELICIT_COOLDOWN_S` | `120`、`3600` | 询问前的等待时间，以及两次询问的间隔 |
| `REACT_TTL_S`、`REACT_MAX_PENDING` | `900`、`4` | 等待对方反应的时长，以及同时等待的回复数 |
| `REACT_FIX_WINDOW_S` | `600` | 纠正后多长时间内的下一条回复视为改正后的回复 |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | 判断反应的模型 |
| `PROMOTE_AUTO_ENABLED` | `true` | `false` 表示不使用新学到的内容 |
| `PROMOTE_MIN_EVENTS`、`PROMOTE_MIN_STRONG`、`PROMOTE_MIN_SPEAKERS` | `2`、`1`、`1` | 所需的一致反应数、其中明确的反应数，以及不同的人数。默认值即最小值 |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | 仅合计来自同一聊天的反应 |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`、`PROMOTE_OBSERVE_MAX_DAYS` | `30`、`30` | 反应失效的天数，以及未决内容被放弃的天数；`0` 表示永不 |
| `PROMOTE_JUDGE_ENABLED` | `true` | 由角色决定反应无法判定的内容 |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | 作出上述决定的模型 |
| `PROMOTE_JUDGE_INTERVAL_S`、`PROMOTE_JUDGE_BATCH` | `900`、`5` | 作出决定的间隔，以及每次处理的数量 |
| `PROMOTE_MAX_EXAMPLES`、`PROMOTE_MAX_FEEDBACK` | `500`、`500` | 采用的已学回复和纠正的数量上限；`0` 表示不限 |
| **页面与服务** | | |
| `PAGE_HOST`、`PAGE_PORT`、`PAGE_PASSWORD`、`PAGE_ALLOWED_HOSTS` | | 见[从其他设备访问页面](#从其他设备访问页面) |
| `SERVER_HOST`、`SERVER_PORT` | `127.0.0.1`、`8080` | 角色自身接口监听的地址和端口；`SERVER_HOST` 仅对 `personagent run` 有效 |
| `SERVER_MAX_BODY_BYTES` | `8000000` | 请求的最大大小 |
| `SERVER_LOG_FILE` | | 同时将日志写入该文件，其中可能包含聊天内容 |
| `UPDATE_CHECK_ENABLED` | `true` | 每天检查一次更新 |
| `PERSONAGENT_MIRROR` | `auto` | 下载 AstrBot 时是否使用中国大陆的镜像：`auto`、`cn` 或 `off` |
| `AGENT_HOME` | `~/personagent` | personagent 文件夹；在克隆的仓库中运行时，为仓库本身 |
| `AGENT_RUNTIME_DIR` | `runtime` | personagent 文件夹中存放记忆和日志的位置 |
| `DASHBOARD_ENABLED` | `true` | 设为 `false` 时，角色运行期间无法在页面中修改记忆 |
| **连接器** | | |
| `CONNECTOR_TOKEN` | 自动生成 | 与连接器共用的密钥 |
| `CONNECTOR_QQ_PLATFORMS` | | 以 QQ 号为编号的连接器平台，例如 `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | 通过连接器送出角色主动发送的消息 |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | 早于该时长的消息会被拒绝 |
| `CONNECTOR_MAX_INFLIGHT` | `64` | 同时处理的消息数 |
| **经 NapCat 接入 QQ** | | |
| `QQ_BOT_ID` | | 机器人账号的 QQ 号 |
| `QQ_ONEBOT_URL` | | NapCat 的 HTTP 服务地址 |
| `QQ_ONEBOT_IMAGE_DIR` | | NapCat 以文件路径传递图片时，图片所在的文件夹 |
| `QQ_ONEBOT_SECRET` | | 已弃用的 `/v1/onebot` 的密钥 |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | `/v1/onebot` 同时处理的请求数 |
| **维护** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`、`LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | 学习记录文件达到该大小时给出警告 |
| `BENCH_JUDGE_MODEL`、`BENCH_JUDGE_BASE_URL`、`BENCH_JUDGE_API_KEY` | | [`tools/behavior_eval.py`](connectors.zh-CN.md#tools-中的脚本) 的评审模型 |

<a id="主目录中的文件"></a>

## personagent 文件夹中的文件

| 文件或文件夹 | 内容 | 隐私内容 |
|---|---|---|
| `.env` | 设置和密钥，以明文保存 | 密钥 |
| `persona.txt`、`persona.card.json` | 人设和回复风格 | |
| `data/` | 你自己的背景设定、屏蔽词和示例对话 | |
| `platforms/` | 各平台的登录信息，以及由 personagent 运行的 AstrBot | 登录信息 |
| `runtime/` | 记忆、最近的消息、从纠正中学到的内容、聊天许可；`log/` 为聊天记录，`desktop/` 为日志 | 对话 |
| `stickers/` | 从聊天中收集的图片 | 图片 |
| `backups/` | 备份，未加密 | 密钥、登录信息、对话 |

以下文件可以手动编写，重新启动后生效：

- **`persona.card.json`** 保存可以叫到角色的昵称，以及回复的两项规则：`{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`。
- **`data/lorebook.<lang>.json`、`data/output_filter.<lang>.json` 和 `data/examples.<lang>.jsonl`** 分别为背景设定、屏蔽词和示例对话。`<lang>` 对中文为 `zh`，对其他所有语言为 `en`。软件只自带屏蔽词，你自己的文件会将其替换。其中的 `pattern` 为 Python 正则表达式；动作 `replace` 替换匹配的文字，`reject` 丢弃整条回复。依次各举一例：

  ```json
  {"entries": [{"keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```
- **`persona.txt` 中的 `[style]` 块**用于调整角色在私聊中的表现：

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  第一个值为默认值：`length`，长度（`short`、`medium`、`long`）；`vent`，对方倾诉时（`hold`、`ask`、`solve`）；`recs`，对方请求推荐时（`ask_back`、`offer`）；`good_news`，对方有好消息时（`cheer`、`deadpan`）；`particles`，语气词（`capped`、`free`、`none`）；`fatigue`，不想再聊时（`stock`、`own`）。

<a id="费用"></a>

## 费用与备份

- **模型请求。** 一条消息通常使用一至两次请求；快速判断、学习和记忆同样使用模型。「设置 > 模型」和 `personagent doctor` 显示当天和最近 7 天的请求数。角色的对话质量主要取决于所用的模型。
- **检查。** `personagent doctor` 和 `/health/details` 会发送少量小请求。使用免费模型时，这些请求计入每日限额；OpenRouter 的限额为 50 次。
- **减少费用。** 可设置低成本的 `LLM_JUDGE_MODEL`、开启 `CHAT_ONLY_WHEN_CALLED`，或调低 `MEMORY_CALLS_PER_DAY`。
- **备份。** 停止 personagent 后复制 personagent 文件夹，或在「设置 > 数据」中保存备份。通过页面创建的备份包含密钥、登录信息和各个聊天的最近消息，不包含完整的聊天记录（`runtime/log/`）和日志。

<a id="机器人不说话"></a><a id="机器人不发言"></a>

## 机器人没有回复时

请先运行 `personagent doctor`，它能指出大多数原因和处理方法。然后按以下顺序检查：

| 现象 | 原因与处理 |
|---|---|
| 收不到任何消息 | 平台未连接：查看「聊天平台」、`direct.log` 或 `astrbot.log`。微信不提供群聊消息。QQ 机器人只能收到提到它的群消息，除非群主允许其接收全部消息 |
| 新的聊天收到验证码，或尚未获得允许的说明 | 正在等待你允许，见「聊天」的最上方或 `personagent access` |
| `personagent run` 或日志显示 `OFF:` | 缺少密钥（`LLM_API_KEY`），或回复已关闭（`AGENT_ENABLED`） |
| 所有聊天均无回复，且页面显示「已暂停」 | 点击「启动」 |
| 日志提示模型服务拒绝了密钥或余额已用完 | 在模型服务处更正密钥或充值。`LLM_FALLBACK_MODEL` 可应对短暂故障 |
| 私聊有回复，群聊没有 | 原因显示在「聊天」中的该群聊里，通常是没有提到角色、该群不在 `ACCESS_GROUPS` 中，或该群已静音（`ACCESS_PAUSED_GROUPS`） |
| 夜间很少参与聊天 | 按其时区 02:00 至 07:00，角色通常仅在被提到时发言。请检查 `PERSONA_TZ_OFFSET_HOURS` |
| 重启期间发送的消息没有回复 | 超过 10 分钟的群消息只读取，不回复 |
| 回复来自 AstrBot 自带的模型 | 插件未能连接 personagent，原因见 AstrBot 的日志。`403`：两边的令牌不同，或时钟相差超过五分钟。`refusing unsafe personagent_url`：请使用同一台电脑的地址或 HTTPS 地址。`timed out`：将 `timeout_s` 调至 `LLM_TIMEOUT_S` 的三倍以上，因为消息可能需要先等待前一条处理完毕 |
| 经 NapCat 接入时对 @ 没有反应 | `QQ_BOT_ID` 未填写或填写有误 |
| 学到的内容消失 | 更换了人设，`PERSONA_VERSION` 已更改，或经 NapCat 接入时缺少 `CONNECTOR_QQ_PLATFORMS` |
| personagent 无法启动 | 终端会给出原因：端口被占用、记忆文件损坏（同时指出可恢复的副本）、同一文件夹已有 personagent 在运行，或存在 1.0 之前的设置名称；后者可用 `personagent doctor --fix` 改名 |

如仍未解决，请[提交 issue](https://github.com/wangkant/personagent/issues/new/choose) 并附上 `personagent doctor` 的输出，提交前请删除其中的密钥和账号编号。
