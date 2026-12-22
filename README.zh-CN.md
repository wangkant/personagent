<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">像人一样的智能体，可连接你使用的所有平台。<br>它拥有自己的性格与记忆，从与人的交流中学习，并自行判断何时发言。</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> · <strong>简体中文</strong> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent 在你自己的电脑上运行，保存的所有内容都留在本机。它可在你使用的各处运行：QQ、微信、Telegram、Discord 及另外十八个平台的群聊与私聊，本机的窗口，以及 Claude Code、Codex 等编程助手。角色可选用现成的，也可自行编写；接入任意兼容 OpenAI 接口的模型即可使用。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.zh-CN.jpg" alt="本地页面中的聊天（示例对话）：角色以几条短消息作答，并记得对方不吃什么。左侧边栏最上方是角色，其下是「动态」「连接平台」和「演练」，底部是「应用」「角色与设置」和「退出」" width="960">
</p>

<p align="center"><em>本地页面中的聊天，图中为示例对话。</em></p>

## 主要特点

<table>
<tr>
<td width="220" valign="top"><strong>拥有自己的性格</strong></td>
<td valign="top">
提供七种现成性格。其中三个是社区中早已流行的形象：DeepSeek 鲸鱼娘、GPT 娘（白龙）和 Claude 娘，立绘会眨眼、思考和说话。<br>
人设可随时改写，角色已学到的内容将保留。<br>
可导入 Tavern 角色卡（一个文件即可），也可用一两句话描述角色，由模型起草人设；自己的角色可保存为角色卡，便于分享。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>像人一样说话</strong></td>
<td valign="top">
它像人在聊天时那样写字：用对话所用的语言，句子短而平实，不列清单、不加标题、不说客服套话，不知道的事会直说。<br>
在多数平台上，回复会分成几条短消息，条与条之间留出打字的间隔；Telegram、Discord 和 Matrix 还会同步显示输入状态。<br>
它会收集大家发过的表情包并在合适时使用；深夜里除非被叫到，一般不参与对话。<br>
开启后，它会在长时间无人说话时主动发起话题，也会回头跟进大家提过的安排。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>有记忆</strong></td>
<td valign="top">
每个聊天都有独立的记忆：重新启动后仍在的近期消息、此前对话的摘要、带日期的事件，以及关于成员的事实，均由它自行保持更新。<br>
摘要、事件和事实都列在「动态」中，其中任何一项都可以删除或恢复。<br>
能识别出的密码、验证码、银行卡号和身份证号不会存为记忆；该聊天的记录中仍保留原消息，默认 30 天。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>只采纳可靠的纠正</strong></td>
<td valign="top">
纠正所教的内容（例如群里对健身房的称呼）会应用于该聊天此后的每一条回复。<br>
恶意干扰者和旁观者都无法教坏角色。<br>
反应无法确定的改动由角色自行判断并记录理由，任何内容都无需他人批准。<br>
每一处改动均有记录，且均可撤回。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>懂得何时保持沉默</strong></td>
<td valign="top">
在群聊中，被点名时即回复；无人点名时，由模型判断真人此时是否会接话。<br>
有人连续刷屏时，只回复一条。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>连接你的所有平台</strong></td>
<td valign="top">
二十二个聊天平台均可在同一页面中连接，用手机扫码一次或填写几项即可；其中多数同时支持群聊与私聊。<br>
新连接的平台只回复你批准过的对话：陌生人会收到一个简短的代码，由你在页面上批准；点击「这是我」还可将自己设为管理员。<br>
同一个智能体也在本机窗口中与你对话，并可接入 Claude Code、Codex 和 DeepSeek Harness。<br>
任何可填写 OpenAI 兼容地址的软件（如 Open WebUI、SillyTavern）都可以与同一个角色对话。<br>
其他平台可通过 AstrBot、Koishi 或 Matrix 桥接接入，也可自行编写连接器。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>适配你现有的条件</strong></td>
<td valign="top">
可使用任意兼容 OpenAI 接口的模型：OpenRouter 的免费模型、付费服务，或用 Ollama 在本机运行的模型。<br>
一行命令即可安装，自带 Python，电脑上无需预装任何软件。页面支持中文、英文及其他八种语言；在浏览器中用 OpenRouter 账号登录，或填写一个模型 Key，即可开始聊天；本机已在运行 Ollama 或 LM Studio 时点击一次即可。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>会查资料</strong></td>
<td valign="top">
消息涉及需要查证的内容时，会先联网搜索再作答；无需 Key，填写 Tavily Key 后搜索更稳定。<br>
搜索或工具没有返回结果时，它会得知这一点，并可直说没能查到，而不是装作知道。<br>
粘贴 MCP 服务器说明文档中的配置片段，角色即可通过该服务器的工具查询信息或执行操作：每条回复至多使用一个工具，并仍以自己的语气作答。<br>
每个工具都可单独开关，并可选择谁能触发：仅限你本人，或角色回复的任何人。服务器标记为破坏性的工具只能由你本人触发。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>在需要的地方运行</strong></td>
<td valign="top">
既可在自己的电脑上以窗口运行，也可在服务器、NAS 或 Docker 中运行，并通过 <code>personagent service install</code> 保持常驻。<br>
设置页面密码后，可在手机或其他电脑上登录并打开同一个页面。
</td>
</tr>
</table>

