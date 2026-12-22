# 开始使用 personagent

[English](start.md) · 简体中文 · [繁體中文](start.zh-TW.md) · [日本語](start.ja.md) · [한국어](start.ko.md) · [Español](start.es.md) · [Français](start.fr.md) · [Deutsch](start.de.md) · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [完整手册](guide.zh-CN.md)

## 打开 personagent

无需预先安装任何软件：安装程序自带 Python。在终端中粘贴一行命令即可。

在 Windows 上，按下 Windows 键，输入 `PowerShell` 并按回车，然后粘贴：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

在 macOS 上打开「终端」（位于「应用程序 > 实用工具」），在 Linux 上打开任意终端，然后粘贴：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

首次运行需要几分钟。安装程序会安装并打开 personagent；在 Windows 上还会在桌面和开始菜单中添加 personagent 图标，在 macOS 上会在桌面放置 `personagent.command`，在 Linux 上会在应用程序菜单中添加一项。安装通过 [uv](https://docs.astral.sh/uv/) 完成；电脑上没有 uv 0.8 或更高版本时，安装程序会把 `uv` 放到用户目录下的 `.local/bin` 中。它还会把 `personagent` 命令所在的文件夹加入 `PATH`。PyPI 或 GitHub 访问不畅时，安装程序会自动改用中国大陆的镜像。如果无法访问 `raw.githubusercontent.com`，可改用 `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1` 和 `.../install.sh`，内容相同。再次运行同一条命令即可更新；卸载步骤见[卸载 personagent](guide.zh-CN.md#卸载-personagent)。

安装程序通过环境变量读取设置：`PERSONAGENT_MIRROR`（`cn` 表示从一开始就使用镜像，`off` 表示始终不使用）、`PERSONAGENT_VERSION=1.5.0`（安装指定的版本而不是最新版本，也可用来退回较早的版本；此后 personagent 会一直停留在该版本，直到不带此变量再次运行这条命令）、`PERSONAGENT_NO_START=1`（安装完成后不打开 personagent）和 `PERSONAGENT_NO_MODIFY_PATH=1`（不修改 `PATH`）。变量必须让运行脚本的那个 shell 读到：在 Windows 上先设置变量；在 macOS 和 Linux 上写在 `sh` 之前，而不是 `curl` 之前。

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

如已安装 Python 3.10 或更高版本，也可以从 PyPI 安装：

```sh
python -m pip install personagent
personagent
```

在 macOS 和 Linux 上，命令是 `python3`。如果 pip 提示 `externally-managed-environment`，请改用上面的安装命令、`uv tool install personagent` 或 `pipx install personagent`。

如已安装 [uv](https://docs.astral.sh/uv/)，可直接运行 `uvx personagent`，无需单独安装。本页的命令都写成 `personagent ...`。如未安装，请在命令前加上 `uvx`。

在 Windows 上，页面在独立窗口中打开。在 macOS 和 Linux 上，页面在浏览器中打开；安装可选依赖 `app` 后也可在独立窗口中打开。所用的命令取决于 personagent 的安装方式：

- 通过上面的安装命令或 `uv tool install` 安装：`uv tool install --python 3.12 "personagent[app]"`。安装命令装上的 personagent 不含这项可选依赖，因此用它更新之后，请再运行一次这条命令。
- 通过 pipx 安装：`pipx inject personagent pywebview`；在 Linux 上是 `pipx inject personagent "pywebview[qt]"`。
- 通过 uvx 运行：每次都用 `uvx --from "personagent[app]" personagent` 启动。
- 通过 pip 安装：`python3 -m pip install "personagent[app]"`。

也可以交由 AI 编程助手完成：请其阅读 [setup-for-agents.md](setup-for-agents.md)，然后代为安装并设置 personagent。

在 Windows 上也可以下载源码 ZIP（[最新发布页](https://github.com/wangkant/personagent/releases/latest)上的「Source code (zip)」），解压后双击 `start.bat`。该脚本会在文件夹中建立独立的 Python 环境（电脑上没有 Python 时会先自动获取），然后打开同一个本地页面。首次运行时，还会在桌面和开始菜单中添加 personagent 图标。解压出的文件夹同时也是主目录，设置、角色和记忆都保存在其中，因此请解压到可以长期保留的位置。

从 Git 仓库运行时，请为其单独创建一个虚拟环境：先运行 `python -m venv .venv`，再运行 `.venv/bin/python -m pip install -e .` 和 `.venv/bin/python -m persona_agent`。Windows 上的解释器是 `.venv\Scripts\python.exe`，也可以直接双击 `start.bat`。

## 登录并开始聊天

首次打开时，页面会依次询问三项：页面的显示语言、角色和模型；点击「全部设置」则直接打开完整的设置。角色默认选中「温和的倾听者」，最后一步默认选中 OpenRouter 的免费模型。在这一步点击「通过 OpenRouter 登录」，浏览器会打开 OpenRouter 的页面，在其中登录或注册账号并批准访问。personagent 随后从 OpenRouter 获得一个密钥，通过一次很小的请求验证后保存，并进入聊天。该密钥保存在本机。在 [openrouter.ai/keys](https://openrouter.ai/keys) 删除之前，它可以使用你的 OpenRouter 账户余额；免费模型无需余额，每天限 50 次请求。如果浏览器窗口没有出现，页面会提供 OpenRouter 页面的链接；「取消」可停止等候，十分钟内未批准的登录将失效。在终端中，`personagent init --terminal` 提供同样的登录方式：它会给出一个可在任意设备上打开的地址，并要求填写 OpenRouter 页面显示的代码。

也可以改为填写密钥：选择模型服务，填写 API 密钥，然后点击「验证并开始聊天」。「获取密钥」会打开所选服务的密钥页面。验证时发送的一次很小的请求只在付费服务上产生少量费用。密钥验证通过后，「模型名称与服务地址」中的模型名称会列出该服务提供的模型，并标出 OpenRouter 的免费模型；也可以直接填写其他名称。模型名称和接口地址在「模型名称与服务地址」中。角色的名称、性格和交谈所用的语言在「角色」这一步中，之后可在「角色与设置」的「角色」部分修改。页面右上角的语言菜单只切换页面本身的显示语言。

如果电脑上已在运行 Ollama 或 LM Studio 并已加载模型，或环境变量（如 `DEEPSEEK_API_KEY`、`OPENAI_API_KEY`）中已有某个模型服务的密钥，页面会在「模型服务」上方给出提示，点击「使用 Ollama」或「使用此密钥」即可完成验证并开始聊天。使用本机模型无需密钥，聊天内容不会离开本机。

密钥仅保存在本机，点击「显示」即可核对。聊天消息会发送给你选择的模型服务，按该服务的正常价格计费。

角色直接在页面中回复，其发送的表情包和图片也会显示在页面中。角色之后发送的消息（例如其主动发起的消息）会在数秒内显示在对话中。设置将被保存，下次打开时直接进入聊天。

设置完成后，「角色与设置」的「角色」部分有一个「人设」框，其内容即角色当前使用的人设。修改角色的身份和说话方式后，点击「保存人设」，修改立即生效，角色已学到的内容也将保留。如需从一个想法开始，可在框上方用一句话描述角色，再点击「生成草稿」。如需导入他人以 Tavern 角色卡（PNG、JSON 或 CHARX）形式分享的角色，请使用框下方的「导入角色卡」；[完整指南](guide.zh-CN.md#角色卡与草稿)说明了各部分会变成什么。

在「更多功能」部分可开启联网搜索、识别图片和偶尔主动发言。联网搜索默认使用 DuckDuckGo，填写 Tavily 密钥可获得更稳定的结果。「高级设置」部分汇集了以前只能在 `.env` 中修改的设置。连接第一个平台之前，「开始聊天」页面会显示一条「开始使用」提示。

另有两个视图无需连接平台即可使用。「演练」播放预设脚本的演示，并提供一个模拟群聊，可查看角色回复或保持沉默的原因。「应用」执行运行检查，逐项检查角色所依赖的服务，显示运行日志，并提供版本更新、备份和桌面图标等功能。

「动态」显示角色所在的聊天、近期的发言、记住的内容以及学到的内容。学习什么由角色自行决定，记忆也由角色自行保持更新，其中没有任何内容需要你处理。你仍然可以撤销角色学到的任何内容，也可以删除或恢复它记住的任何内容。

## 接入其他平台

1. 点击「连接平台」，选择一个平台。连接后，角色将回复此平台上的群聊和私聊。
   - **扫码连接**：QQ 和个人微信。点击「获取二维码」，然后在手机上确认。
     - QQ：使用手机 QQ 扫码。QQ 会新建一个机器人，或由你选用一个已有的机器人，密钥由 personagent 自动获取。如果机器人是你自行在 [QQ 官方页面](https://q.qq.com/qqbot/openclaw/login.html)创建的，请点击「改为手动填写」，并填写 AppID 和 AppSecret。
     - 微信：使用微信扫码。微信不会向此类机器人转发群消息，因此仅支持私聊。
   - **填写几项**：Telegram（向 @BotFather 申请 Token）、Discord（机器人 Token，并开启 Message Content Intent）、KOOK、飞书、钉钉、Slack、企业微信智能机器人、Mattermost、Misskey、Matrix、Twitch、IRC、Zulip、VK 和 Stoat。页面会说明需要从平台后台复制哪几项，其余设置均使用默认值。Twitch 还需要通过一个链接批准登录。
   - **高级**：企业微信应用、微信公众号和 QQ（Webhook）需要一个能转发到回调端口的公网地址；OneBot v11（NapCat）和 Satori 需要在本机另外运行相应的软件。
2. QQ、微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 和 Stoat 由 personagent 直接连接。其他平台通过第三方桥接程序 AstrBot 接入。首次连接此类平台时，personagent 会下载 AstrBot 和一个独立的 Python 3.12 运行环境，下载完成前请保持页面打开。此后 AstrBot 在后台运行，无需另外登录管理后台。
3. 保存之前，personagent 会先向平台核验凭据。平台拒绝时，页面会显示提示，且不保存任何内容。
4. 已连接的平台列于「连接平台」视图顶部，可在该处重新设置或断开连接。
5. 对于其他可以填写 OpenAI 兼容地址的软件（例如 Open WebUI、SillyTavern 或自己编写的程序），在「连接平台」底部打开「其他软件」，再把地址、密钥和模型复制到该软件中。详见[使用手册](guide.zh-CN.md#其他软件)。
6. 不使用页面时（例如在没有显示器的服务器上），可在终端中运行 `personagent connect <平台>`，连接 QQ、微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 或 Stoat，操作步骤和核验方式与页面相同。单独运行 `personagent connect` 会列出这些平台。该命令的说明见[使用手册](guide.zh-CN.md#在终端中连接平台)。

QQ 机器人连接后，可在手机 QQ 的「联系人 → 机器人」中找到它，既可以私聊，也可以将其添加到你担任群主的群中。此方式使用 QQ 官方机器人平台，无需个人 QQ 小号，也无需安装其他软件。机器人可加入哪些群由 QQ 决定：通过认证之前，它只能加入管理员担任群主的群，且无需配置沙箱。在群中，机器人默认只接收 @ 它的消息，群主可在该群中机器人的资料页开启「接收全量消息」。认证及其他账号相关事项请参阅 [QQ 机器人官方指南](https://bot.q.qq.com/wiki/bot_new_product-intro/)。

二维码过期后可重新获取；下载失败时可重试，无需重新填写模型设置。连接某个平台时，仅对该平台的群聊和私聊放行，其他适配器仍沿用原有的群聊和私聊限制。目前不支持 LINE，因为 AstrBot 只能通过其管理后台接收 LINE 回调，而 personagent 不运行该后台。

## 下次使用

再次打开 personagent 即可。配置将保留，已连接的平台会自动恢复。如果 personagent 已在运行，再次打开会将其窗口切换到前台。使用期间请保持其运行：无论是点击「退出」还是关闭窗口，由其启动的进程都会一并结束；意外崩溃后残留的进程会在下次启动时清理。在 Windows 上，`personagent shortcut` 会在桌面和开始菜单中添加图标，点击即可打开，无需使用终端。同样在 Windows 上，启用「应用」视图中的「后台运行」后，关闭窗口时 personagent 将继续在通知区域图标中运行，角色照常回复消息。

设置（`.env`）、角色（`persona.txt`）、记忆和平台登录信息都保存在同一个主目录中。无论以哪种方式安装（安装命令、pip、pipx、uv 或 uvx），主目录都是用户目录下的 `personagent` 文件夹，即 `~/personagent`，在 Windows 上是 `C:\Users\你的用户名\personagent`。通过源码 ZIP 或 Git 仓库运行时，主目录是该文件夹本身；使用 Docker 镜像时，主目录在 `personagent-data` 卷中。`--home 目录` 或 `AGENT_HOME` 可指定其他文件夹；如果启动 personagent 时所在的文件夹中已同时有 `.env` 和 `persona.txt`，则使用该文件夹，而不是 `~/personagent`。「应用」视图中的「你的数据」可打开主目录。确切的选用顺序见[完整手册](guide.zh-CN.md#安装和主目录)。

PyPI 上发布新版本时，「开始聊天」视图会显示提示，提供更新说明的链接以及与当前安装方式对应的更新命令；如通过解压源码 ZIP 运行，提示会引导你前往发布页下载新版本源码。对于大多数安装方式，「应用」视图中的「更新并重新打开」可直接完成更新。personagent 每天最多向 pypi.org 查询一次，请求中仅包含其版本号。在 `.env` 中设置 `UPDATE_CHECK_ENABLED=false` 即可关闭此项检查。

如通过解压源码 ZIP 运行，更新时请先退出 personagent，把新 ZIP 中那个文件夹里的内容复制到原文件夹并覆盖，再用 `start.bat` 重新启动。`.env`、`persona.txt`、`runtime/`、`platforms/` 和 `backups/` 不在 ZIP 中，因此设置、角色、记忆和平台登录信息都会保留。`data/` 中修改过的文件会被新版本自带的文件替换，请先另存一份。

## 在终端中使用

页面上的功能在终端中同样可用：

- `personagent init --terminal`：在终端中以问答方式完成与页面相同的设置。
- `personagent chat`：与角色进行模拟群聊；`personagent chat --dm` 改为一对一私聊。在这里学到的内容与正式运行的角色分开保存。
- `personagent demo`：播放预设脚本的演示，不需要密钥。
- `personagent doctor`：检查配置及其依赖的每个服务。遇到问题时请先运行它。

`personagent start --terminal` 以终端菜单代替页面；`personagent up`、`run` 和 `connect` 用于不使用页面的场合，例如在服务器上运行。这些命令都会保留现有的 `.env`、修改过的人设和已学到的记忆。全部命令以及其他平台的接入方法见[完整手册](guide.zh-CN.md#终端命令)。

## 提问与反馈

遇到问题时，在页面上打开「应用」并点击「开始检查」，或在终端中运行 `personagent doctor`。常见原因见手册的[常见问题](guide.zh-CN.md#常见问题)。如需提问或反馈，请[新建 issue](https://github.com/wangkant/personagent/issues/new/choose)，并从四个表单中选择一个：「Question」（提问）、「Bug report」（功能异常）、「Persona report」（角色说了不该说的话）或「Feature request」（功能建议）。