也可以在聊天中让它记住或忘记指定内容（小夏是默认角色的名字）：`小夏，记住 阿杰不吃辣`、`小夏 忘掉 不吃辣`（[记忆命令](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#教导角色)）。保存哪些内容、保存多久，见使用手册的[记忆](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#记忆)一节。

## 快速开始

无需预先安装任何软件，在终端中粘贴一行命令即可。

Windows（PowerShell）：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS 和 Linux：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

安装程序自带 Python，安装完成后自动打开 personagent；在 Windows 上还会在桌面添加图标。PyPI 或 GitHub 访问不畅时，安装程序会自动改用中国大陆的镜像。再次运行同一条命令即可更新。

如已安装 Python 3.10 或更高版本，也可以运行 `python -m pip install personagent`，再运行 `personagent`；如已安装 [uv](https://docs.astral.sh/uv/)，可直接运行 `uvx personagent`，无需单独安装。在 macOS 和 Linux 上，命令通常是 `python3`；如果 pip 以 `externally-managed-environment` 拒绝安装，请改用 `uvx personagent`、`uv tool install personagent` 或 `pipx install personagent`。在 Windows 上还可以下载源码 ZIP，然后双击 `start.bat`；电脑上没有 Python 时，该脚本会自动获取。

在 Windows 上，personagent 会在独立窗口中打开；在 macOS 和 Linux 上则在浏览器中打开。首次打开时，页面分三步询问页面语言、角色和模型。在最后一步点击「通过 OpenRouter 登录」并在浏览器中批准，或填写模型 API Key 后点击「验证并开始聊天」。默认选中的是 OpenRouter 免费模型：使用它同样需要账号或 Key，但不收费。`personagent demo` 无需 Key，会播放三段预先编写的场景。[简明入门](https://github.com/wangkant/personagent/blob/main/docs/start.zh-CN.md)逐屏介绍了页面的各个部分。

也可以不打开页面，直接在终端中完成设置和试用。`personagent init --terminal` 在终端中逐项询问设置。`personagent chat` 是与角色的演练聊天，默认模拟群聊，加上 `--dm` 则为一对一；其中学到的内容与真实聊天分开保存。出现问题时，`personagent doctor` 会检查各项设置。如未安装，请在每条命令前加上 `uvx`。全部命令见使用手册的[终端命令](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#终端命令)。

personagent 本身免费。费用支付给你选择的模型服务，按其价格计算。一条消息可能产生不止一次模型请求：除回复本身外，角色有时还会判断是否在群里发言、评估回复得到的反应，或整理记忆。OpenRouter 的免费模型每天限 50 次请求，部分免费服务商会保留收到的内容；Ollama 在你自己的电脑上运行模型，无需 Key。

## 连接你的平台

在本地页面中打开「连接平台」：

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.zh-CN.jpg" alt="本地页面中的「连接平台」：可扫码连接或填写几项即可连接的平台、已折叠的高级平台，以及可接入的编程助手" width="960">
</p>

| 页面分组 | 平台 | 需要准备 |
|---|---|---|
| 扫码连接 | QQ、个人微信 | 手机。微信机器人仅支持一对一聊天 |
| 填写几项 | Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat、KOOK、飞书、钉钉、Slack、企业微信智能机器人、Mattermost、Misskey | 从平台后台复制，页面会说明需要复制哪几项 |
| 高级 | 企业微信应用、微信公众号、QQ（Webhook）、OneBot v11（NapCat）、Satori | 公网地址，或本机的其他软件 |

已连接的平台在每次启动 personagent 时都会自动连接。扫码连接的平台，以及 Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 和 Stoat 由 personagent 直接连接；其余平台通过 personagent 在后台下载并运行的 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 接入。在没有显示器的服务器上，可在终端中运行 `personagent connect <平台>` 连接上述十个平台中的任意一个，操作步骤和核验方式与页面相同；运行 `personagent up` 即可在不打开浏览器的情况下全部启动。各平台的设置方法见[使用手册](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#接入聊天平台)；从零开始接入 QQ 请参阅[部署教程](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md)。

其余软件可通过同一页面中的「其他软件」接入：开启后，将地址、密钥和模型名称填入任何可填写 OpenAI 兼容地址的软件，该软件即可与你的角色对话，记忆与其他平台相同。详见[使用手册](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#其他软件)；在终端中运行 `personagent connect api` 效果相同。

如果你已在运行 AstrBot、Koishi 或 Matrix，personagent 可以接在其后，仅作为智能体运行：请参阅[你自己运行的桥接](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#你自己运行的桥接)、[Satori 连接器](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.zh-CN.md)和 [Matrix 连接器](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.zh-CN.md)。

## 在服务器上运行

```sh
personagent page password --random   # 生成并显示页面密码
# 然后在 ~/personagent/.env 中设置 PAGE_HOST=0.0.0.0
personagent up                        # 启动服务、已连接的平台和页面（端口 8090）
personagent service install           # 重启后自动运行（Linux、macOS）
```

在任意设备上打开 `http://<服务器地址>:8090/`，使用页面密码登录。未设置密码时，页面拒绝在本机以外的地址上监听。明文 HTTP 会让途经的网络看到密码，因此在家庭网络之外请使用 SSH 隧道、Tailscale 或带 HTTPS 的反向代理。使用 Docker 时，在仓库的克隆中运行 `docker compose up -d` 会拉取已发布的镜像并启动（改用 `docker compose up -d --build` 则从克隆构建），`docker compose logs` 会显示首次启动时生成的密码；镜像随每次发版发布到 `ghcr.io/wangkant/personagent`。各步骤详见[部署指南](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md#在服务器nas-或-docker-中运行)。

## 编程助手

**由编程助手代为安装。** 将下面这句话发送给能在你电脑上运行命令的 AI 编程助手。模型 Key 由你自己在本地页面中填写，不经过编程助手。

```text
读 https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md ，然后帮我把 personagent 装好并设置好
```

**编写代码时与角色对话。** Claude Code、Codex 和 DeepSeek Harness（`dsh`）均可连接你的角色，聊天和记忆与本地页面共用同一份：

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` 可将其移除；也可以在页面「连接平台」的「编程助手」中接入或移除。权限设置，以及让角色在一轮结束时发表一句评论的 `--react`，请参阅[使用手册](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#编程助手)。

## 更新与卸载

PyPI 上发布新版本时，页面会显示提示，并给出与你的安装方式对应的更新命令；在终端中，`personagent up`、`personagent chat` 和 `personagent doctor` 也会输出这条命令（使用源码 ZIP 时则给出发布页的链接）。如使用 pip 安装，更新命令为 `python -m pip install -U personagent`；使用 uvx 时并未安装任何东西，运行 `uvx personagent@latest` 即可启动新版本。其他安装方式的更新方法见使用手册的[各安装方式的更新与卸载](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#各安装方式的更新与卸载)。对于大多数安装方式，页面「应用」视图中的「更新并重新打开」可代为执行更新。设置、角色、已学到的内容和已连接的平台均会保留。

这些内容都保存在主目录中，与程序本身分开。主目录是 `~/personagent`（Windows 上是 `C:\Users\你的用户名\personagent`），以下情况除外：从源码 ZIP 或克隆运行时，主目录就是该文件夹；在已包含 `.env` 和 `persona.txt` 的文件夹中启动时，使用该文件夹；用 `--home` 或 `AGENT_HOME` 指定时，使用指定的文件夹。使用 Docker 时，主目录是 `personagent-data` 卷。页面「应用」视图中的「你的数据」会显示主目录的路径，并可直接打开。如需卸载，请按照使用手册中的[卸载 personagent](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#卸载-personagent)操作。

## 隐私

personagent 保存的所有数据都位于你本机的一个主目录中。你选择的模型服务商可以看到角色所回复的对话；personagent 每天向 pypi.org 查询一次是否有新版本（设置 `UPDATE_CHECK_ENABLED=false` 可关闭）。将角色接入真人聊天之前，请告知对方这是机器人，并征得其同意；哪些内容会发送至何处，[使用手册](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#隐私与知情同意)中均有列出。

## 文档

- [使用手册](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md)：设置、连接器、教导角色、「动态」视图和故障排查。
- [部署指南](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md)：实际运行所需了解的事项、费用，以及机器人不发言时的排查方法。
- [连接器协议](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-CN.md)：供自行编写连接器的开发者参阅。
- [工具脚本](https://github.com/wangkant/personagent/blob/main/docs/tools.zh-CN.md)：`tools/` 中的脚本，从克隆的源码运行时使用。
- [更新日志](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英文） · [贡献指南](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md)（英文） · [安全策略](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md)（英文） · [免责声明](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.zh-CN.md)

## 帮助与反馈

欢迎报告问题、提问和提出想法，再小的也欢迎。每一类都有对应的表单：请[新建 issue](https://github.com/wangkant/personagent/issues/new/choose)，再选择合适的一种。表单为英文。

- 功能无法正常使用：选「Bug report」。请写明版本（`personagent --version`）、安装方式，并附上 `personagent doctor` 的输出。如未安装，请在这两条命令前加上 `uvx`。
- 角色说错了话：选「Persona report」。请附上回复之前的几条消息、回复本身，以及它本该怎么说。
- 有想法，或希望增加某项功能：选「Feature request」，每个 issue 只写一项。
- 有疑问：选「Question」，也可以在[讨论区](https://github.com/wangkant/personagent/discussions)提问。
- 安全问题：请通过[安全公告表单](https://github.com/wangkant/personagent/security/advisories/new)私下报告，不要发在公开的 issue 中。

issue 中请勿包含 API Key 和令牌，粘贴的内容请先改掉其中的姓名和账号。回复失败时，本地页面中的聊天和终端中的 `personagent chat` 会尽量说明原因。提交 Bug report 之前，可以先在页面「应用」视图中点击「开始检查」（在终端中则运行 `personagent doctor`），并查看使用手册的[常见问题](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#常见问题)，通常就能找到原因；点击「复制结果」可将检查结果复制为文字，直接粘贴到报告中。机器人不回复时，请对照[机器人不发言](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md#机器人不发言)逐项排查。「应用」视图中还有使用手册、问题表单和讨论区的链接。[SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md)（英文）中也列出了同样的途径。

## 许可证

personagent 以 [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) 发布，© 2026 Qiankang (Kant) Wang：可免费使用、修改和分享，包括用于商业目的。`integrations/` 下的连接器采用 MIT 许可。1.4.0 及更早的版本以 MIT 许可发布，1.4.1 至 1.5.0 以 PolyForm Noncommercial License 1.0.0 发布。三张角色立绘采用 CC BY-NC-SA 4.0 许可，不可用于商业目的，署名见 [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md)。

## 致谢

- 其他聊天平台的接入依托 [AstrBot](https://github.com/AstrBotDevs/AstrBot)、[NapCat](https://github.com/NapNeko/NapCatQQ)、[Koishi](https://koishi.chat) 与 [satori-python](https://github.com/RF-Tar-Railt/satori-python)、[matrix-nio](https://github.com/matrix-nio/matrix-nio) 与 [mautrix 桥接](https://docs.mau.fi/bridges/)；微信连接依据腾讯的 [openclaw-weixin 协议说明](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md)。
- 从反应中学习借鉴了 [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415)、[Alexa self-learning](https://arxiv.org/abs/1911.02557) 和 [BlenderBot 3x](https://arxiv.org/abs/2306.04707)；世界书参考了 [SillyTavern](https://github.com/SillyTavern/SillyTavern) 的 World Info。
