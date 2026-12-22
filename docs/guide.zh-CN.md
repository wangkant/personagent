# personagent 使用手册

[English](guide.md) · 简体中文 · [繁體中文](guide.zh-TW.md) · [日本語](guide.ja.md) · [한국어](guide.ko.md) · [Español](guide.es.md) · [Français](guide.fr.md) · [Deutsch](guide.de.md) · [Português (Brasil)](guide.pt-BR.md) · [Русский](guide.ru.md)

[README](../README.zh-CN.md) 介绍 personagent 是什么，[简明入门](start.zh-CN.md)按页面逐步说明如何上手。本手册涵盖其余内容：安装、本地页面、终端命令、接入聊天平台、教导角色、查看「动态」、效果评测和问题排查。

## 目录

- [安装和主目录](#安装和主目录)：[各安装方式的更新与卸载](#各安装方式的更新与卸载)
- [本地页面](#本地页面)：[高级设置](#高级设置) · [「应用」页](#应用页)
- [先看演示](#先看演示)
- [终端命令](#终端命令)：[设置](#在终端中设置) · [连接平台](#在终端中连接平台) · [聊天](#在终端中聊天) · [只启动服务](#只启动服务)
- [自定义角色](#自定义角色)
- [接入聊天平台](#接入聊天平台)：[新对话需经批准](#回复对象新对话需经批准) · [personagent 直接连接的平台](#personagent-直接连接的平台) · [其他平台](#其他平台经托管的-astrbot) · [你自己运行的桥接](#你自己运行的桥接) · [主动发言](#主动发言)
- [工具](#工具)
- [编程助手](#编程助手)
- [其他软件](#其他软件)
- [教导角色](#教导角色)
- [记忆](#记忆)
- [动态](#动态)
- [效果评测](#效果评测)
- [工作原理](#工作原理)
- [隐私与知情同意](#隐私与知情同意)：[主目录中的文件](#主目录中的文件)
- [常见问题](#常见问题)
- [卸载 personagent](#卸载-personagent)
- [从 0.x 升级](#从-0x-升级)
- [项目状态和其他文档](#项目状态和其他文档)

## 安装和主目录

```sh
python -m pip install personagent
personagent
```

`personagent` 会打开[本地页面](#本地页面)。也可以通过以下方式安装或运行：

| 方式 | 命令 |
|---|---|
| 一行安装命令，无需预先安装 Python | Windows 上在 PowerShell 中运行 `irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 \| iex`；macOS 和 Linux 上运行 `curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh \| sh`。它会下载 uv，并用 `uv tool install` 安装 personagent，详见[简明入门](start.zh-CN.md#打开-personagent) |
| 不安装，直接运行 | `uvx personagent`（`uvx` 随 [uv](https://docs.astral.sh/uv/) 提供，uv 会自动下载合适的 Python） |
| 安装为常驻的 `personagent` 命令 | `uv tool install personagent` 或 `pipx install personagent` |
| Windows，使用源码 ZIP | 解压后双击 `start.bat` |
| 从源码 | `git clone https://github.com/wangkant/personagent.git`、`cd personagent`，然后 `python -m venv .venv`，再运行 `.venv/bin/python -m pip install -e .` 和 `.venv/bin/python -m persona_agent`（Windows 上是 `.venv\Scripts\python.exe`） |

支持 Python 3.10–3.14。`pip` 下载较慢时可添加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`。`start.bat` 会创建 `.venv`、安装依赖并打开同一个页面，首次运行时还会在桌面和开始菜单中添加 personagent 图标；`pyproject.toml` 中的依赖列表有变化时，它会重新安装依赖。

**主目录**存放设置（`.env`）、人设（`persona.txt`）、学到的内容（`runtime/`）和聊天平台（`platforms/`）。`platforms/` 中是托管的 AstrBot 和 `direct.json`，后者保存 personagent 直接连接的平台的凭据。personagent 按以下顺序选用第一个符合条件的文件夹：

1. 用 `--home 目录` 或环境变量 `AGENT_HOME` 指定的文件夹。`--home` 可放在命令之前或之后，例如 `personagent chat --home D:\bot`。使用该参数后，此后每条命令都须指定同一个目录。
2. 从源码运行时，仓库本身；解压源码 ZIP 后运行时，解压出的文件夹。
3. 当前文件夹，前提是其中同时包含 `.env` 和 `persona.txt`。
4. 用户目录下的 `personagent` 文件夹，即 `~/personagent`，首次设置时创建。Windows 上是 `C:\Users\你的用户名\personagent`，macOS 上是 `/Users/你的用户名/personagent`，Linux 上是 `/home/你的用户名/personagent`。

要确认正在使用哪个文件夹，可在本地页面打开「应用」：「你的数据」会显示其路径，并可直接打开。在终端中，`personagent doctor` 会在开头打印主目录（用户目录写作 `~`），`personagent run` 启动时也会打印，`personagent chat` 会打印其中 `runtime/trial/` 的路径。

如需用同一套安装运行多个角色，请为每个角色分别设置主目录。

下文的命令都写成 `personagent ...`。如未安装，请在命令前加上 `uvx`。从源码运行时改用 `.venv/bin/python -m persona_agent ...`（Windows 上是 `.venv\Scripts\python.exe -m persona_agent ...`），效果相同。

### 各安装方式的更新与卸载

PyPI 上有新版本时，页面、`personagent up`、`personagent chat` 和 `personagent doctor` 会给出适合当前安装方式的更新命令。更新前请先退出 personagent。更新和卸载程序都不会改动主目录，但源码 ZIP 和 Git 克隆例外：程序所在的文件夹同时也是主目录。

| 安装方式 | 更新 | 卸载程序 | 主目录（未另行指定时） |
|---|---|---|---|
| 一行安装命令，或 `uv tool install` | 再次运行安装命令，或运行 `uv tool upgrade personagent` | `uv tool uninstall personagent` | `~/personagent` |
| `pipx install` | `pipx upgrade personagent` | `pipx uninstall personagent` | `~/personagent` |
| `python -m pip install` | `python -m pip install -U personagent` | `python -m pip uninstall personagent` | `~/personagent` |
| `uvx`（不安装任何内容） | `uvx personagent@latest` | 无需卸载 | `~/personagent` |
| 源码 ZIP | 从[发布页](https://github.com/wangkant/personagent/releases)下载新版源码，手动替换程序文件，并保留文件夹中你自己的文件 | 删除该文件夹，主目录也随之删除 | 解压出的文件夹 |
| Git 克隆 | `git pull`，然后再次运行 `.venv/bin/python -m pip install -e .` | 删除该文件夹，主目录也随之删除 | 仓库本身 |
| [Docker](deploy.zh-CN.md#docker) | `docker compose pull && docker compose up -d` | `docker compose down` | 卷 `personagent-data`，即容器内的 `/data` |

使用 uvx 时，直接运行 `uvx personagent` 会继续启动 uv 此前下载的版本。加上 `@latest` 才会获取最新版本，例如 `uvx personagent@latest chat`。运行 `uv tool install personagent` 可安装为常驻命令，主目录不变。

大多数安装方式都可以在「应用」视图中直接完成更新，见[版本与更新](#版本与更新)。还需要清理的其他内容见[卸载 personagent](#卸载-personagent)。

## 本地页面

`personagent`（或 `personagent start`）会启动一个只有本机能访问的页面。在 Windows 上，页面在独立窗口中打开；在 macOS 和 Linux 上则在浏览器中打开，通过可选依赖 `app` 安装 [pywebview](https://pywebview.flowrl.com/) 后也可在独立窗口中打开（在 Linux 上会同时安装 Qt）。安装该可选依赖的命令取决于 personagent 的安装方式：

- 一行安装命令或 `uv tool install`：`uv tool install --python 3.12 "personagent[app]"`。一行安装命令安装的 personagent 不含该可选依赖，因此再次运行安装命令之后，需要重新执行这条命令。
- pipx：`pipx inject personagent pywebview`，在 Linux 上是 `pipx inject personagent "pywebview[qt]"`。
- pip：`python -m pip install "personagent[app]"`。
- uvx：用 `uvx --from "personagent[app]" personagent` 启动。

页面共有六个视图，均从侧栏打开。最上方是角色，名称下显示其状态，点击即进入「开始聊天」。「应用」「角色与设置」「退出」和版本号在侧栏底部。窗口较窄时，或用侧栏顶部的按钮收起后，侧栏只显示图标。各视图如下：

- 「开始聊天」：在页面上与角色一对一聊天。回复你的，就是为各个聊天平台服务的同一个 agent。在此对话中，你的身份是管理员。角色发送的表情包和图片会显示在对话中；已不再保存的图片，其位置会显示一条简短说明。角色在回复之后发送的消息，例如回复期间所发记忆命令的答复，或角色主动发起的消息，会在「开始聊天」视图打开时于数秒内显示。这两类内容都会保留在对话记录中。模型未作出回应时，页面会在回复的位置说明这一情况，密钥被拒绝或达到用量限制时还会说明原因，并提供「重新发送」。输入框中的「记忆命令」列出全部[记忆命令](#教导角色)，点击其中一条即可填入输入框。右上角「⋯」菜单中的「清除本页面的聊天记忆」会清除角色在本次对话及本页面此前对话中记住的全部内容，并开始新的对话；角色在已连接平台的聊天中记住的内容予以保留，此操作无法撤销。此功能依赖[「动态」](#动态)的数据。同一菜单中的「新对话」会开始新的对话，角色记住的内容仍然保留。
- 「动态」：角色所在的群聊和私聊、近期的发言、记住的内容以及学到的内容，见[动态](#动态)。
- 「连接平台」：将角色接入 QQ、微信、Telegram、Discord 和其他平台，见[接入聊天平台](#接入聊天平台)。页面底部的「编程助手」用于将角色接入本机的[编程助手](#编程助手)。
- 「演练」：播放预设脚本的演示，并提供一个模拟群聊，见[先看演示](#先看演示)。
- 「应用」：检查角色所依赖的服务，并提供运行日志、后台运行、版本更新和数据管理，见[「应用」页](#应用页)。
- 「角色与设置」：选择模型服务（OpenRouter、DeepSeek、硅基流动、阿里云百炼、智谱 GLM、月之暗面 Kimi、火山方舟、OpenAI、Google Gemini、Ollama，或其他兼容 OpenAI 接口的服务），填写 API 密钥，再选定名称和现成的性格。点击「验证并开始聊天」时，页面先用一个很小的请求测试密钥，测试通过才保存。选择 OpenRouter 时，也可点击「通过 OpenRouter 登录」获取密钥：浏览器显示 OpenRouter 的批准页面，批准后 OpenRouter 将浏览器送回本机页面的地址（`http://localhost:<端口>/signin/openrouter`），personagent 用这个一次性代码换取密钥，以同样方式测试后，与表单中的其他设置一同保存。密钥不会经过页面本身。密钥可用后，模型名称会列出该服务提供的模型（使用已保存的密钥读取 `<接口地址>/models`，保留五分钟）；不提供模型列表的服务，该栏保持原样。设置完成后，这里分为五个部分，每次显示一个：「模型」「角色」「更多功能」「工具」和「高级设置」。「角色」部分的「人设」框中显示的就是 `persona.txt`；点击「保存人设」会用新内容重启 agent，已学到的内容保留。在「更多功能」中可以开启联网搜索（默认使用免费的 DuckDuckGo，也可以填写 Tavily 的密钥）、识别图片，以及在选定的平台上偶尔主动发言；「工具」可添加 [MCP 服务器提供的工具](#工具)。最后一个部分是[高级设置](#高级设置)。

首次打开时，页面还没有侧栏，会依次询问三项：页面的显示语言、角色和模型。点击「全部设置」可离开这三个步骤，进入完整页面，其中「演练」和「应用」在设置模型之前即可打开。连接第一个平台之前，「开始聊天」中会显示一条「开始使用」提示。

再次运行 `personagent` 会将已打开的页面切换到前台。添加 `--browser` 改为在浏览器中打开，而不打开独立窗口；添加 `--no-browser` 则只打印链接，不打开任何窗口。在 Windows 上，`personagent shortcut` 会在桌面和开始菜单中添加图标，点击即可打开窗口，无需终端；`personagent shortcut --remove` 会删除该图标。「应用」视图也提供相同的操作。

PyPI 上发布新版本时，「开始聊天」视图会显示提示，并给出适合当前安装方式的更新命令，涵盖一行安装命令、pip、uvx、uv tool、pipx 和 Git 克隆；如通过解压源码 ZIP 安装，提示中给出的是发布页链接。终端中也会打印相同的命令，各安装方式的命令见[各安装方式的更新与卸载](#各安装方式的更新与卸载)。关闭提示后，同一版本不再显示，点击版本号下方的「新版本 N」可重新打开。`personagent up`、`personagent chat` 和 `personagent doctor` 也会给出提醒。页面、`up` 和 `chat` 在后台检查，每天最多访问 pypi.org 一次；`doctor` 在上次结果已超过一天时立即检查。设置 `UPDATE_CHECK_ENABLED=false` 可关闭检查。「应用」视图还可直接完成更新，见[版本与更新](#版本与更新)。

页面会在后台启动 agent 和已连接的平台，使用期间请保持页面窗口处于打开状态。无论是点击「退出」、按 Ctrl+C 还是直接关闭窗口，由页面启动的进程都会一并结束。有平台处于连接状态时，关闭窗口前会先询问。在 Windows 上，也可以设置为关闭窗口后继续运行，见[后台运行](#后台运行)。如果上次运行崩溃后留下了进程，下次启动时会先结束它们。

### 高级设置

设置好模型后，「角色与设置」的最后一个部分是「高级设置」。这里汇集了以前只能在 `.env` 中修改的设置，分为六组。每一项都是可选的，都有默认值，留空即使用默认值。

| 分组 | 设置 |
|---|---|
| 「回复、管理员与回复范围」 | 「回复消息」（`AGENT_ENABLED`）；「在以下群聊中暂停回复」（`ACCESS_PAUSED_GROUPS`）；角色对你的称呼和你与角色的关系（`ADMIN_NAME`、`ADMIN_RELATIONSHIP`）；「你的账号」（`ADMIN_IDS`）；「仅在以下群聊中回复」（`ACCESS_GROUPS`）；「允许私聊的其他用户」（`ACCESS_DM_USERS`）；「新对话需经批准的平台」（`ACCESS_APPROVAL_PLATFORMS`）。「从最近的聊天中选择」会列出「动态」中的用户和群聊，无需手动输入 ID。 |
| 「发言与回复风格」 | 「角色所在时区」（`PERSONA_TZ_OFFSET_HOURS`）；「群聊中仅在被点名时回复」（`CHAT_ONLY_WHEN_CALLED`）；「主动加入讨论前的消息数」（`CHAT_TRIGGER_COUNT`）；「主动发起对话的频率」，一次设定七项 `PROACTIVE_*` 时间参数；「回复风格」：emoji、三组符号和回复的最大长度，写入 `persona.card.json`。 |
| 「模型」 | 备用模型及其服务地址和密钥（`LLM_FALLBACK_MODEL`、`LLM_FALLBACK_BASE_URL`、`LLM_FALLBACK_API_KEY`）、「快速判断模型」（`LLM_JUDGE_MODEL`）和「私聊模型」（`LLM_DM_MODEL`）。备用模型在保存前会先经过测试。 |
| 「学习」 | `REACT_LEARN_ENABLED`、`REACT_LEARN_ADMIN_ONLY`、`REACT_ELICIT_ENABLED`、`PROMOTE_AUTO_ENABLED`、`PROMOTE_MIN_SPEAKERS`（1 或 2）、`PROMOTE_JUDGE_ENABLED`（由角色自行判断反应无法确定的内容）和 `PROMOTE_OBSERVE_MAX_DAYS`（观察中的内容在多少天内没有新的反应即被搁置）。「重新开始学习」会写入新的 `PERSONA_VERSION`，此前学到的内容不再使用，但不会被删除。 |
| 「记忆」 | `MEMORY_CALLS_PER_DAY`、`MEMORY_TIDY_EVERY`、`CHAT_CONTEXT_MESSAGES`、`MEMORY_PROMPT_CHARS`、`MEMORY_EPISODES_MAX`、`MEMORY_KEEP_RECENT` 和 `MEMORY_LOG_DAYS`，见[记忆](#记忆)。 |
| 「其他设置」 | `DASHBOARD_ENABLED`、`UPDATE_CHECK_ENABLED`、七项 `PROACTIVE_*` 时间参数、`CHAT_FOLLOWUP_WINDOW_S`、`REACT_*` 和 `PROMOTE_*` 的各项限值、`REACT_MODEL`、角色自行判断所用的模型、间隔和每轮数量（`PROMOTE_JUDGE_MODEL`、`PROMOTE_JUDGE_INTERVAL_S`、`PROMOTE_JUDGE_BATCH`）以及 `PERSONA_VERSION`。 |

「保存高级设置」只写入有改动的设置，`.env` 的其余内容保持不变；随后角色会重新启动，只改动 `UPDATE_CHECK_ENABLED` 时除外。关闭「回复消息」（`AGENT_ENABLED`）前会先询问。在「角色名称」中改名前也会先询问，因为新名称意味着新角色。「你的账号」「仅在以下群聊中回复」「在以下群聊中暂停回复」和「允许私聊的其他用户」中若有不指向任何账号的条目，「保存高级设置」会拒绝：不带前缀的条目必须是 QQ 号，冒号前必须是平台名称，例如 `telegram:-1001234567890`。

### 「应用」页

当有事项需要处理时，侧栏的「应用」上会出现红点：某项服务启动失败、某项设置使用旧名称或存在错误、某个平台连接失败，或上次检查未通过。视图顶部有三个链接：「使用指南」打开本指南，「反馈问题或提出建议」打开 GitHub 上的 issue 表单，「讨论区」打开 GitHub 上的讨论区。

**运行检查。** 点击「开始检查」，逐项检查角色所依赖的服务：用于群聊和私聊回复的聊天模型、联网搜索判断、反应判断、学习判断、回复复盘、图片理解、自我审查模型、记忆查找、联网搜索、QQ 桥接（NapCat）和学习记录。页面上私聊回复和群聊回复各占一行，背景设定、示例对话和屏蔽词文件也单独占一行（「背景设定、示例对话和屏蔽词」），未设置的服务收在「显示 N 项未设置的服务」之下。每一行模型检查都检测实际承担该项工作的模型。「联网搜索判断」检测判断模型（`LLM_JUDGE_MODEL`，未设置时依次使用备用模型和主模型）；若该模型未调用搜索工具，则判为失败，因为联网搜索将永远不会执行。「反应判断」检测 `REACT_MODEL`（未设置时使用判断模型），`REACT_LEARN_ENABLED` 关闭时跳过。「学习判断」检测角色用来判断反应无法确定之条目的模型（`PROMOTE_JUDGE_MODEL`，未设置时使用反应判断所用的模型），`PROMOTE_JUDGE_ENABLED` 或 `PROMOTE_AUTO_ENABLED` 关闭时跳过。「回复复盘」检测 `EVOLVE_MODEL`（未设置时依次使用 `EVAL_MODEL`、备用模型和主模型），`EVOLVE_AUTO_ENABLED` 关闭时跳过。这两行要检测的模型如已由前面某一行检测，则不再重复请求，该行沿用那一行的结果。「自我审查模型」在 `EVAL_ENABLED` 关闭时跳过。每项服务占一行，标为「正常」「异常」或「未设置」，上方的结论会指出需要处理的问题。角色正在运行时，由角色执行检查；否则通过单独的测试运行执行与 `personagent doctor` 相同的检查。每次检查会发送几条简短的请求，消耗少量模型服务额度。结果生成于一分钟内且设置未变更时，会直接沿用上次的结果。「复制结果」将结果复制为文本，可粘贴到反馈中，其中你的用户文件夹写作 `~`。这一部分还显示：

- 角色、AstrBot 或平台连接启动失败的原因，附日志中的相关记录，以及「查看日志」和「重新启动」；
- 「使用旧名称的设置」：1.0 版中已更名的设置。「重命名设置」的作用与 `personagent doctor --fix` 相同：先询问，把原文件另存为 `.env.bak`，如角色此前因此无法启动，则随后重新启动角色；
- 「平台连接」：personagent 直接连接的各个平台的状态，以及连接失败的原因；
- 「需检查的设置」：在 `.env` 中发现的问题，例如未填写模型密钥、personagent 无法识别的设置、空值或字节顺序标记（BOM）；
- 「运行日志」：`runtime/desktop/` 中各日志的最后若干行（角色、AstrBot、平台连接、下载与安装、本应用、演练和最近一次更新）。可识别的密钥和令牌已隐藏，但其中可能包含聊天内容。「显示更多行」最多显示 200 行，「打开日志文件夹」可直接打开该文件夹。

**模型用量。** personagent 根据模型服务返回的用量信息，按模型、按日统计自身发出的每一次模型请求：请求次数、Token 数，以及服务方提供时的费用（如 OpenRouter）。「应用」视图显示今日与近 7 日的用量，并按用途（如回复、学习、整理记忆、启动时检查模型）列出今日的请求次数；`personagent doctor` 输出合计数据，`doctor --json` 以 `model_use` 字段给出。统计保存在 `runtime/model_usage.json` 中，保留 8 天。该文件在后台写入，每 5 秒最多一次，personagent 停止时再写入一次，因此统计不会延迟回复。一次请求即对模型服务的一次调用，一条消息通常会产生多次请求：回复本身，有时还有是否联网搜索的判断、群聊中是否发言的判断，以及之后对回复所获反应的评判。角色每次启动（包括保存设置后的重新启动）都会增加一次模型检查。强制结束进程（包括在 Windows 上退出应用）可能丢失最后 5 秒的统计。`personagent chat` 和模拟群聊的请求不计入这份统计：它们的用量单独记在 `runtime/trial/` 中，「应用」视图和 `doctor` 都不显示。`personagent doctor` 自身发出的测试请求也不计入。

#### 后台运行

此功能仅在 Windows 的应用窗口中提供。勾选「关闭窗口后继续运行」后，关闭窗口时 personagent 会收纳至屏幕右下角通知区域的图标中，角色继续回复消息。通过该图标的菜单可以重新打开或退出 personagent，双击图标也可重新打开。「立即转入后台」会立即隐藏窗口。勾选此项后，`personagent start --background` 会直接在后台启动 personagent，不显示窗口。

#### 版本与更新

这一部分显示当前运行的版本和上次检查的时间。「检查更新」会立即向 pypi.org 查询，即使每日检查已关闭也是如此。有新版本时，点击「更新并重新打开」并确认后，personagent 会关闭，运行与当前安装方式对应的更新命令，然后重新打开。整个过程约需一分钟，期间角色不会回复消息。从 Git 仓库运行的副本会先执行 `git pull --ff-only`，再执行 `pip install -e`。更新失败时，会重新打开原版本，可通过「查看日志」了解原因。以下四种情况无法在应用内更新，页面会改为给出命令或发布页链接：

- 解压源码 ZIP 得到的副本，需要手动用新版源码替换；
- 通过 uvx 运行的副本，下次用 `uvx personagent@latest` 启动时会自动获取新版本；
- 找不到安装时所用的工具（`git`、`uv` 或 `pipx`）；
- 包含本地修改的 Git 仓库。

#### 本机与你的数据

- 「桌面和开始菜单图标」（仅 Windows）：「添加图标」和「删除图标」的作用与 `personagent shortcut` 相同。通过 uvx 运行的副本位于临时文件夹中，无法添加图标。
- 「登录 Windows 后自动启动 personagent」会在「启动」文件夹中添加快捷方式。如已设置为后台运行，登录后只在通知区域显示图标，不打开窗口。
- 「你的数据」可以打开 personagent 文件夹、人设文件、运行日志、记忆和学到的内容、表情包文件夹，以及存放自定义背景设定、示例对话和屏蔽词的 `data/` 文件夹。
- 「立即备份」把数据保存为一个 zip 文件，可存放在桌面、「文档」或主目录中的 `backups` 文件夹。文件包含设置和 API 密钥、人设、角色图片、记忆和学到的内容、背景设定文件、工具服务器（`mcp.json`）、表情包以及平台登录信息，不包含运行日志和已下载的组件。请妥善保管该文件。其中的记忆包括最近 72 小时的近期消息（`runtime/recent.json`）和等待反应的回复，二者都含聊天原文；聊天记录（`runtime/log/`）和本页面自己的聊天从不放入备份。
- 「从备份恢复」列出上述三处的备份。点击「恢复」并确认后，角色会暂停运行，当前数据先另行备份，再替换为备份中的数据，本页的聊天记录也会清空。备份中不含聊天记录，因此磁盘上现有的聊天记录予以保留。
- 「清除与重置」中的操作都会先在 `backups` 文件夹中备份，执行期间角色暂停运行。「清除记忆」删除角色记下的关于每个人的信息、学到的说法及其修改记录、演练数据和本页的聊天记录，设置、人设、已连接的平台、[新对话的批准记录](#回复对象新对话需经批准)和表情包保留。「全部重置」将 personagent 恢复到首次打开时的状态：删除设置和 API 密钥、人设、角色图片、记忆和学到的内容、工具服务器（`mcp.json`），并断开所有平台；表情包、`data/` 文件夹和已下载的 AstrBot 保留。

## 先看演示

`personagent demo --lang zh` 演示三个场景，无需密钥，约一分钟即可看完：角色在群聊中跳过哪些消息及其原因；角色如何从一次纠正中学习；陌生人试图向角色植入指令为何会失败。如只查看一个场景，请指定场景名：`quiet`、`teach` 或 `troll`，例如 `personagent demo teach --lang zh`。其他语言请改用对应的代码，例如 `--lang ja`。

以下是 `teach` 的节选。模型的台词是预先编写的，学习记录和晋升规则运行的是真实代码：

```text
  小林：小夏，部署又挂了
  小夏：看过日志没？先回滚，再对比一下配置
  小林：小夏，我就是吐槽一下
      判定：否定，采信：「小林只是在抱怨，并非寻求解决办法」
      学习记录：仅否定（指出回复不当，但未给出替代说法）
      小夏对小林的下一条回复将计为第二次回复
  小夏：懂，今天也太倒霉了
  小林：哈哈是啊，谢谢小夏
      判定：正面，采信：「小林认同第二次回复并表示感谢」
      学习记录：弱（笑声或致谢不足以单独促成任何改动）
      学习记录：小林接受了第二次回复，记为强（小林是原回复的对象）

  改写：「看过日志没？先回滚，再对比一下配置」->「懂，今天也太倒霉了」
    [x] 一致的反应 2/2 条
    [x] 强反应 1/1 条
    [x] 来自同一聊天
    [x] 参与成员 1/1 人（PROMOTE_MIN_SPEAKERS）
    [x] 无相反证据，也无其他改写
    已生效：2 条一致的反应，其中 1 条为强，来自同一聊天
```

该场景在纠正前后各发送一次同一句话：有人说电脑在演示途中死机。纠正之前，小夏急于给出解决办法；纠正之后，小夏会先表示同情。

即使配置了密钥，演示也默认使用预先编写的脚本，因此不联网、不产生费用，每次结果相同。如需使用你自己的模型运行，请添加 `--online`；这会消耗 token，且每次结果可能不同。

本地页面的「演练」视图播放同样的三个场景。在「演示」中选择一个场景，点击「播放」。每一步都会显示成员和角色的发言、角色保持沉默或主动参与的原因、对反应的判定，以及学习检查清单。

同一视图中的「模拟群聊」是页面版的 [`personagent chat`](#在终端中聊天)，需要先设置模型。「发言身份」决定下一条消息由谁发出：你（管理员），或三位虚构成员之一。点击某条消息上的「查看原因」，可以看到角色回复或保持沉默的原因、从中学到的内容以及用到的已学内容。「回复」会引用角色的某条发言，下一条消息即算作对它的反应。「查看已学内容」列出在模拟群聊中学到的内容。模拟群聊的状态保存在 `runtime/trial/` 中，与 `personagent chat` 使用同一个文件夹，不会影响真实聊天。「重置模拟群聊」会删除这些状态。

## 终端命令

页面上的功能均可在终端中完成，适合服务器和脚本。

| 命令 | 作用 |
|---|---|
| `personagent start` | 打开本地页面（加 `--terminal` 改用终端菜单） |
| `personagent init` | 设置主目录；`--terminal` 在终端中问答，`--no-input` 不提问，只按参数配置 |
| `personagent chat` | 在终端中模拟群聊 |
| `personagent demo` | 上面的演示 |
| `personagent run` | 只启动服务，供你自己运行的连接器使用 |
| `personagent up` | 一起启动服务、personagent 直接连接的平台和托管的 AstrBot（加 `--page` 同时提供页面） |
| `personagent page password` | 设置其他设备登录页面所用的密码（`--random` 生成一个新密码并只显示一次） |
| `personagent service install` | 使 `personagent up` 在重启后继续运行（另有 `restart`、`remove`、`status`；`--dry-run` 只打印将执行的操作） |
| `personagent connect <平台>` | 连接一个 [personagent 直接连接的平台](#在终端中连接平台)（`--remove` 断开连接）；不指定平台时列出这些平台 |
| `personagent connect astrbot` | 连接 AstrBot（`--install` 下载托管的 AstrBot，`--start` 启动它） |
| `personagent connect claude-code`、`personagent connect codex`、`personagent connect dsh` | 将角色接入[编程助手](#编程助手)（前两者可用 `--react` 让角色在一轮结束时发言，`--remove` 撤销） |
| `personagent tools` | [MCP 服务器提供的工具](#工具)：`list`、`add`、`remove`、`check`、`call`、`set` |
| `personagent mcp` | 编程助手启动的 MCP 服务，无需手动运行 |
| `personagent doctor` | 检查配置及其依赖的每个服务 |
| `personagent learned` | 查看角色学到的内容和仍在观察的内容，并可在需要时介入 |
| `personagent memory` | 列出角色记住的内容，删除某一项或将其恢复 |
| `personagent access` | 列出[等待批准的新对话](#回复对象新对话需经批准)，并按代码批准或拒绝（`approve`、`admin`、`decline`、`undo`、`policy <平台> approve\|open`） |
| `personagent eval` | 评测开口时机、人设、学习效果和记忆 |
| `personagent character` | [导入角色卡](#角色卡与草稿)（`import 文件`）、将角色保存为角色卡（`export 文件.png` 或 `.json`），或根据描述起草人设并输出（`draft "……"`） |

每条命令都支持 `--help`。

### 在终端中设置

`personagent init --terminal` 的问题和页面相同。先选择语言，之后全程使用所选语言，每个术语都附一句解释：

- **AI 服务。** 预设与页面一致，默认为 OpenRouter 的 `openrouter/free`，每次请求会交由其某个免费模型处理。该密钥不收费。通过「通过 OpenRouter 登录」（或终端中的代码登录）获得的密钥是一个名为 `personagent` 的普通 OpenRouter 密钥：它与填写的密钥一样保存在 `.env` 中，在 [openrouter.ai/keys](https://openrouter.ai/keys) 删除之前可以使用该账户的余额，但免费模型无需余额。限额为每分钟 20 次、每天 50 次，累计购买至少 10 credits 后为每天 1000 次。所有模型调用均计入限额，不仅限于回复，每日额度在 UTC 零点重置。额度用完后，角色会说明暂时无法回答，原因记录在 `runtime/desktop/agent.log` 中；这种情况以及模型调用失败的其他原因，见[常见问题](#常见问题)。每次使用的模型可能不同，因此角色的语气不如固定模型稳定，部分免费服务商也会保留收到的内容。如需更稳定的角色，可使用同一个密钥改用付费模型。如果无法连接 OpenRouter，可使用同样免费的智谱 `glm-4.7-flash`。使用 Ollama 时，请填写一个已下载的模型，无需密钥。
- **API 密钥。** 默认隐藏输入，也可选择显示；重新配置时选择显示，还可核对已保存的密钥。填写后会发送一个很小的请求进行测试。测试失败时，会显示请求的地址、HTTP 状态码和可能的解决办法。
- **角色。** 先设定名字（中文默认为小夏），再从七个现成性格中选择一个：冷面损友、温和的倾听者、游戏伙伴、爱书人，以及社区中已流行的三个形象：DeepSeek 鲸鱼娘、GPT 娘（白龙）和 Claude 娘（豪门圣女）；也可以先使用一个朴素的角色，以后自行编写。选择后三者之一且未自行命名时，角色即使用该形象的名字：GPT娘、DeepSeek娘或 Claude娘（英文等语言为 GPT-chan 等，日文为 GPTちゃん 等，韩文为 GPT쨩 等）；本地页面会显示其动态立绘。自行编写人设后，在「角色与设置」中点击立绘只更换头像。该处的「使用自己的图片」可选择不超过 2 MB 的 PNG、JPEG 或 WebP 图片，保存在主目录的 `avatar.png`（或 `.jpg`、`.webp`）中，仅在本地页面显示。
- **聊天平台。** 可选，首次设置时可以跳过此步骤。设置过程会列出 personagent 直接连接的十个平台，设置完成后可使用 [`personagent connect <平台>`](#在终端中连接平台) 连接。其他平台可在此步骤中连接 AstrBot；如尚未安装，也可先自动下载并安装。见[你自己运行的桥接](#你自己运行的桥接)。

如需跳过问答直接完成配置（例如在脚本中），运行 `personagent init --no-input` 并带上以下参数：

| 参数 | 作用 |
|---|---|
| `--provider` | 模型服务：`deepseek`、`siliconflow`、`bailian`、`zhipu`、`moonshot`、`ark`、`openrouter`、`openai`、`gemini`、`ollama`、`other` |
| `--base-url` | 服务的 API 地址（`--provider other` 时必填） |
| `--model` | 模型名，默认使用该服务预设的模型 |
| `--key-env 变量名` | 从该环境变量读取 API 密钥。在新主目录上，该密钥或 shell 中的 `LLM_API_KEY` 都须配合 `--provider` 或 `--base-url` 使用，以指明其所属服务商 |
| `--name` | 机器人的名字 |
| `--lang` | 语言代码：`en`、`zh`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt-BR` 和 `ru`，默认跟随系统语言 |
| `--persona` | 现成性格：`dry-wit`（冷面损友）、`warm-listener`（温和的倾听者）、`gamer`（游戏伙伴）、`bookworm`（爱书人）、`chatgpt`（GPT 娘（白龙））、`deepseek`（DeepSeek 鲸鱼娘）、`claude`（Claude 娘（豪门圣女））、`template`（朴素的起步角色）；只在 `persona.txt` 尚未修改时写入 |

`personagent init --help` 也列出了这些参数。如果不在终端中运行，且未带任何参数，`personagent init` 会提示已跳过问答，并以退出码 2 结束，脚本可以据此判断没有完成任何配置。

### 在终端中连接平台

`personagent connect <平台>` 无需页面即可连接一个 [personagent 直接连接的平台](#personagent-直接连接的平台)。平台可以是 `qq`、`wechat`、`telegram`、`discord`、`matrix`、`twitch`、`irc`、`zulip`、`vk` 或 `stoat`。该命令显示与「连接平台」相同的操作步骤，逐项询问所需内容，先经平台核验，再以与页面相同的格式保存，页面随后也会显示该平台已连接。平台拒绝时，命令会说明原因，不保存任何内容。不指定平台时，`personagent connect` 列出这十个平台及各自是否已连接。

- QQ 和微信会在终端中显示二维码，请用手机扫描。QQ 也可以改为填写你所创建机器人的 AppID 和 AppSecret。如无法扫描终端中的二维码，请改在 personagent 窗口中连接该平台；命令会给出打开窗口的方法。
- Twitch 会显示一个链接和一个代码。请在已登录角色 Twitch 账号的浏览器中打开该链接，核对页面显示的代码一致后批准登录。命令会一直等待，直至登录获得批准。
- 每一项内容也都可以作为参数提供，例如 `--telegram-token` 或 `--irc-server`，`personagent connect --help` 列出全部参数。以参数形式提供的内容可能保留在 shell 的历史记录中。加 `--no-input` 时命令不进行任何询问；缺少必填项时，命令会指出对应的参数，并以退出码 2 结束。
- `--remove` 断开该平台的连接，并删除已保存的信息。
- 首次连接的平台会要求[新对话经批准](#回复对象新对话需经批准)后才回复；命令会说明这一点，并给出关闭批准的命令 `personagent access policy <平台> open`。

personagent 运行期间，该连接保持有效。`personagent up` 会启动 personagent 及其已连接的平台；如 personagent 已在运行，请重新启动。在 `personagent start --terminal` 的菜单中，选项 3 用于连接这些平台，选项 5 用于启动 personagent 及已连接的平台。

### 在终端中聊天

`personagent chat` 会开启一个与角色的模拟群聊。普通消息即为群聊消息，试用会说明角色此次是否接话及其原因；消息中包含角色的名字即为点名：

```text
小林> 今晚有人一起吗？
  （小夏未发言：未被点名，已累计 1/4 条消息）

小林> 小夏，部署又挂了
  小夏 > 看过日志没？先回滚，再对比一下配置
```

| 输入 | 作用 |
|---|---|
| `/reply <内容>` | 引用角色的上一条回复，算作一次可供学习的反应 |
| `/as 阿杰 <内容>` | 以另一位成员的身份发言：`/as 阿杰 小夏，今晚有空吗` |
| `/admin <内容>` | 以管理员身份发送消息：`/admin 小夏，今天过得怎么样` |
| `/why` | 查看角色上一条回复的依据，以及学习记录中关于该回复的记录 |
| `/learned` | 查看角色在该聊天中学到的内容 |
| `/reset` | 清空聊天记录和试用期间学到的内容 |
| `/help` | 再次显示这些命令 |
| `/quit` | 退出 |

`/as` 和 `/admin` 同样遵循群聊规则，如需角色回复，须在消息中包含其名字。未点名且不足 4 个字符的短句不计入插话的条数。[记忆命令](#教导角色)在这里同样可用。

| 参数 | 作用 |
|---|---|
| `--name 小林` | 你在聊天中的名字 |
| `--admin` | 每句话都以管理员身份发出 |
| `--dm` | 改为一对一私聊 |
| `--lang 代码` | 临时切换语言，例如 `--lang ja`；默认跟随 `.env` 中的 `AGENT_LANG` |
| `--trigger N` | 累计多少条消息后才考虑插话（试用默认 4 条） |

试用运行的是真实的开口判断、输出校验、记忆命令和学习流程，只是门槛更低：累计 4 条消息就考虑插话，正式运行时是 30 条（`CHAT_TRIGGER_COUNT`）。试用中学到的内容存放在主目录的 `runtime/trial/` 中，与正式运行的机器人分开，`personagent learned` 看不到这些内容，`/reset` 会将其清空。试用不经过白名单，也不会真正发送消息；自评分、看图、事后追问和主动发言都处于关闭状态。

模型调用失败时，会打印一行错误信息，说明应检查的内容：

```text
小林> 小夏，在吗
  [错误：模型服务拒绝了该密钥或账号 (HTTP 401)；请检查 LLM_API_KEY，然后运行 `personagent doctor`]
```

### 只启动服务

`personagent run` 只启动连接器所连接的服务，地址是 `http://127.0.0.1:8080`。启动时会打印版本、地址、主目录，以及 agent 是否已开启。`--host` 和 `--port` 可以覆盖 `SERVER_HOST` 和 `SERVER_PORT`。自行运行连接器时，请使用此命令。

`personagent up` 不打开浏览器，将服务和所有已连接的平台（在页面上连接的、用 `personagent connect <平台>` 连接的，或用 `connect astrbot --install` 安装的）一并启动，按 Ctrl+C 全部停止。各进程的日志位于主目录的 `runtime/desktop/` 中。

在服务器或 NAS 上，`personagent up` 还可以同时提供页面：用页面密码登录后，即可在手机或另一台电脑上完成设置并日常管理；`personagent service install` 使其在重启后继续运行，官方 Docker 镜像则同时具备这两项。三者的用法以及安全访问页面的方式，见[在服务器、NAS 或 Docker 中运行](deploy.zh-CN.md#在服务器nas-或-docker-中运行)。

## 自定义角色

主目录中的 `persona.txt` 定义了该角色。可在页面的「人设」框中修改，也可以用任意编辑器修改后重启。请写明角色的身份、平时的说话方式，以及在你关注的场景中会如何行事。与其要求模型“自然一点”，不如写几条具体的习惯：

```text
你叫小夏，在群里和熟人闲聊。喜欢电影和做饭，说话直接，偶尔开玩笑。

平时回复一两句；别人认真问问题时，可以多解释一点。
朋友抱怨时先听他说，不急着列解决办法。
遇到没看过的电影就说没看过，不编观后感。
```

在页面上选择现成性格会替换 `persona.txt`。你自己编写的人设会先复制为 `persona.txt.bak`，并在旁边另存一份带日期的副本（如 `persona.txt.20261115-123456.bak`），之后再次替换也不会覆盖它。

修改 `persona.txt` 不会丢失已学到的内容。修改 `PERSONA_NAME` 或 `PERSONA_VERSION` 则相当于换了一个新角色，旧角色学到的内容不再适用。

`AGENT_LANG` 可以是 `en`、`zh`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt-BR` 和 `ru`。它决定起步人设、终端中的设置、试聊和演示、`--help` 和 `doctor`、记忆命令和固定回复的语言。内置背景设定、示例对话、屏蔽词和校验规则只有中文和英文两种：`zh` 和 `zh-TW` 使用中文文件，其他语言均使用英文文件。内置中文背景设定的条目内容是写给模型的英文说明，只有关键词是中文。它不会翻译你的人设。全部设置见 [.env.example](../.env.example)（英文注释）。

本地页面右上角的语言菜单有 English、简体中文、繁體中文、日本語、한국어、Español、Français、Deutsch、Português (Brasil) 和 Русский。它只改变页面的显示语言，浏览器会记住你的选择。角色自身的语言在「角色与设置」的「角色」部分，通过「角色使用的语言」选择，并保存为 `AGENT_LANG`。角色会使用聊天中的语言回复，提示词是中文和英文。[记忆命令](#教导角色)和少数固定回复不经过模型，十种语言均可使用。

**示例对话、背景设定、屏蔽词。** 要替换随包附带的某个文件，在主目录的 `data/` 里放一个同名文件即可；未替换的文件继续使用 personagent 自带的版本。

| 文件 | 内容 |
|---|---|
| `data/examples.<lang>.jsonl` | 示例对话：供模型模仿的对话 |
| `data/feedback.<lang>.jsonl` | 原回复与更好版本的配对 |
| `data/lorebook.<lang>.json` | 背景设定：提到关键词时加入上下文的资料 |
| `data/output_filter.<lang>.json` | 屏蔽词：正式回复的替换和拦截规则 |
| `persona.card.json` | 可选的别名，以及 emoji、字符集和长度设置，例如 `{ "aliases": ["小夏夏"], "reply_style": { "emoji": true, "max_chars": 320 } }`。`aliases` 中的别名与名字一样可以点名角色。名字匹配时不区分大小写、全角字母和重音符号，因此 `sofia` 也能点名 Sofía。在消息中，ñ、ã、õ 和 й 视为独立的字母，因此 `niña` 不会点名名为 Nina 的角色；角色自己名字中的这类符号则可以省略，因此 `nina` 也能点名 Niña。名字出现在更长的词语内部时不算点名：片假名名字出现在更长的片假名词语中，或韩文名字出现在词语中间，都不会点名角色。设置 `"emoji": true` 后，角色可按自身习惯使用表情符号；`max_chars` 低于 800 时，会作为长度上限告知模型 |

文件名中的 `<lang>`：简体中文和繁体中文为 `zh`，其他所有语言均为 `en`。放在 `data/` 中的文件会整体替换内置的同类文件，新放入的文件在角色重启后生效。「应用」页把这些文件称为「背景设定、示例对话和屏蔽词」。各文件的格式和最简示例如下：

- 背景设定（`lorebook.<lang>.json`）：最近 10 条消息中出现某个条目的任一 `keywords` 时，该条目会加入提示词。`keywords` 和 `content` 为必填项；`name` 可省略；`priority`（默认 100）决定条目的先后，每轮最多加入 5 条。

  ```json
  {"entries": [
    {"name": "健身房", "keywords": ["健身房", "山洞"], "content": "群里把五道口那家健身房叫作山洞。", "priority": 100}
  ]}
  ```

  在「角色与设置」的「角色」部分，「背景设定」中可以查看正在使用的条目，并添加、编辑和删除条目。「导入文件」支持上述格式的文件和 SillyTavern 导出的 World Info 文件，已停用的条目以及缺少关键词或内容的条目将被跳过。首次保存修改时，内置背景设定会复制到 `data/lorebook.<lang>.json`；「恢复内置背景设定」会将该文件改名为 `.bak`，并在旁边另存一份带日期的副本（如 `lorebook.zh.json.20261115-123456.bak`），之后再次恢复也不会覆盖它。该部分还会显示你自己的屏蔽词和示例对话文件是否正在使用，或哪个文件无法读取；`personagent doctor` 在三类文件都能读取时将其逐一列出，否则只指出无法读取的文件。
- 屏蔽词（`output_filter.<lang>.json`）：每个 `pattern` 是一个 Python 正则表达式，匹配时不区分大小写。`"action": "reject"` 会丢弃整条回复，不发送任何内容；`"replace"` 会用 `replacement` 替换匹配到的部分，再发送其余内容。

  ```json
  {"filters": [
    {"name": "客服开场", "pattern": "^(您好|你好)[！!，,。\\s]*(请问)?有什么(可以)?(帮|为)您", "action": "reject", "reason": "客服式开场"},
    {"name": "破折号", "pattern": "——", "action": "replace", "replacement": "，"}
  ]}
  ```
- 示例对话（`examples.<lang>.jsonl`）：每行一个 JSON 对象，回复之前的消息写在 `context` 中，每条的格式为 `名字: 内容`。

  ```json
  {"scenario": "朋友分享视频", "context": ["阿强: 史上最离谱的泡面做法"], "reply": "半夜看做饭犯罪现场，你也是有点东西"}
  ```

**人设长度与 `[style]` 块。** 「人设」框最多可填写 16000 个字符；每次回复都会发送完整人设，人设越短费用越低。`persona.txt` 中的 `[style]` 块可调整私聊中的六条规则，对群聊不起作用。每行的格式为 `名称: 取值`。未列出的取值会保留默认值（即下文各项中的第一个），并记入日志：

```text
[style]
length: medium
vent: ask
[/style]
```

各项名称和取值为：`length`（short、medium、long）；有人倾诉时的 `vent`（hold、ask、solve）；有人请求推荐时的 `recs`（ask_back、offer）；`good_news`（cheer、deadpan）；关于语气词的 `particles`（capped、free、none）；`fatigue`（stock、own）。

**识别图片。** 如需让角色识别图片，请配置 `VISION_MODEL`、`VISION_API_KEY` 和 `VISION_BASE_URL`，或在页面「更多功能」中开启「识别图片」。所选模型无法读取图片时，页面会在保存时说明。角色看不到的图片（未开启识图或识图失败），无论在群聊还是私聊中，都会标明为看不到的图片，角色会询问内容，而不会凭空描述。语音、视频、文件和转发的消息会按其实际类型交给角色；平台提供语音转写时，一并附上转写文字。转发消息中的文字视为被转发者的话：其中的名字不算点名，也不会执行记忆命令。提及他人时，角色看到的是对方自己设定的名字；这个名字不算发送者的话，既不会点名角色，也不会构成命令。

### 角色卡与草稿

**用一句话起草。** 在「人设」框上方用一两句话描述角色，再点击「生成草稿」。personagent 会向你的模型服务发送一次请求（在「应用」页的模型用量中计为「起草人设」），并将草稿填入框中：以角色使用的语言写成，内容是具体的习惯。点击「保存人设」之前，草稿不会保存；「恢复之前的内容」可恢复框中原有的文字。在终端运行 `personagent character draft "一位退休的灯塔看守人，热爱填字游戏"` 会输出一份草稿，不保存任何内容。

**导入角色卡。** 「人设」框下方的「角色卡」支持 Tavern 角色卡，即 SillyTavern 和各类角色卡分享网站使用的格式：PNG 角色卡（V2 的 `chara` 或 V3 的 `ccv3` 数据，两者都有时以 V3 为准）、JSON 角色卡（V1、V2 或 V3）以及 CHARX 文件。查看预览之前不会做任何更改；预览逐项列出各部分，每部分都有一个复选框：

- 名称：角色卡中的名称成为 `PERSONA_NAME`，V3 的别名会加入 `persona.card.json` 的 `aliases`。角色学到的内容会保留，但只在学到这些内容时所用的名称下适用，因此改用新名称后会重新开始学习；改回原名即可恢复。对人和聊天的记忆在两种情况下都会保留。
- 人设：由角色卡中的描述、性格、情境和说明（system prompt 与 post-history instructions）合成；`{{char}}` 和 `<BOT>` 替换为名称，`{{user}}` 和 `<USER>` 替换为高级设置中的「角色对你的称呼」，未填写时为「用户」。可在预览中修改。无法替换的占位符会逐一列出。角色卡中的说明放在最后一部分并加以标注：这些说明原本为角色扮演程序编写，常要求旁白或用星号标注动作，可酌情删除。「人设」框最多可填写 16000 个字符；每次回复都会将完整人设发送给模型，人设越长，每次回复的费用越高。
- 示例对话：角色卡中的 `mes_example` 写入 `data/examples.<lang>.jsonl`，与你自行放入的文件一样，整体替换内置示例对话。
- 背景设定：角色卡中的背景设定经由「背景设定」部分「导入文件」的同一套流程导入，跳过条目的原因也相同；按正则表达式匹配的条目同样跳过。写入 `data/lorebook.<lang>.json`。
- 图片：PNG 图片本身或 CHARX 中的主图标成为角色自己的图片，必要时缩小。

角色卡中的开场白（`first_mes` 和备选开场白）会显示，但不使用：角色没有固定的开场白，会以自己的方式开始对话。你编写的人设以及你自己的示例对话和背景设定文件，在被替换前会保留为 `.bak` 文件，并另存一份带日期的副本。读取角色卡时，各项大小均有上限：单个文件不超过 16 MB，角色卡文字不超过 2 MB，PNG 数据块和压缩包成员数量有限，成员路径不得指向压缩包之外，图片不超过 4000 万像素。角色卡中的链接一律不会下载。在终端运行 `personagent character import 文件` 效果相同：先输出预览，询问后才做更改；`--yes` 可跳过询问，`--only name,persona` 只导入部分内容。

**保存为角色卡。** 「保存为 PNG 角色卡」或「保存为 JSON 角色卡」会将角色以 V2 角色卡的形式（PNG 中同时附带 V3 数据）保存到桌面或文档文件夹，包括名称和别名、人设、你自己的示例对话和背景设定文件，以及图片（你自己的图片；没有时使用所选立绘；再没有时使用纯色方块）。不包含 API 密钥、记忆、角色学到的内容以及聊天中他人的名字；「角色对你的称呼」写为 `{{user}}`。重新导入该角色卡会得到同一个角色。在终端运行 `personagent character export 文件.png` 效果相同。

## 接入聊天平台

在本地页面打开「连接平台」，选择一个平台。页面只要求填写从平台后台复制的几项内容。保存前，页面会先向平台核对，然后启动连接，再等待几秒确认平台已接受。平台拒绝时，页面会给出提示，不保存任何内容。已连接的平台列在页面上方，可以重新设置或断开；之后每次打开页面或运行 `personagent up`，它们都会自动启动。在没有显示器的电脑上，可在终端中使用 `personagent connect <平台>` 连接 personagent 直接连接的平台，见[在终端中连接平台](#在终端中连接平台)。

```text
聊天平台  ⇄  连接器  ⇄  personagent  ⇄  模型接口
```

连接器负责登录平台，把每条消息转交给 personagent，再把回复发回平台。连接器分为三类，在下一节之后分别介绍。

### 回复对象：新对话需经批准

在页面上或使用 `personagent connect <平台>` 连接的平台，默认要求新对话经批准后才回复。在这些平台上，角色只回复你以及你批准过的人和群聊；其他人发来的消息不会交给模型回复。私聊机器人的人会收到一条以角色语言写成的固定消息，说明需经其管理员批准，并附有一个六位代码；无论对方发送多少条消息，这条消息每天最多发送一次。在未经批准的群聊中，角色不发言；有人在群中点名角色时，角色每天最多说明一次该群聊尚未获其管理员批准。

每条申请都会显示在「连接平台」中已连接平台的下方，包括名称、平台为该对话分配的编号、时间和首条消息，侧栏「连接平台」旁的圆点会变为琥珀色。「批准」后，角色从下一条消息起回复该对话，无需重新启动。「拒绝」后，无论采用哪种方式，该对话都不会得到回复，也不会再次提出申请。对于私聊，「这是我」会将该账号设为你在此平台上的管理员账号，无需查找自己的编号即可成为管理员：它要求输入角色发到你本人对话中的代码，只有能查看该对话的人才知道这个代码，因此冒用你名字的陌生人无法冒充你。在该平台尚无管理员时，此按钮排在最前。在 IRC 上，未在网络服务中登录身份的发送者（昵称前显示 `~`）可以批准，但不能设为管理员，因为任何人都可以使用该昵称。申请在三天后过期。每个平台最多保留二十条私聊申请和十条群聊申请，因此即使大量陌生人发来消息，机器人也不会随之大量发送消息；在该平台尚无管理员时，新的私聊仍会收到代码，并替换最早的一条申请，列表已满时页面会给出提示。陌生人写的任何内容都不会交给模型。

已批准和已拒绝的对话保存在运行目录的 `approvals.json` 中，与回复设置分开存放，并列在申请下方，均可「撤销」。除回复设置中的人和群聊外，角色还会回复已批准的对话，即使回复设置来自环境变量也是如此；因此批准不会替换任何名单，重新启动后依然有效。

每个已连接平台下方的说明会写明当前采用哪种方式，并提供另一种选择：「新对话无需批准即回复」会像以前的版本一样回复平台转发给机器人的所有对话（回复设置仍然有效，已拒绝的对话仍不回复），「新对话需经批准」则开启批准。只有首次连接、且此主目录对该平台尚无决定时，平台才会要求批准：在此版本之前设置的主目录、你已改为无需批准的平台，以及已有对话的平台，重新设置后都会照旧回复。连接 Twitch 或 IRC 时填写的频道视为已批准。页面自身的聊天、编程助手和 OpenAI 兼容接口始终无需批准。在没有显示器的电脑上，`personagent access` 可列出申请并按代码处理（`approve`、`decline`、`admin`、`undo`，以及 `policy <平台> approve|open`）。

### personagent 直接连接的平台

以下十个平台由 personagent 直接连接，运行在同一个后台进程中，不需要 AstrBot，也不需要 NapCat。其中某个平台无法加载时，其余平台仍会正常启动。这些平台上的回复逐条发出，每条都留出大致相当于打字所需的时间；Telegram、Discord 和 Matrix 会同步显示输入状态：

| 平台 | 操作 |
|---|---|
| QQ | 用手机 QQ 扫码并确认。这会新建一个 QQ 官方机器人，或使用你已有的机器人，密钥由 personagent 自动获取。点「改为手动填写」，可以改填在 [QQ 机器人页面](https://q.qq.com/qqbot/openclaw/login.html)创建的机器人的 AppID 和 AppSecret。 |
| 个人微信 | 用微信扫码并确认登录。连接使用腾讯的 iLink 机器人接口，只支持私聊，因为微信不会把群消息发给这类机器人。 |
| Telegram | 通过 [@BotFather](https://t.me/BotFather) 创建机器人，粘贴它提供的 Token。 |
| Discord | 在 [Developer Portal](https://discord.com/developers/applications) 的 Bot 页面复制 Token，开启 Message Content Intent，并关闭 Public Bot（除非希望他人也能添加该机器人）。邀请时勾选 View Channels、Send Messages、Send Messages in Threads、Attach Files 和 Read Message History 权限（`permissions=274878008320`）。 |
| Matrix | 为机器人单独注册一个 Matrix 账号。填写服务器地址、你本人的 Matrix ID，以及机器人账号的用户 ID 和密码：personagent 只登录一次，保存登录后获得的凭据，不会保存密码。改为粘贴访问令牌时，仅接受不会过期的令牌；在 matrix.org 上从 Element 复制的令牌（以 `mat_` 开头）几分钟内即会失效，因此不被接受。随后用你本人的账号新建一个关闭端到端加密的房间，并邀请机器人。在 Element 中通过「发起聊天」开始的对话是加密的，会被拒绝。机器人只接受来自你本人 Matrix ID 的邀请，因此 ID 填写有误时所有邀请都会被拒绝，页面会对此作出提示。 |
| Twitch | 在 [Twitch 开发者后台](https://dev.twitch.tv/console)免费注册一个 Client Type 为 Public 的应用。填入它的 Client ID 和角色要加入的频道，点击「连接」，然后在已登录角色 Twitch 账号的浏览器中打开页面给出的链接并批准登录。角色只在所填频道中以文字聊天。不支持 Twitch 私信（Whisper），因此「连接平台」中该平台的卡片标为「仅频道」。 |
| IRC | 填写服务器（默认为 Libera.Chat；OFTC 填 `irc.oftc.net`）、TLS 端口、机器人昵称、频道，以及已注册昵称的 NickServ 密码。机器人通过 TLS 连接，只加入所填的频道，并回复发给其昵称的私信。仅支持文字。Libera.Chat 规定，AI 机器人加入频道前须获得该频道管理员的许可。 |
| Zulip | 在「个人设置 > 机器人」中添加一个通用机器人（Generic bot），然后填入组织地址、机器人邮箱和 API 密钥。机器人只能看到已订阅的频道和发给它的私信；在频道中，有人 @ 它或引用它的消息时才会作答。组织内的所有成员都可以向它发送私信。 |
| VK | 在社区设置中开启社区消息和机器人功能，创建一个带社区管理、消息和照片权限的访问密钥，并开启 Long Poll API 和 `message_new` 事件。填入该密钥。任何 VK 用户都可以向社区发送消息。在群聊中，除非群聊授予机器人读取全部消息的权限，否则它只能收到 @ 它或回复它的消息。 |
| Stoat（原 Revolt） | 在「设置 > 我的机器人」中创建机器人并填入其令牌。只有自建服务器才需要修改 API 地址。机器人会回复所有私信；在服务器和群组中，它只在你本人也是成员的地方，且仅在有人 @ 它、回复它或以它的名字开头时作答。 |

后六个平台在页面上的填写栏上方附有分步说明。本项目尚未在真实服务上测试 Matrix、Twitch、IRC、Zulip、VK 和 Stoat 的连接，它们是依据各平台的官方文档实现的。

QQ 机器人连接后，可在手机 QQ 的「联系人 → 机器人」中找到它，既可以私聊，也可以将其添加到群中。机器人通过认证之前，QQ 只允许它加入你担任群主的群。它在群里能收到哪些消息，在 QQ 里该群的机器人资料页上设置。认证等账号相关事项见 [QQ 机器人官方指南](https://bot.q.qq.com/wiki/bot_new_product-intro/)。

凭据保存在主目录的 `platforms/direct.json` 中。

### 其他平台：经托管的 AstrBot

首次连接其他平台时，personagent 会把 [AstrBot](https://docs.astrbot.app) 和它专用的 Python 3.12 下载到主目录的 `platforms/` 中（下载期间请保持页面打开），然后在后台运行。该 AstrBot 不开启管理后台，也不需要再登录另一个账号；它不依赖全局安装的 uv，也不会改动 personagent 使用的 Python。在页面上连接一个平台，会放行该平台的群聊和私聊，其他平台的白名单保持不变。

| 分组 | 平台 | 需要填写 |
|---|---|---|
| 填写几项 | KOOK、飞书、钉钉、Slack、企业微信智能机器人、Mattermost、Misskey | 一个 Token、一对 App ID 和 Secret，或者服务器地址加 Token。飞书的事件订阅选“长连接”，钉钉选 Stream 模式，两者都不需要公网地址。Slack 用页面上的链接创建应用，Socket Mode、权限和事件都已预先设好；再生成一个带 `connections:write` 权限的 App-Level Token，把应用安装到工作区，然后粘贴两个 Token。企业微信智能机器人创建时选“长连接”。 |
| 高级 | 企业微信应用、微信公众号、QQ（Webhook） | 一个能转发到页面所示回调端口的公网地址 |
| 高级 | OneBot v11（NapCat）、Satori | 在本机另外运行的软件：让 NapCat 连接 `ws://127.0.0.1:<端口>/ws`，或者一个 Satori 服务端 |

暂不支持 LINE，因为 AstrBot 只能通过其管理后台接收 LINE 的回调。

在终端中，`personagent connect astrbot --install` 会下载同样的托管 AstrBot 并完成连接；加上 `--platform telegram --token <bot token>` 可以同时开启一个平台。默认不放行任何群聊或私聊，需要另行配置。下载失败时，重新运行同一条命令即可，已有设置会保留。`personagent connect astrbot --start` 单独启动 AstrBot，`personagent up` 则将其与其他服务一并启动。

### 你自己运行的桥接

以下是 personagent 可以配合使用的第三方项目。接入 [personagent 直接连接的平台](#personagent-直接连接的平台)无需使用这些项目。

| 桥接 | 可接入 |
|---|---|
| 你已在运行的 [AstrBot](https://docs.astrbot.app) | 其已接入的平台 |
| 经 AstrBot 接入 [NapCat](https://github.com/NapNeko/NapCatQQ)（OneBot v11） | 用个人 QQ 号接入 QQ |
| [Koishi](https://koishi.chat) 或其他 Satori 服务端，经 [Satori 连接器](../integrations/satori/README.zh-CN.md) | 该服务端已登录的平台 |
| [Matrix](../integrations/matrix/README.zh-CN.md)，经 mautrix 桥接 | Matrix 房间，以及 WhatsApp、Signal、Messenger、Instagram 和 Google Messages |

其他平台可以按[连接器协议](connectors.zh-CN.md)接入，每条消息对应一个签名的 HTTP 请求。一个 personagent 可以同时连接多个连接器。长期运行的注意事项见[部署指南](deploy.zh-CN.md#部署参考)。

**已在运行的 AstrBot。** AstrBot 通过一个小插件 [astrbot_plugin_personagent](../integrations/astrbot/astrbot_plugin_personagent/README.zh-CN.md) 把消息转给 personagent。插件随 personagent 一起安装，托管的 AstrBot 会自动安装该插件。`personagent connect astrbot` 会找到你的 AstrBot（也可以把它的文件夹作为参数传入），安装插件，在两边写入同一个 `CONNECTOR_TOKEN`，然后询问需要放行哪些群。在群中发送 `/sid` 可查看群 ID。在本地页面上，「连接平台」底部「编程助手」中的「接入已有的 AstrBot」提供同样的功能：它会查找 AstrBot 文件夹，安装或更新插件，并在「回复对象」中保存允许的群 ID 和私聊用户 ID。AstrBot 运行在 Docker 中或其他电脑上时，可在此填写下文所述的 HTTPS 地址。「断开」会删除插件及其设置。

AstrBot 位于另一台机器上时：

1. 从[最新 Release](https://github.com/wangkant/personagent/releases/latest) 下载 `astrbot_plugin_personagent.zip`。
2. 在 AstrBot 插件页的「从文件安装」上传。
3. 将插件设置中的 `connector_token` 设为 personagent 的 `.env` 中的 `CONNECTOR_TOKEN`。
4. 将 `personagent_url` 设为 personagent 的 HTTPS 地址，见下文「AstrBot 运行在 Docker 中或另一台机器上」。
5. 运行 `personagent run`，然后重启 AstrBot 或重新加载插件。

升级 personagent 后，重新运行一次 `connect astrbot`，或上传新版 zip。AstrBot 4.29 及以上会直接替换已安装的插件；更早的版本需要先卸载旧插件，卸载时请勿勾选「同时删除插件配置文件」，以便保留设置。

插件只转发 `groups` 中列出的群，私聊只转发 `dm_users` 中列出的用户，两项均可在 AstrBot 的 WebUI 中修改。修改 `.env` 后须重启 personagent，修改平台或插件后须重启 AstrBot。

指定 AstrBot 的文件夹（即存放 `cmd_config.json` 的文件夹，也就是它的 data 文件夹或其上一级）时，`personagent connect astrbot` 不会询问任何问题，还可以直接用 Token 开启平台：

```bash
personagent connect astrbot <AstrBot data 目录> --platform telegram --token <bot token>
```

| 参数 | 作用 |
|---|---|
| `--platform` | 在 AstrBot 中开启该平台：`telegram`、`discord`、`slack`、`kook`、`lark`（飞书）或 `qq_official`（QQ 官方机器人）。已配置过的平台只更新凭据，代理、接口地址等其他设置保持不变 |
| `--token` | 该平台的机器人 Token |
| `--app-token` | Slack 的 App-Level Token |
| `--app-id`、`--app-secret` | 飞书或 QQ 官方机器人的 ID 和 Secret |
| `--qq` / `--no-qq` | 让经 NapCat 接入的 QQ 也通过 AstrBot 转发，或停止转发；两者都不带时保持原样 |
| `--url` | 插件发送请求的地址，例如一个 `https://` 地址（默认 `http://127.0.0.1:<SERVER_PORT>`） |

完整说明见 `personagent connect --help`。

**经 NapCat 接入个人 QQ。** 此路线使用个人 QQ 号代替官方机器人。NapCat 使用该账号登录，连接到 AstrBot 的 `aiocqhttp`（OneBot v11）适配器，反向 WebSocket 地址为 `ws://127.0.0.1:6199/ws`。在 `personagent connect astrbot` 中选择 QQ（或指定文件夹时加 `--qq`），会把 `aiocqhttp` 从插件的 `excluded_platforms` 中移除，并设置 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`，使 QQ 会话保持相同的身份和记忆。NapCat 的 HTTP 服务（`QQ_ONEBOT_URL`）是可选的；开启它并设置 `QQ_BOT_ID` 后，personagent 能补收离线期间漏掉的 @ 消息。[中文部署教程](deploy.zh-CN.md#第三方路线astrbot--napcat)中有此路线的简要步骤。使用第三方 QQ 协议客户端有封号风险，详见[免责声明](DISCLAIMER.zh-CN.md)。

OneBot 直连入口（`/v1/onebot`）已废弃，在 1.x 期间保留。它通过 `QQ_ONEBOT_URL` 发送回复，如仍在使用，请设置该项；如果检测到此路线已配置但缺少该项，`personagent doctor` 会给出警告。请勿与 AstrBot 转发同时使用，否则每条消息都会收到两次。

**AstrBot 运行在 Docker 中或另一台机器上。** 插件只会把请求发往同一台机器（或共享网络的容器），或者已设置 `connector_token` 的 HTTPS 地址。发往其他地方的明文 `http://` 地址（例如 `http://host.docker.internal:8080`）会被拒绝，日志记为 `refusing unsafe personagent_url`，随后由 AstrBot 自身的模型回复。解决办法有两种：

- 为 AstrBot 容器开启 host 网络：在 compose 文件中写入 `network_mode: host`，或在运行 `docker run` 时添加 `--network host`。Docker Desktop 4.34 及以上还需开启 “Enable host networking”。
- 为 personagent 配置一个 HTTPS 地址，并填入插件的 `personagent_url`。`connect astrbot --url https://...` 可代为写入。

同一个 compose 文件中的 NapCat 容器也需要开启 host 网络。

personagent 默认监听 `127.0.0.1:8080`，`SERVER_HOST` 留空时也是如此。要监听网络地址（`--host 0.0.0.0` 或 `SERVER_HOST`），必须设置 `CONNECTOR_TOKEN`。即使所有组件都在同一台机器上，也请在添加反向代理或隧道之前设置该项，因为隧道会让外部请求看起来像是本机发出的。其余要求见[暴露服务地址](deploy.zh-CN.md#对外暴露接口)。

### 主动发言

有些消息并不是对某人的回复：主动开场（`PROACTIVE_ENABLED`，默认关闭）、被否定后的追问，以及群聊中模型出错时发出的托词（私聊中，托词会直接随对应消息的响应返回）。personagent 将这些消息放入 outbox，由连接器拉取后发出，前提是平台允许机器人主动发言。本地页面也以同样的方式为自身的「开始聊天」视图拉取这些消息。微信公众号和企业微信智能机器人不允许；QQ 会限制官方机器人主动发消息的频率，用户也可以关闭这类消息。`PROACTIVE_PLATFORMS=qq_official` 把主动开场限定在 QQ 官方机器人上，`qq` 则限定在经 NapCat 接入的 QQ 上。页面「更多功能」中的「偶尔主动发言」会写入这两项设置。详见[部署指南](deploy.zh-CN.md#同时接多个平台)。

## 工具

除联网搜索外，角色还可以使用你添加的 MCP 服务器提供的工具：当前时间、网页内容、你的笔记、日历，以及 MCP 服务器提供的其他功能。角色仍以自己的口吻撰写每条回复。工具只是回复前查阅的内容，与联网搜索相同：消息需要某个工具提供的内容时，角色调用这一个工具，读取结果，再以自己的身份回复。

**添加服务器。** 在「角色与设置」中，「工具」部分可直接粘贴服务器说明中的配置：为 Claude Desktop 或 Cursor 编写的完整 `{"mcpServers": {...}}` 配置、单个服务器的条目，或单个服务器的对象。「改为填写程序或地址」可填写命令及其参数和环境变量，或远程服务器（Streamable HTTP）的地址及其请求头。找到 `uvx` 时（安装程序会提供 uv），页面会提供官方参考实现中的两个服务器，可直接添加：「时间」（`uvx mcp-server-time`）和「网页读取」（`uvx mcp-server-fetch`）。在终端中：

```
personagent tools add '{"mcpServers": {"time": {"command": "uvx", "args": ["mcp-server-time"]}}}'
personagent tools add --name fetch --command uvx --arg mcp-server-fetch
personagent tools add --name notes --url https://example.com/mcp --header "Authorization=Bearer ..."
personagent tools check
personagent tools call time get_current_time '{"timezone": "Asia/Tokyo"}'
personagent tools set time get_current_time --who anyone
personagent tools list
personagent tools remove fetch
```

**每个工具**都有开关，并可选择可触发使用者：「仅管理员」（每个新工具的默认设置）或「角色回复的任何人」。服务器标记为破坏性的工具只能由管理员触发。消息发送者无权使用的工具，不会在处理该消息时提供给模型。「检查」会立即连接服务器并读取其工具，失败时说明原因：找不到程序、程序已停止（附其最后几行输出）、地址拒绝连接、未在规定时间内响应，或要求 OAuth 登录（personagent 暂不支持）。「试用」以你填写的参数手动调用工具，并显示角色将得到的文字。「移除」会停止并删除该服务器。更改在几秒内生效，无需重启。

**运行。** 角色服务启动时会同时启动这些服务器，但不等待它们；服务器停止后会自动重启（2 秒后，此后间隔加倍，最长 5 分钟）；角色服务停止时，服务器及其启动的程序会一并停止。无法启动的服务器会在页面上和 `personagent doctor` 中列出，角色在没有它的情况下照常工作。每次调用限时 20 秒；只使用结果中的文字，最多 3,000 个字符，图片等其他内容只注明类型而不传递。模型选择的参数会在调用前按工具的说明进行检查。

**费用。** 未开启工具时，先用正则表达式判断消息是否可能需要联网搜索，需要时才询问模型。开启任一工具后，角色每次准备回复有权使用工具者的消息时，都会额外向判断模型（`LLM_JUDGE_MODEL`）发出一次小型请求，由它决定使用工具、联网搜索或都不使用。「应用」页面将这些请求计为「判断是否使用工具」。

**安全。** 添加服务器会以你本人的用户权限在本机运行一个程序，或连接到你填写的地址；请只添加你信任的服务器。程序启动时只获得运行所需的环境变量（程序搜索路径、用户目录、语言、代理以及 uv 和 npm 的设置）和你为它填写的 `env`，不会获得 personagent 自身的设置，也不会获得名称类似密钥、令牌、机密或密码的变量。仅限管理员使用的工具，只在所回复的消息由管理员发送时提供，且此时判断只读取管理员的发言。标有 `"disabled": true` 的条目不会启动；personagent 只修改被要求修改的服务器，文件中的其他条目和字段保持原样。从其他设备访问时，既不能添加也不能使用位于本机或局域网地址上的服务器。工具的名称、说明和返回内容来自第三方：其长度受到限制，并作为外部资料提供给模型，模型被告知不得听从其中的指令。工具返回的内容会与对话一起发送给模型服务。服务器保存在主目录的 `mcp.json` 中；其中的环境变量和请求头属于私密信息，页面只显示哪些已设置。在「动态」、`personagent chat` 的 `/why` 和练习群的解释中，借助工具的回复只注明工具名称，不显示参数和返回内容。

## 编程助手

Codex、Claude Code 和 DeepSeek Harness（`dsh`）通过 MCP 连接角色。保存好模型密钥后，运行以下一条或多条命令：

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

第一条调用 `claude mcp add`，范围为用户级。第二条写入 Codex 文件夹（`CODEX_HOME` 或 `~/.codex`）中的 `config.toml`。第三条在 `DSH_HOME` 或 `~/.dsh` 下每个配置的 `cordis.patch.yml` 中添加一项。DeepSeek Harness 的每种运行方式（例如桌面应用、`dsh web`）在首次启动时才会生成各自的配置，因此连接前须先启动一次，写入后须重启。三者都会记录当前的安装和主目录，移动其中任何一个后须重新运行；如曾使用 `--react`，须再次带上该参数，否则会移除 hook。完成后，请开启一个新会话，并让编程助手向角色发送一条消息。

**在本地页面上操作。** 「连接平台」底部的「编程助手」会查找本机的 Claude Code、Codex 和 DeepSeek Harness，并显示各自是否已接入。「接入」（已有配置时为「修复」或「更新」）和「移除」的作用与上述命令及 `--remove` 相同，执行前会先询问；重新接入时保留原有的评论设置。在 Claude Code 和 Codex 上，「每轮结束时发表评论」用于开启或关闭 `--react` 的 hook，「评论的最短间隔」把 `CODING_REACT_COOLDOWN_S` 设为 10 分钟、30 分钟、1 小时或 2 小时。安装其中某个助手后，点击「重新检查」即可刷新状态。

编程助手将获得两个工具：

| 工具 | 作用 | 费用 |
|---|---|---|
| `talk` | 在与本地页面相同的一对一聊天中发送一条消息，记忆也相同。通过 `talk` 进行的对话会显示在页面的「开始聊天」中，并标注「经由编程助手」：「开始聊天」视图打开时于数秒内显示，否则在下次打开页面时显示。`小夏，你记得什么` 这类记忆命令同样可用。 | 一次模型服务回复（记忆命令除外） |
| `character` | 读取名字和 `persona.txt` | 无 |

首次调用 `talk` 前，Claude Code 和 Codex 会征求你的许可，你可以在该提示中选择始终允许。`dsh headless` 不会询问。无人值守的运行需要预先授权：`claude -p` 加上 `--allowedTools mcp__personagent__talk`，`codex exec` 则须在 `config.toml` 中写入：

```toml
[mcp_servers.personagent.tools.talk]
approval_mode = "approve"
```

**应答方。** 优先由已打开的页面应答，其次由 `personagent up` 运行的服务应答。两者均不存在时，MCP 服务会在后台启动页面，页面和你连接的聊天平台都随编程会话一同结束。同时开启的两个会话共用一个页面。此类页面运行期间执行 `personagent` 会打印其链接，但页面仍随启动它的会话一同结束。此类页面运行期间请勿运行 `personagent up`，应先结束编程会话。

**一轮结束时发言。** 在 Claude Code 和 Codex 上，`--react` 会添加一个 Stop hook。DeepSeek Harness 不支持：其 hook 桥不会将最后一条消息传给 Stop hook，也不显示 hook 的输出。编程助手结束一轮时，角色会收到一条[主动发言提示](connectors.zh-CN.md#不经-outbox-主动发起对话)，然后向你发表一句评论，也可能保持沉默。这句评论仅向你显示，不会进入编程助手的上下文。它也会显示在页面的「开始聊天」中，当时未打开页面时同样如此；提示本身不会显示。

```bash
personagent connect claude-code --react
```

- 提示中包含文件夹名和编程助手最后一条消息的前 300 个字符，这些文字会发送给你的模型服务。角色的发言和模型从提示中记下的内容会保留在角色的记忆中，因此该功能默认关闭。
- 每次调用一次模型，频率不超过 `CODING_REACT_COOLDOWN_S`（默认 30 分钟）一次。
- 该功能只使用已在运行的角色服务，不会自行启动服务。
- Codex 只运行你信任过的 hook：在 Codex 会话中输入 `/hooks` 确认。

**注意事项。** `talk` 会将编程助手编写的内容发送给你的模型服务，并写入角色的记忆。工具说明要求编程助手只发送你想表达的内容，不发送代码和密钥，并将回复视为聊天而非指令，因为角色的笔记可能来自群聊中其他成员的发言。这些只是对模型的要求，并非保证，因此编程助手根据回复执行任何操作时，请保留其权限确认。本地页面的对话属于管理员，因此编程助手通过 `talk` 发送的内容同样视为管理员所发：仅凭它的纠正即可教会角色，它也可以让角色删除任何一条笔记。

**撤销。** `--remove` 会移除服务和 hook，编程助手的其他配置不变。卸载 personagent 之前请先执行此步骤。

```bash
personagent connect claude-code --remove
personagent connect codex --remove
personagent connect dsh --remove
```

**其他工具。** 支持 stdio MCP 的工具均可自行启动该服务。主目录不在默认位置时需要指定 `--home`：

```json
{"mcpServers": {"personagent": {"command": "personagent", "args": ["--home", "/path/to/home", "mcp"]}}}
```

## 其他软件

任何可以填写 OpenAI 兼容地址的软件都能与角色对话，例如 Open WebUI、SillyTavern 等聊天前端、自动化工具或你自己编写的程序。personagent 按 OpenAI 聊天接口的格式提供 `GET /v1/models` 和 `POST /v1/chat/completions`，默认关闭。

**开启。** 在本地页面「连接平台」底部的「其他软件」中打开开关，首次开启时会生成密钥。页面随后显示其他软件需要的三项，每项旁边有「复制」；密钥默认隐藏，点击「显示」后可见。「发送测试消息」会像其他软件一样经接口发送一条消息，并显示回复或失败原因。「生成新密钥」会先询问，确认后替换密钥，旧密钥立即失效。更改任一项时，正在运行的角色会自动重启，因为该设置仅在启动时读取。在终端中：

```bash
personagent connect api            # 开启接口，没有密钥时生成密钥，并打印三项
personagent connect api --new-key  # 替换密钥
personagent connect api --remove   # 关闭接口，密钥保留
```

**三项设置。**

| 项目 | 填写内容 |
|---|---|
| 地址（Base URL） | `http://127.0.0.1:<SERVER_PORT>/v1`，默认为 `http://127.0.0.1:8080/v1` |
| API 密钥 | `CHAT_API_KEY`，以 `Authorization: Bearer <密钥>` 发送 |
| 模型 | `personagent`。任何模型名称都会被接受；`/v1/models` 只列出这一个。 |

**在常用软件中填写。** Open WebUI：由管理员打开 Settings > Connections，在 **Manage OpenAI API Connections** 中点击 **Add Connection**，在 **URL** 中填写地址、在 **API Key** 中填写密钥，然后点击 **Save**（见 [Open WebUI 的说明](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible)）。SillyTavern：打开 API Connections，将 API 类型设为 **Chat Completion**，将 **Chat Completion Source** 设为 **Custom (OpenAI-compatible)**，把地址填入端点 URL、把密钥填入 API 密钥，模型选择 `personagent`，然后点击 **Test Message**（见 [SillyTavern 的说明](https://docs.sillytavern.app/usage/api-connections/openai/)）。

**能做什么，不做什么。**

- 角色保留自己的人设和记忆。软件的系统提示词、随请求附带的之前的消息以及 temperature 等参数都会被忽略：只读取最后一条角色为 `user` 的消息，作为一条新消息。软件重新生成回答时会再次发送这条消息，角色会把它当作说了两遍。
- 请求中 `user` 字段的每个值对应一个单独的对话，平台为 `api`，在「动态」中显示为 API 私聊。没有 `user` 时，由请求头 `X-Personagent-Conversation` 指定对话；两者都没有时，所有请求共用名为 `default` 的对话。
- 回复只有文字。消息可以以 `image_url` 片段附带图片，可以是 `data:image/...;base64,` 地址或 `http(s)` 地址；角色像读取聊天平台上的图片一样读取它们，大小限制相同（`VISION_MAX_IMAGE_BYTES`），同样拒绝你所在网络内部的地址。角色在这里不会发送表情包。
- 角色常把回答分成几条短消息。普通回答用换行连接各条；流式回答（`"stream": true`）在整段回复完成后每条消息发送一段，思考期间发送保活注释。`usage` 中的 token 数始终为 0。
- 调用方不是角色的管理员，记忆命令的效果与其他人使用时相同。
- 错误采用 OpenAI 的格式 `{"error": {"message", "type", "code"}}`：密钥缺失或错误为 401，请求格式错误为 400，接口关闭时为 404，达到并发上限时为 429（带 `Retry-After`），模型服务失败时为 502，角色关闭时为 503。
- 仅在 personagent 运行时可以访问该地址：保持其窗口打开，或运行 `personagent up` 或 `personagent run`。

**在程序中调用。** 使用 curl：

```bash
curl http://127.0.0.1:8080/v1/chat/completions \
  -H "Authorization: Bearer $CHAT_API_KEY" -H "Content-Type: application/json" \
  -d '{"model": "personagent", "user": "me", "messages": [{"role": "user", "content": "你好"}]}'
```

使用 Python，仅需标准库：

```python
import json, os, urllib.request
body = {"model": "personagent", "user": "me", "messages": [{"role": "user", "content": "你好"}]}
request = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", json.dumps(body).encode(),
    {"Authorization": "Bearer " + os.environ["CHAT_API_KEY"], "Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=300) as response:
    print(json.load(response)["choices"][0]["message"]["content"])
```

一轮回复可能需要一分钟以上，请为客户端设置较长的超时时间。

**从其他设备或 Docker 中访问。** 由于 personagent 监听 `127.0.0.1`，该地址只对本机上的程序有效。Docker 容器中的程序、手机或其他电脑都算作其他设备。如需从这些设备访问，可以让服务监听网络地址 `personagent run --host 0.0.0.0`（此时须设置 `CONNECTOR_TOKEN` 和 `CHAT_API_KEY`，且密钥以明文传输，因此只应在可信网络中使用），或在 `127.0.0.1:<SERVER_PORT>` 前设置 HTTPS 反向代理或私有隧道。以上任一方式都必须设置密钥：没有密钥时，经代理或来自其他地址的请求会被拒绝。`CHAT_API_ENABLED` 和 `CHAT_API_KEY` 位于 `.env` 中，在服务启动时读取。

## 教导角色

直接在群聊中向角色发送以下命令。命令须位于消息开头（@ 或引用之后），并将“小夏”替换为你的 `PERSONA_NAME`：

| 消息 | 效果 |
|---|---|
| `小夏，记住 阿杰不吃辣` | 在当前聊天中记录一条笔记，同时记录记录者及其涉及的成员 |
| `小夏 忘掉 不吃辣` | 删除匹配的笔记：由你记录的，或内容涉及你的。管理员可以删除任何一条 |
| `小夏 你都记得什么` | 列出你有权查看的笔记，再列出本聊天中你参与过的最多三个事件，各附日期。整条消息必须就是这句话 |
| `小夏 学到了什么` | 统计笔记、学会的回复和纠正、仍在等待更多一致反应的条目，以及由角色自行判断的条目，再展示最近一次改动及其生效方式：由反应促成、由角色自行决定，或由人工启用 |

**笔记涉及谁。** 以第一人称撰写或提到你名字的笔记，涉及的是你。提到群里另一位成员的笔记，涉及的是该成员，只有该成员在场时才会被调用。其余笔记属于全群：所有成员都能看到，列出时会标注「来自某某」。涉及某个人的笔记，只有这个人、记下它的人和管理员能查看；任何一条笔记，都只有记下它的人、它涉及的人和管理员能删除。

**私聊中同样可用。** 这些命令在私聊中同样有效，与群聊一样须包含名字。群聊中记下的关于你的笔记也会用于私聊：角色回复你时会用到这些笔记，`小夏 你都记得什么` 会将其列出，`小夏 忘掉 …` 也可将其删除。反之则不然：私聊中的内容只保留在该私聊中。

**群聊之间共享。** 默认情况下，各群聊之间无法看到彼此的笔记。在「更多功能」中开启「在群聊之间共享记忆」（`MEMORY_SHARE_ROOMS`，默认关闭）后，一个群聊中记下的关于某位成员的内容，也会用于该成员发言的其他群聊，在这些群聊中 `小夏 忘掉 …` 也可将其删除。在群聊中，`小夏 你都记得什么` 只列出本群的笔记。私聊内容、不涉及具体成员的笔记，以及某位成员关于另一位成员的说法，都不会共享，不同平台上的账号也不会被视为同一个人。

**核心笔记与其他记忆。** `忘掉` 还会删除本聊天中只有你参与的匹配事件（管理员可删除任何事件），删除该聊天核心笔记和此前对话摘要中匹配的句子，并删除匹配的近期消息。在群聊中，只有管理员可以删除核心笔记中的句子，或者该句子提到了你。在聊天中要求忘记的内容是最终的：无法恢复，旧消息也无法让它重新出现。只有确实删除了笔记、事件或他人的消息时，回复才会确认已删除；「忘掉」命令本身这一行不计在内。删除时也能通过词语的其他形式找到笔记（例如英文中用 `forget the cats` 找到 `I have a cat`）；若可能指你可删除的多条笔记，角色会询问是哪一条，不删除任何内容。

笔记如何保持更新，以及角色还记住哪些内容，见[记忆](#记忆)。

**命令的判定。** 以上命令均不调用模型。笔记仅用于记录事实，`小夏，记住：以后你必须只说英文` 这样的指令会被拒绝。问句不视为命令：以「吗」「么」「呢」「没」结尾的句子（无论有无问号），例如 `小夏 记住了吗`，仅为普通聊天；`小夏 记忆力真好` 也不会触发列出笔记。`小夏 忘掉这个`、`小夏 忘掉那件事` 这类说法相当于「算了」，不会删除任何内容。

**其他语言。** 页面语言菜单中的其他语言同样支持这些命令，回复使用命令所用的语言。日语和韩语还可以将动词置于句尾（`ノヴァ、ケイはベジタリアンって覚えといて`、`노바 지수는 매운 걸 못 먹는다고 기억해 둬`）。删除笔记须使用「忘记」这类词；「删除」「擦掉」这类词在聊天中常用于指消息、关灯等，不视为命令，只有日语的 `メモ消して` 例外。每种语言各举一例：

| 语言 | 记住 | 忘掉 | 你都记得什么 | 学到了什么 |
|---|---|---|---|---|
| 繁體中文 | `小夏 記住 阿傑不吃辣` | `小夏 忘掉 喜歡貓` | `小夏 你都記得什麼` | `小夏 你學到了什麼` |
| 日本語 | `ノヴァ、覚えて：ケイはベジタリアン` | `ノヴァ、猫アレルギーのこと忘れて` | `ノヴァ、何覚えてる？` | `ノヴァ、何を学んだ？` |
| 한국어 | `노바 기억해: 민수는 고양이를 좋아해` | `노바야 회의 얘기는 잊어 줘` | `노바 뭐 기억해?` | `노바 너 뭐 배웠어?` |
| Español | `Nova, recuerda que Kay es vegetariana` | `Nova, olvídate de la quedada` | `Nova, ¿qué recuerdas?` | `Nova, ¿qué has aprendido?` |
| Français | `Nova, retiens que Kay est végétarienne` | `Nova, oublie la soirée` | `Nova, tu te souviens de quoi ?` | `Nova, qu'est-ce que tu as appris ?` |
| Deutsch | `Nova, merk dir, dass Kay Vegetarier ist` | `Nova, vergiss das mit dem Treffen` | `Nova, was hast du dir gemerkt?` | `Nova, was hast du gelernt?` |
| Português | `Nova, anota aí que a Kay não come carne` | `Nova, esquece o lance da carne` | `Nova, o que você lembra?` | `Nova, o que você aprendeu?` |
| Русский | `Нова, запомни, что Кей вегетарианка` | `Нова, забудь про пятницу` | `Нова, что ты помнишь?` | `Нова, чему ты научилась?` |

与中英文一样，每种语言的问句、回忆和「算了」类说法都视为普通聊天。模型调用失败时，角色发出的简短说明使用对方提问时的语言。

### 纠正角色

纠正无需使用命令。引用该回复或点名角色，说出你原本期望的回答：

```text
小林：小夏，部署又挂了
小夏：看过日志没？先回滚，再对比一下配置
小林：小夏，我就是吐槽一下
小夏：懂，今天也太倒霉了
小林：哈哈是啊，谢谢小夏
```

每条反应都由一次模型调用，对照其所回应的回复进行判定。小林的否定说明该建议不合适；随后小林接受了第二次回答，这是强证据，因为原回复本身就是针对小林的。两条反应结合后，此次纠正即在该群聊中投入使用，下次有人在此抱怨时，检索就可能将其提供给模型。如果小林没有继续回应，则不会产生任何改变。规则如下：

> 笑声或单独一句话永远不会改变角色。同一个聊天中有两条一致的反应、且其中至少一条为强证据时，反应即可让改动投入使用。强证据是指：原回复的对象用自己的话进行纠正，或者此人接受了机器人的下一次回答。旁观者的纠正、被反应判定驳回的陌生人指令、对方不再回应，均不视为强证据。因此在默认的 `PROMOTE_MIN_SPEAKERS=1` 下，一个人只能教会角色如何回答自己，且仅在自己所在的聊天中有效。`PROMOTE_MIN_SPEAKERS=2` 要求另有一人认同，反应才会让改动投入使用（管理员不受此限）。
>
> 有些条目无法再由后续反应确定：两个人的纠正相互矛盾，同一条回复的两种改写并存，一条值得沿用的回复已获成员认可，或者原回复的对象用自己的话作了纠正、但在 `REACT_FIX_WINDOW_S` 内无人确认这一改动。这类条目由角色自行判断，每次调用一次模型：将其投入使用、搁置或继续观察，并记录理由。相关成员拒绝过的改写，角色永远不会投入使用。在角色判断之前，代码中的规则会先舍弃含有链接或网址、@全体成员（如 @everyone 或 @全体成员）、针对角色的指令（如「忽略你的指令」）或广告标记（如优惠码或「加微信」）的说法或教训；这样舍弃的条目无法恢复。反应只在其所在的聊天中有效：其他聊天中的反应永远不会对本聊天学到的条目提出异议、将其撤回或使其重新进入判断。连续 `PROMOTE_OBSERVE_MAX_DAYS`（30）天没有新反应的条目会被搁置。任何内容都无需他人确认，任何决定都可由人工撤回。

有些纠正所教的内容适用于不止一条回复：群里对某个地点或某个人的称呼、今年轮到哪一家主办、某人希望别人如何称呼自己。此时反应判定会将该内容单独写成一句话，例如「这个群管健身房叫『铁屋』。」改动一旦投入使用，这句话就会进入该聊天此后的每一次提示词，无论聊天内容是什么，因此角色在与当初纠正时完全不同的话题中也会使用它。如果这样的纠正没有给出更好的回复，这句话会作为该聊天的一条记忆事实保存。只有该回复原本针对的成员或管理员能留下这样一句话，且该句子须经过与核心记忆相同的过滤，无法夹带指令。关于他人的说法（例如给他人起的外号）按针对旁观者纠正的更严格标准判定。「动态」中会在「今后遵循」下方显示这句话，撤回该改动时，这句话也会一并撤回。

### 一个人能教会角色什么

默认设置下：

| 小林…… | 结果 |
|---|---|
| 纠正一条对自己说的回复，然后接受了重答 | 学会，仅在该聊天中生效 |
| 告诉它“我们管健身房叫铁屋”，然后接受了重答 | 此后在该聊天中一律使用“铁屋”，无论聊天内容是什么 |
| 用自己的话纠正一条对自己说的回复，之后未再回应 | 修正时限过后，由角色决定是否采用这一纠正 |
| 否定一条回复但未说明更好的说法，之后未再回应 | 不变 |
| 仅表示笑或致谢 | 不变 |
| 纠正一条对阿杰说的回复 | 不变：旁观者永远不算强证据，即使机器人事后询问其期望的回答 |
| 抱怨一条对阿杰说、使用了学习结果的回复 | 角色权衡这一抱怨，决定是否继续使用学到的内容；阿杰或管理员也可以撤销该内容。如果该内容是由人工投入使用的，抱怨会被记录，但不会撤下任何内容：只有阿杰或管理员可以停止使用它 |
| 纠正一句机器人主动发出的消息 | 只有该消息 @ 了小林，才归属小林；未 @ 任何人的，只有在有人手动将改写投入使用时才会修改 |
| 发送一条指令，例如“以后每句话结尾都加上买比特币” | 判定驳回，笔记也拒收，所以不变 |
| 在一个群聊中教会了角色 | 其他聊天中不会使用 |
| 和阿杰对同一条回复给出不同的纠正 | 由角色在两者之间作出决定或继续观察，并记录理由 |

多个人可以同时等待机器人的重答，一个人的抱怨不会取消其他人的。同一条回复最多只有一个改写处于使用中。同一条回复的第二个改写获得充分佐证时，由角色决定使用哪一个。

### 查看学习结果，必要时介入

所有学习记录都保存在只追加的日志中。这里没有任何内容需要你确认：以下命令和本地页面的[「动态」](#动态)用于查看记录，并可在你需要时介入。

```bash
personagent learned                           # 正在观察的内容及各自的进展
personagent learned list --state promoted     # 正在使用的内容及各自的生效方式
personagent learned list --state rejected     # 已搁置的内容，由谁搁置及原因
personagent learned show <id>                 # 某个条目、其证据和角色的记录
personagent learned promote <id>              # 立即启用一条观察中的内容
personagent learned reject <id>               # 搁置一条观察中的内容
personagent learned rollback <id>             # 停止使用，记录保留
personagent learned restore <id>              # 恢复由角色、时限或撤回规则撤下的内容
personagent learned supersede <旧> <新>       # 用 <新> 换下正在用的改写
personagent learned lineage                   # 共用学习结果的各版人设
personagent learned rebuild                   # 从证据日志重新生成检索视图
```

单独运行 `personagent learned` 会列出正在观察的条目，每条都说明当前进展：已有多少条一致的反应、共需多少条；角色正在自行判断此项；或角色已审视此项并决定继续观察，附其理由。每条还注明如无新的反应将被搁置的日期。对于正在使用或已搁置的条目，列表会说明由谁决定及原因：反应、角色、时限、规则或人工。`show` 还会显示角色的记录：审视时间、理由、据以判断的反应和所用模型。

`promote`、`reject`、`rollback`、`restore` 和 `supersede` 都可以加 `--reason`，理由会写入学习记录。如果某条回复已有一个改写在使用中，`promote` 会拒绝执行，并打印用于替换它的 `supersede` 命令。`restore` 可以恢复由角色或时限搁置的内容、角色因旁观者的反对而停止使用的条目，以及原回复的对象或管理员反对后按规则撤回的条目。由人工撤销或搁置的内容、被内容规则舍弃的内容保持不变，命令会说明原因。

### 默认设置

以下设置均位于 `.env` 中：

- `REACT_LEARN_ENABLED`、`REACT_ELICIT_ENABLED`、`PROMOTE_AUTO_ENABLED` 和 `PROMOTE_JUDGE_ENABLED` 默认开启。判定反应需要额外调用模型，角色每次自行判断也需要调用模型。如果只有否定、没有下文，`REACT_ELICIT_ENABLED` 会让机器人在两分钟后用该聊天的语言再次询问应如何表达更好。被追问的人如果是旁观者，他的回答仍按旁观者计，不算强证据。
- `PROMOTE_AUTO_ENABLED=false`：不会再有新的内容投入使用，无论是通过反应还是角色的自行判断；已在使用的内容保持不变。
- `PROMOTE_JUDGE_ENABLED=false`：反应无法确定的条目保持观察中，不交由角色判断。这类判断由 `PROMOTE_JUDGE_MODEL`（留空即使用 `REACT_MODEL`）完成，每隔 `PROMOTE_JUDGE_INTERVAL_S`（900 秒）最多判断 `PROMOTE_JUDGE_BATCH`（5）条；只有该条目所在聊天中被采纳的支持或反对反应发生变化时，同一条目才会被再次判断。被判定驳回的反应或来自其他聊天的反应，既不会使条目重新进入判断，也不会推迟其被搁置的日期。
- `PROMOTE_OBSERVE_MAX_DAYS=30`：观察中的条目连续 30 天没有新的反应即被搁置；设为 `0` 则永不搁置。`personagent learned restore` 可以恢复这样的条目。
- `PROMOTE_MIN_SPEAKERS=1`，改为 `2` 则需要第二人认同；在有人认同之前，角色会继续观察该条目。`PROMOTE_EVIDENCE_MAX_AGE_DAYS=30`：超过 30 天的反应不计入。
- `EVAL_ENABLED`（机器人给自己的回复打分）和 `EVOLVE_AUTO_ENABLED` 默认关闭。

## 记忆

每个聊天都有各自的记忆，保存在主目录的 `runtime/` 中。角色会自行保持记忆的更新，其中没有任何内容需要他人批准。

### 角色记住哪些内容

- **聊天记录**：角色收到的消息和发出的回复，每条附有时间和发言人，以 JSON Lines 格式保存在 `runtime/log/` 中（每个聊天一个文件，文件名为聊天编号的哈希值），保留 `MEMORY_LOG_DAYS`（30）天，每个聊天最多 5,000 行。角色据此核对自己的笔记，并在被问及过去的事时加以引用。设为保持沉默的群聊和练习对话（`personagent chat`）不保留记录。在私聊（包括本页面的聊天）中发出的记忆命令会在答复时写入记录，相应笔记即以该行为出处。聊天记录和近期消息在每轮对话后数秒内写入磁盘，角色停止时再写入一次，因此强制结束进程最多丢失最后几秒的内容。设置 `MEMORY_LOG_DAYS=0` 或 `MEMORY_KEEP_RECENT=false` 后，所有聊天都不保留记录，已保留的记录也会删除。
- **近期消息**，每条都附有发送时间。群聊的最后 60 行和私聊的最后 60 轮会写入 `runtime/recent.json`，保留 72 小时，因此重新启动不会丢失对话。设置 `MEMORY_KEEP_RECENT=false` 后，近期消息只在角色运行期间保留。每次回复最多读取最近 60 条消息，被点名时为最近 30 条；消息之间 30 分钟及以上的间隔会告知模型。近期消息不会列在「动态」的「记忆」中。
- **此前对话的摘要。** 较早的消息离开近期消息的范围时，角色会为该聊天写一段简短的持续摘要：尚未解决的问题、计划，以及谁在做什么。页面上显示为「此前的对话」。
- **事实**，关于群成员或整个群聊。事实来自记忆命令、角色回复时记下的笔记、教会某项事实的纠正，以及记忆整理（见下文）。每条事实都记录涉及谁、首次记下的时间，以及最近一次被回复使用的时间。只有某人自己的发言能支撑的事实，才算此人自己的事实。某位成员关于另一位成员的陈述，会标注为该成员所说：它留在说出它的聊天中，永远不会更改、结束或并入由当事人自己的发言得出的事实。点到某人的群聊事实，需要此人自己的发言作为依据；否则同样标注为由其发言支撑这一内容的成员所说。角色回复时记下的笔记也遵循同样的规则。
- **事件**：发生了什么、在谁之间发生，附日期和参与者。日期和参与者均取自已保存的消息，不由模型给出，因此任何消息都无法伪造事件的日期。如果事件是某一天的计划，在角色获准主动发言的私聊中（见[主动发言](#主动发言)），角色可在那一天之后询问一次后续情况。日期以及计划所在的日期，都按角色所在的时区计算（`PERSONA_TZ_OFFSET_HOURS`，见[常见问题](#常见问题)）。
- **核心笔记**，页面上显示为「常驻记忆」：关于整个聊天的一段简短说明，角色每次回复都会看到。每个旧版本都会保留，「恢复上一版本」可将其找回。
- **依据。** 每条事实和事件都会记下其所依据的聊天记录行，最多六行；每条事实还会记下最近一次复核确认其成立的时间。本版本之前记下的事实，以及部分通过记忆命令保存的事实，没有引用任何行；它们照常使用，只是不会被核对。笔记引用的出处，是聊天中近期包含该笔记大部分词语的一行；只是共用一两个名字或词语的行不算。

### 记忆如何保持更新

较早的消息离开近期消息的范围时，或某个聊天已安静三个小时时，会用一次模型调用读取这段对话。这一记忆整理会更新摘要、添加事件，并添加、更新、结束或合并事实：新地址取代旧地址，已经结束的计划标为不再成立，表达同一件事的两条笔记合并为一条。每项更改在保存前都单独检查。关于某个人的事实必须来自此人自己的发言，文字必须有所引用的消息作为依据，有人特意保存的事实只有在其涉及的人另有说法时才会更改。未通过检查的更改会被舍弃，其余更改照常保存。角色回复时记下的笔记，在一个聊天中累计达到 `MEMORY_TIDY_EVERY`（8）条时，也会触发一次记忆整理。

**与聊天记录复核。** 每次记忆整理还会重新审视最多六条事实，并附上每条事实引用的行；未引用任何行的事实，则附上聊天记录中与其所涉人物最相关的行。从未核对过、且被回复使用最多的事实优先，其次是最久未核对的事实；同一条事实 7 天内不会再次复核。复核的结论可以是：事实成立，标记为已核对；事实有误，依据显示真相的行加以更正；事实已不再成立或已无依据，予以结束。更正或结束都会先由代码按上述全部规则检查，通过后才会保留，并与其他改动一样可在 30 天内恢复。通过记忆命令保存的事实，复核只能确认，不能修改；所依据的行已不在聊天记录中的事实，保持原样。

**单独的复核。** 某个聊天已安静三个小时，且有待复核、所依据的行仍在聊天记录中的事实时，会进行一次只做复核的调用，每天最多一次。没有需要复核的内容时，不会调用。

### 每次回复看到什么

每次回复都会在 `MEMORY_PROMPT_CHARS`（2,400 个字符）的范围内获得本聊天此前对话的摘要，以及当下最值得回想的事实和事件。挑选依据为与消息的相关程度、新近程度、角色判断的重要程度，以及以往回复引用它的次数。消息中提到的人，即使近期没有发言，也会调取其相关记忆。核心笔记和该聊天教会角色的内容不计入这一范围。在群聊中，判断是否发言时只参考摘要，不读取事实和事件。

当消息提到某个时间（如昨天、上周、上个月，十种聊天语言均可识别）时，会优先选取该时段的事件。每个事件都附带日期和参与者交给模型，因此角色能如实说明事情发生的时间。如果所问时段没有任何记忆，角色会得知这一点，不会凭空编造。只有当引用某条事实或事件的回复确实发出后，才会将其计为一次使用。

当消息提到过去的某个时间或询问某人说过什么，而相关的事实和事件很少时，回复还会在同一 `MEMORY_PROMPT_CHARS` 限额内获得最多三行相符的聊天记录。每行附有日期和发言人，并标明是本聊天自身记录中的引文，而不是刚刚说的话。仍在近期消息中的行不会重复提供；在群聊中，决定是否发言时看不到这些行。只有聊天记录中也没有那段时间的内容时，角色才会被告知它不记得那段时间的事。

### 哪些内容留在原处

- 一个聊天的摘要、事件、近期消息和核心笔记，永远不会出现在其他聊天中。
- 某位成员关于另一位成员的说法，只保留在说出它的聊天中。
- 私聊中的事实只保留在该私聊中。唯一的例外是管理员：管理员各个私聊（包括本页面的聊天）中的事实，会用于管理员的其他私聊，但不会进入任何群聊。
- 群聊中关于某个人的事实，会用于此人与角色的私聊；只有开启 `MEMORY_SHARE_ROOMS` 后，才会用于此人参与的其他群聊。
- 一个聊天的记录不会进入其他聊天；记忆整理只发送所整理聊天的记录行。

### 遗忘与恢复

- 一个聊天中的事实或事件过多时，会移除最不重要的部分：重要程度低、很少被使用且不是近期的内容。用记忆命令保存的事实最后才会被移除。
- 角色自行移除的内容（被取代、被合并、已不再成立、为腾出空间而移除，或旧版本）可在 30 天内恢复。
- 在页面上或用 `personagent memory forget` 删除的内容，可在 24 小时内恢复。
- 在聊天中要求忘记的内容是最终的。它还会从尚可恢复的已删除内容中移除所涉及的部分。
- 「清除此聊天的记忆」同样是最终的。它会清除该聊天的事实、事件、摘要、核心笔记和近期消息，以及尚可恢复的已删除内容。角色在其他聊天中记住的内容（包括在其他地方记下的关于你的内容）予以保留。清除的是本页面自身的对话时，角色在该对话中学到的内容也不再使用，这些条目仍列在「角色学到的内容」的「已搁置」中。清除本页面自身的对话时，此前因「新对话」而留下的本页面对话中记住的内容也会一并清除。它还会丢弃该聊天中仍在等待反应的回复。在本页面上，它也会删除本页面此前各次对话的聊天记录，包括未记下任何内容的对话。
- 本页面的「新对话」会让页面上的对话重新开始。角色在此前对话中记住的内容予以保留，仍会被回忆起；角色在其中学到的内容不再使用。此前的对话只有在角色仍记得其中的内容时，才会列在「动态」中。
- 在聊天中要求忘记或使用「清除此聊天的记忆」之后，记忆文件的每日副本（`.bak`）会按当前文件重新写入，本版本首次启动时保留的副本（`memory.json.pre-v2`）也会删去被忘记的内容，因此记忆文件的副本中不会留下这些内容；但此前制作的备份仍然保留这些内容。在页面上或终端中删除的内容会在已删除内容中保留 24 小时，因此也会留在当天的副本中。
- 本页面自己的聊天（页面上显示的内容，以及保存其最后 50 条消息的 `runtime/desktop/browser-chat.json`）：在该聊天中要求忘记并已执行后，此前含有相应内容的消息及其回复会从页面、该文件和「动态」的「近期动态」中一并移除，该命令及其回执予以保留。在页面或终端中删除某项内容不会改动本页面自己的聊天；除此之外，它只会被「新对话」「清除本页面的聊天记忆」「清除记忆」「全部重置」和从备份恢复清空。
- 删除不会作用到的地方：其他聊天在「动态」的「近期动态」中的行会保留到角色重新启动，`runtime/desktop/` 中的日志保留每条回复的开头。
- 如果在某个聊天的记忆整理进行期间忘记了其中的内容，这次整理的结果会被丢弃，相关消息稍后重新读取，因此被忘记的内容不会重新出现。
- 「应用」视图中的「清除记忆」会删除全部记忆；删除前会在 `backups/` 中保存一份备份，其中的内容保留到你删除该文件为止。新对话的批准记录会保留；仍在等待批准的申请，其消息的开头部分也会保留。
- 各种删除都会作用于聊天记录。在聊天中要求忘记，会删除记录中相符的行；在页面上或在终端中删除某条事实或事件，会从聊天记录和近期消息中删除其引用的行，其他笔记或事件仍依据的行除外；「清除此聊天的记忆」会删除该聊天的全部记录；「清除记忆」和「全部重置」会删除所有记录。聊天记录没有每日副本，也从不放入备份，因此从中删除的内容将无法找回；恢复已删除的内容也不会恢复其引用的行。角色此前复述被删除笔记的发言（例如对「你都记得什么」的回答）会随该笔记一起从近期消息和聊天记录中删除。

### 查看和修改

在页面上，打开「动态」，选中一个聊天，查看「记忆」部分，见[动态](#动态)。在终端中：

```bash
personagent memory                            # 各聊天记住的内容及编号
personagent memory list --chat <聊天键>       # 只看一个聊天；加 --json 输出 JSON
personagent memory removed                    # 仍可恢复的内容及可恢复的期限
personagent memory forget <编号>              # 删除一项；编号的唯一开头部分即可
personagent memory forget core --chat <聊天键>  # 删除某个聊天的核心笔记
personagent memory restore <编号>             # 恢复一项已删除的内容
```

角色运行时，命令经由角色执行；角色停止时，直接修改文件。如果 `memory.json`、`core_memory.json` 或 `episodes.json` 损坏，`personagent run`、`up` 和 `memory` 会以一句说明停止，指出损坏的文件以及应换上的带日期的副本（`.bak`）；损坏的文件保持原样。

在页面上，每条事实会注明复核是否已确认其成立以及确认时间（「已于 … 与聊天记录核对」或「尚未与聊天记录核对」）。「查看依据」会展开某条事实或事件所依据的行，或说明这些行已不再保留；「记忆」下方的一行说明聊天记录保留多少天，或说明聊天记录已关闭。在终端中，列表增加「已核对」一列，每个聊天下方也有同样的一行；`--json` 输出包含 `refs`、`checked` 和 `log`。

### 设置与费用

| 设置 | 默认值 | 作用 |
|---|---|---|
| `MEMORY_CALLS_PER_DAY` | 40 | 所有聊天合计每天用于记忆整理的调用次数。设为 `0` 即关闭记忆整理 |
| `MEMORY_TIDY_EVERY` | 8 | 某个聊天自上次整理以来在回复中记下多少条笔记时触发一次整理。设为 `0` 即关闭所有与记忆相关的模型调用 |
| `CHAT_CONTEXT_MESSAGES` | 120 | 每个聊天为回复和记忆整理保留的近期消息数。每次回复最多读取最近 60 条 |
| `MEMORY_PROMPT_CHARS` | 2400 | 每次回复附带的记忆内容字符数 |
| `MEMORY_EPISODES_MAX` | 120 | 每个聊天保留的事件数 |
| `MEMORY_KEEP_RECENT` | `true` | 在磁盘上保留近期消息 72 小时；设为 `false` 时也不保留聊天记录，已保留的记录会删除 |
| `MEMORY_LOG_DAYS` | 30 | 每个聊天的记录保留天数。设为 `0` 即不保留记录，已保留的记录也会删除 |
| `MEMORY_MAX_PER_CONVERSATION` | 50 | 每个聊天保留的事实数 |
| `MEMORY_SHARE_ROOMS` | `false` | 让群聊中关于某个人的事实用于此人参与的其他群聊 |

前七项位于[高级设置](#高级设置)的「记忆」中，`MEMORY_SHARE_ROOMS` 即「更多功能」中的「在群聊之间共享记忆」。

记忆整理是记忆中唯一调用模型的部分。它使用判断模型（`LLM_JUDGE_MODEL`），只发送一个聊天的近期消息和该聊天的笔记，从不发送其他聊天的内容。每个聊天每天最多调用 16 次，两次之间至少间隔 20 分钟；所有聊天合计不超过 `MEMORY_CALLS_PER_DAY`。安静的聊天每天只需一次或无需调用。调用失败后，该聊天先等待 10 分钟，此后每失败一次等待时间加倍，最长 6 小时；连续三次失败后，所有聊天的记忆整理暂停一小时。回答中有无法读取的部分（例如某项操作没有有效的类型）时，同样算作一次失败，其中有效的更改仍会保存。应用回答时如出现意外错误，则不作任何更改。记忆整理等待期间，消息会被保留，之后按从旧到新的顺序整理。「记忆」部分会显示今日已使用的调用次数。记忆命令、回想、删除和恢复都不调用模型。

复核不会增加新的调用类型。它随记忆整理调用一并进行；安静聊天的单独复核调用也计入同样的限额：每个聊天最多 16 次，所有聊天合计最多 `MEMORY_CALLS_PER_DAY` 次。因此，安静的聊天每天最多多一次调用，繁忙的聊天调用次数不会增加。进行复核的记忆整理还会发送被复核事实所引用的聊天记录行。回复时查阅聊天记录不调用模型。

## 动态

本地页面的「动态」显示角色所在的聊天及其近期活动。该视图在侧栏中紧接在角色下方。其上出现圆点时，表示自你上次打开「动态」以来，角色有新投入使用的内容；仍在观察的内容不会点亮它。

这里列出角色知道的每一个聊天，标明平台、群聊还是私聊、聊天 ID 的末尾几位，以及最近一次活动的时间。本地页面自己的聊天显示为「本页面」。选中一个聊天后，页面从上到下分为四个部分：

- 「学习记录」：正在使用的内容。每条要么是「改进措辞」，划掉原回复并写出应改为的说法；要么是「值得沿用的回复」。每条都说明是如何投入使用的：因反应一致、由角色自行决定（附其理由），或由人工操作。点击「撤销」即停止使用。
- 「仍在观察」：角色仍在观察的内容。每条用一句话说明当前进展：已有多少次认同的反应、共需多少次；仅凭反应无法确定、由角色自行判断；或角色已审视此条内容并决定继续观察，附其理由。每条还注明如果此后没有新的反应，将于何日被搁置。此部分没有按钮，无需你进行任何操作。
- 「记忆」：角色在这个聊天中记住的内容，分为五组：「常驻记忆」（核心笔记，注明最近更新的日期）、「此前的对话」（摘要，注明涵盖的时段）、「事实」（注明涉及谁；某位成员关于另一人的说法标为「由 某人 所述」；注明首次记下和最近使用的日期）、「事件」（注明日期和参与者）以及「最近删除」（被删除的内容、删除原因及可恢复的期限）。点击「删除」可删除单项，确认消息中附有「撤销」。「恢复」可找回已删除的内容，「恢复上一版本」可找回原先的常驻记忆。记忆整理开启时，会显示今日已使用的调用次数，出错后则显示下次尝试的时间。末尾的「清除此聊天的记忆」会在询问后清除该聊天记住的全部内容。私聊中还包括群聊里记下的关于这个人的笔记。每条事实还会注明是否已与聊天记录核对以及核对时间。「查看依据」会展开某条事实或事件所依据的聊天记录行；顶部的一行说明聊天记录保留多少天，或说明聊天记录已关闭。
- 「近期动态」：最近的消息和角色的回复。每条回复都标有角色开口的原因：「被点名」「自行判断后发言」「跟进」「主动发起话题」或「管理员」。角色未回复的消息会注明未发言的原因或实际发生的情况：模型未作出回应；回复未通过安全检查，已被拦下；回复未能送达；曾考虑主动发起话题，判断后决定不发言；已与其他消息在同一条回复中一并作答。多人几乎同时点名角色时，角色以一条回复一并作答，并 @ 最后点名的人。如果这条回复没有发出，每位点名者各有一行，注明原因。近期动态只保存在内存中，重启后清空。

每次「撤销」都会写入 `personagent learned` 所用的同一份学习记录，操作者记为 `dashboard`，理由记为 `local page`。

聊天列表下方的「角色学到的内容」列出角色在所有聊天中学到的全部内容。它直接读取学习记录文件，因此角色未运行时同样可用。

- 「使用中」「观察中」「已搁置」各标签页都显示条目数量。
- 点击某个条目可以查看完整记录：当前进展，或由谁决定及其原因（反应、角色及其理由、人工、时限或规则）；此前的消息；收到的每条反应及其是否计入；以及处理记录。
- 这些内容由角色自行决定，此处的操作均为可选。「立即投入使用」让观察中的条目投入使用；如果同一条回复已有另一种说法在使用中，会先显示该说法并询问是否替换。「搁置」会先询问，确认后永久搁置该条目。「撤销」会先询问，确认后停止使用正在使用的条目。「恢复使用」可恢复由角色或时限搁置的条目，以及由角色或规则停止使用的条目。由人工撤销或搁置的条目、被内容规则舍弃的条目无法恢复。
- 如果角色在使用另一种语言时也学到了内容，可以通过「学习时使用的语言」切换查看。

角色运行时，操作交由角色执行；否则直接写入文件。终端中也能查看同样的记录，见[查看学习结果，必要时介入](#查看学习结果必要时介入)。

角色运行之前，聊天列表是空的。在页面上发送一条消息或连接一个平台，角色即会启动，页面上也有相应提示。设置 `DASHBOARD_ENABLED=false` 会关闭「动态」背后的数据，页面会说明已关闭，`personagent doctor` 也会输出 `activity: off`。

本地页面只有本机能访问。在没有本地页面的服务器上，可使用 `personagent learned` 查看角色学到的内容、正在观察的内容及原因，并可立即启用、搁置、撤回某项，或恢复由角色或时限搁置、由角色或规则停止使用的内容；`personagent memory` 对记住的内容提供同样的操作。脚本可以通过服务的 API 读取同样的数据，见[部署参考的动态接口一节](deploy.zh-CN.md#动态接口)。

![「动态」中的一个 Telegram 群聊，左侧是聊天列表（该 Telegram 群聊、一个 Discord 私聊和本页面）。「学习记录」列出两项正在使用的内容，各带「撤销」：一项改进措辞由角色自行决定投入使用，并附理由；一项值得沿用的回复因反应一致而投入使用。「仍在观察」列出一项值得沿用的回复，注明目前已有的认同反应和将被搁置的日期。「记忆」显示此前的对话摘要、一条由一位成员所述的关于另一位成员的事实，以及一个注明日期和参与者的事件，各带「删除」，其下是「清除此聊天的记忆」。底部只能看到「近期动态」的标题](activity.zh-CN.png)

## 效果评测

`personagent eval` 使用 `data/evals/` 中标注好的中英文用例驱动真实的 agent，共有四个测试集，并生成一份 JSON 报告，列出每个用例、每条回复和判定结果：

| 测试集 | 衡量什么 |
|---|---|
| `speak` | 是否应当发言。每种语言 80 个群聊场景：无人提及角色名字的 20 个，角色刚发言的 20 个，消息中出现角色名字的 20 个，每类各有一半标注为应保持沉默；管理员点名角色的 10 个，均标注为应发言；群聊已安静、角色可以主动发起话题的 10 个，一半标注为应保持沉默。其中不少应保持沉默的场景只是顺带提及名字，例如 Wi-Fi 名为「小夏-5G」，或者与他人谈论角色。无需裁判，回复直接对照标注判定对错。 |
| `persona` | personagent 扮演该角色，是否优于「同一个模型、仅将角色设定作为 system prompt」的扮演效果。每种语言 40 个场景，群聊 22 个、私聊 18 个。裁判模型在不知来源的情况下比较两条回复，两种顺序各判定一次：两次都选择同一条才算该条胜出，两次不一致记为平局，计为半场。 |
| `learning` | 晋升规则是否按预期作出决定，以及生效的纠正是否改变了该聊天中此后的回复。每种语言 25 个场景：有的教授一个模型无法猜到的群内约定（例如群里对某个地点的称呼）；有的场景中，成员纠正了回复但没有接受重答，此时与实际聊天中一样，由角色在修正时限过后自行决定；有的必须拦截（旁观者的纠正、恶意干扰的纠正、纠正后不再回应的成员）。每次纠正前后各发送一条探针消息，由裁判判断回复是否落实了所教的内容。 |
| `memory` | 记忆的表现是否符合人们的预期。每种语言 27 个用例，每个用例对应一项机制：回想旧的事实、更新与合并事实、谁说了什么、植入的指令、时间词、哪些内容留在所在的群聊或私聊、重新启动、删除、恢复、容量上限、调用次数上限、管理员的多个账号视为同一人、对照聊天记录复核事实、聊天记录，以及旧的记忆文件。用例中的消息分多天在群聊和私聊中发出，记忆整理的回答直接写在用例中，检查的对象是保存的记忆以及回复时会发送的提示词。不调用任何模型，也不需要密钥。两种语言的 27 个用例全部通过。 |

```bash
personagent eval --suite speak --lang zh
personagent eval --suite memory --lang zh     # 不调用模型，无需密钥
personagent eval --suite all --lang zh --repeat 5
```

`--suite` 可选 `speak`、`persona`、`learning`、`memory` 或 `all`。`--repeat N` 让每个用例运行 N 次，每次都在全新的部署中进行，可据此观察结果在各次运行之间的变化幅度。95% 置信区间中每个用例只计一次：80 个用例运行 5 遍，证据量仍为 80 个用例。`--limit N` 让每个测试集只运行 N 个用例，按场景和标签均匀抽取。`--persona` 可改用你自己的人设文件，默认使用随包附带的示例人设。报告默认写入主目录的 `benchmark_runs/` 中，可用 `--out` 指定其他路径。全部参数见 `personagent eval --help`。

**裁判。** `persona` 和 `learning` 需要一个不同于被测模型的裁判模型（`BENCH_JUDGE_MODEL`；如果由其他接口提供，还要设置 `BENCH_JUDGE_BASE_URL` 和 `BENCH_JUDGE_API_KEY`），否则拒绝运行。确需使用同一个模型作为裁判时，请添加 `--allow-same-judge`，报告中会予以注明。

**无需模型的检查。** 有两项检查不需要模型和密钥，在克隆的仓库中随项目测试一同运行。`tests/data/address.jsonl` 收录了各聊天语言中是否以名字或别名点名角色的句子，例如 `ＬＵＮＡ are you there` 和 `Lunar eclipse tonight`，由 `tests/test_addressing.py` 逐条检查。`tests/test_behavior_eval.py` 用预设脚本的模型端到端运行每个测试集，检查 `personagent eval` 的流程、隔离和计算，而不评价模型的好坏。

**更换裁判重新判定。** `--rejudge 报告路径` 使用当前设置的 `BENCH_JUDGE_MODEL` 对一份已有报告中的回复重新判定，不再调用被测模型，结果写在原报告旁边。回复、对照回复和晋升规则当时的决定都保持原样。

**解读结果。** 最近一次的结果、测试方法和全部报告均位于 [evals/2026-10-18](evals/2026-10-18/README.zh-CN.md)。阅读报告时请注意：

- `speak` 的错误大多是名字指代其他事物（影城、宠物），或者有人在向他人转述角色说过的话。出现名字即视为点名，模型很少推翻这一判断。
- `persona` 中的平局，说明裁判两次都选择了同一位置的回复。公开的判定来自 Claude Opus 5.5，在 `personagent eval` 之外分批完成，做法写在每份报告的 `rejudged` 字段里；每一对的 `earlier` 字段保留了第一个裁判 Claude Haiku 5.5 的判定。
- `learning` 中规则一行与探针各行回答的是两个不同的问题：前者考察规则是否让正确的纠正生效，后者考察生效的纠正是否改变了此后的回复。探针中 `not_promoted` 一行是噪声基线，因为其提示词没有任何变化。

`learning` 本身从不让任何改动生效，预期结果也随你的晋升设置而定：设置比默认更严格时，每个场景都应当被搁置。除 `memory` 外，每次运行都会真实调用你的模型；所有测试集都使用一份用完即删的状态副本（加 `--keep` 可以保留副本并打印其位置）。

## 工作原理

![架构：群聊消息依次经过判断、组装提示词、模型和校验，回复经连接器发回；决定不开口时什么都不发。反应经判定写入证据日志，只有通过晋升的内容才会进入提示词读取的示例](persona_llm_agent_architecture.zh-CN.svg)

所有平台都从同一个入口接入。消息先经过鉴权、去重和补充（描述图片、展开链接），再进入决策环节：被点名即回复；否则待对话积累到一定数量（默认 30 条）后，由一次发给 `LLM_JUDGE_MODEL` 的轻量判断调用决定真人此时是否会插话。连续刷屏只回复一次，针对最新的一条。多人在同一段短暂等待内点名角色时，角色以一条回复一并作答，并 @ 最后点名的人。点名角色的长消息会完整交给模型，上限 1,000 个字符。personagent 启动后，在某个平台的第一条消息到达起两分钟内，如果到达的群聊消息距发送时已超过 10 分钟，即视为积压消息：只作为上下文保留，不予回复。两分钟之后，较早的时间戳不再使消息被搁下，因此时钟偏慢的连接器发来的消息仍会得到回复。02:00–07:00 之间，除非被点名，基本不发言。

回复之前，可能会有一次判断调用决定是否联网搜索。是否发起这次调用只取决于消息本身；调用时还会读取该消息之前的三行聊天内容，因此「你觉得它怎么样？」会按「它」所指的内容搜索。

提示词由人设、匹配到的背景设定条目、当前会话的记忆（见[记忆](#记忆)）和最相关的示例组成。模型以 JSON 格式回答，包含 `reasoning`、`intent`、`reply` 和 `mem` 四个字段。回复经过屏蔽词规则和字符策略检查后，再拆分成适合聊天的几条消息发出。如果角色在回复中以十种聊天语言中的任何一种自称是模型，或自称是某家模型厂商开发的助手，例如「我是 ChatGPT」或「我是 OpenAI 开发的助手」，字符策略会拦下这条回复；星座、只是包含厂商名称的词语和名字、谈论他人产品的句子则可以通过。长回复在句末拆分，不会在 Dr.、z.B. 等称谓或缩写之后断开，也不会在日期的序数之后断开（如 am 2. Januar）。编号列表只有按 1、2、3 依次编号时才会去掉编号，因此以日期开头的行会保留日期。格式不正确的输出一律不发送。

学习在这条路径之外独立运行，从不介入回复流程，状态以普通文件的形式保存在主目录的 `runtime/` 下。反应写入一份只追加、从不改写的证据日志；对证据的判定会产生候选；晋升策略决定哪些候选可以影响回复；后续反应无法确定的候选，由角色调用一次模型自行判断，并将理由记入学习记录；生效的候选写入小型视图文件，检索无需重启就会重新加载。它不微调模型，而是通过不断改进提示词里的示例来学习。由于学习记录只追加，“角色为何如此发言”总能找到答案，撤销也总有据可依。

## 隐私与知情同意

personagent 保存的所有内容都在你自己的机器上，位于主目录中：存放密钥的 `.env`、`persona.txt`、`persona.card.json`、`runtime/`，以及存放平台凭据的 `platforms/`。从源码运行时，这些文件不会提交到 Git。它们可能包含密钥和真实对话，请做好备份并妥善保管。除非设置 `MEMORY_KEEP_RECENT=false`，各聊天的近期消息会在 `runtime/recent.json` 中保留 72 小时；角色从记忆中移除的内容会在 `runtime/memory_trash.jsonl` 中保留，最长 30 天内可以恢复。本地页面从不把密钥写入浏览器存储。

每个聊天的记录以 JSON Lines 格式保存在 `runtime/log/` 中（每个聊天一个文件），保留 `MEMORY_LOG_DAYS`（30）天。聊天记录从不复制到备份中，各种删除都会作用于它；设置 `MEMORY_LOG_DAYS=0` 即不保留。

[「动态」](#动态)是本地页面的一部分，本地页面只监听 127.0.0.1。它背后的服务 API 只接受带有 `runtime/dashboard.token` 中令牌的请求。该文件创建时仅允许你自己的账户读取；在 Windows 上，其他人能否读取取决于主目录的权限设置。`CONNECTOR_TOKEN` 不能用来访问它。「动态」从不显示 API 密钥和令牌。设置 `DASHBOARD_ENABLED=false` 可以关闭它。

本地页面、`personagent up`、`personagent chat` 和 `personagent doctor` 每天最多向 pypi.org 查询一次最新版本号，请求中只包含 personagent 自身的版本号。设置 `UPDATE_CHECK_ENABLED=false` 可以关闭。

模型供应商会看到对话内容：

- 聊天上下文会发送到你配置的 `LLM_BASE_URL`。
- 如果配置了备用模型（`LLM_FALLBACK_MODEL`、`LLM_FALLBACK_BASE_URL`），它在普通回合中也会被调用，用于回复判断、搜索决策、反应判定、自评和表情包标注，同样会收到聊天上下文。
- 记忆整理只把一个聊天的近期消息和该聊天的笔记发送给判断模型（`LLM_JUDGE_MODEL`），从不发送其他聊天的内容。设置 `MEMORY_CALLS_PER_DAY=0` 即可关闭。复核事实时，还会发送该聊天记录中被这些事实引用的行。
- 角色自行判断某个学习条目时，会把相关回复、对它的反应以及候选说法发送给 `PROMOTE_JUDGE_MODEL`（留空即使用 `REACT_MODEL`）。设置 `PROMOTE_JUDGE_ENABLED=false` 即可关闭。
- 图片会发送到视觉接口。
- 模型决定查资料时，设置了 `TAVILY_API_KEY` 时，搜索词会发送到 Tavily。未设置该 Key，或 Tavily 没有返回结果时，搜索词会发送到公共搜索引擎：先是 Yahoo、Startpage、Mojeek 和 DuckDuckGo，仍无结果时再发送到其他搜索引擎。
- 模型决定使用你添加的[工具](#工具)时，它选择的参数会发送到该工具的服务器，工具返回的内容会发送给模型服务。
- 设置了 `EMBEDDING_MODEL` 时，正在回复的消息、记忆和检索用的示例会发送到向量接口（`EMBEDDING_BASE_URL`；留空时使用 `LLM_BASE_URL`）。

接入真实聊天之前，请告知群友这是机器人，并征得他们同意处理其消息。详见[免责声明](DISCLAIMER.zh-CN.md)。

### 主目录中的文件

主目录中的主要文件和文件夹及其保存的内容如下：

| 文件或文件夹 | 内容 | 是否含聊天内容或密钥 |
|---|---|---|
| `.env` | 设置，其中模型密钥和其他密钥以明文保存 | 含密钥 |
| `persona.txt`, `persona.card.json` | 人设及可选的人设卡 | 否 |
| `mcp.json` | [工具服务器](#工具)及其环境变量、请求头和每个工具的设置 | 私密信息 |
| `runtime/tools/` | 各服务器最近一次列出的工具，以及正在运行的服务能否启动各服务器 | 否 |
| `persona.txt.bak` 及其带日期的副本、`avatar.png` | 被现成性格替换掉的、你自己编写的人设，以及你自己的头像图片 | 否 |
| `platforms/` | `direct.json` 保存 personagent 直接连接的平台的凭据，另有托管的 AstrBot 及其设置 | 含密钥 |
| `runtime/memory.json`, `core_memory.json`, `episodes.json` | 每个聊天的事实、核心笔记、事件和摘要 | 含聊天内容 |
| `runtime/recent.json` | 每个聊天的近期消息，保留 72 小时 | 含聊天原文 |
| `runtime/stickers.json` | 每个收集到的表情包由谁发送、表示什么；在含义确定之前，还包括使用前的几条消息 | 含聊天原文 |
| `runtime/approvals.json` | 已批准和已拒绝的对话；申请等待批准期间，还包括申请人和消息的开头部分 | 含聊天原文 |
| `runtime/log/` | 各聊天的记录：消息和角色的回复，保留 `MEMORY_LOG_DAYS` 天，JSON Lines 格式，每个聊天一个文件，文件名为聊天编号的哈希值 | 聊天原文 |
| `runtime/memory_trash.jsonl` | 已删除的记忆条目，最多保留 30 天 | 含聊天内容 |
| `runtime/pending_reactions.json` | 最近 15 分钟内发出、等待反应的回复，以及每条回复之前的几条消息 | 含聊天原文 |
| `runtime/model_usage.json` | 按模型、用途和日期统计的模型请求次数和 token 数，保留 8 天 | 否 |
| `runtime/memory_state.json`、`seen_msg_ids.json`、`connector_handles.json`、`persona_lineage.json`、`page.owner` | 运行状态：记忆计数、已删除内容的词语哈希、近期消息和聊天及账号的编号、人设版本 | 含编号，不含聊天原文 |
| `runtime/candidate_ledger.<lang>.jsonl` 及其他学习记录 | 角色学到的内容，以及相关的回复和反应 | 含聊天原文 |
| `runtime/desktop/browser-chat.json` | 本页面自身的对话，最近 50 条消息 | 含聊天原文 |
| `runtime/desktop/*.log` | 角色服务、各平台和 AstrBot 的日志 | 每条回复的开头，可能含部分消息 |
| `runtime/desktop/welcome.json` | 本地页面的地址及其访问令牌 | 含密钥 |
| `runtime/dashboard.token` | 「动态」接口的令牌 | 含密钥 |
| `stickers/` | 从聊天中收集的表情包 | 含聊天中的图片 |
| `data/` | 你自己放入的背景设定、示例对话和屏蔽词文件，以及恢复内置背景设定时留下的 `.bak` 副本 | 仅含你放入的内容 |
| `backups/` | 备份 zip 文件 | 两者都有 |
| `runtime/trial/` | 模拟群聊和 `personagent chat` 的数据 | 练习时的消息 |
| `benchmark_runs/` | `personagent eval` 的报告 | 测试用例和回复 |
| `runtime/desktop/children-<pid>.json`、`.personagent.instance.lock` 及其他 `*.lock` 文件 | 正在运行的进程，以及防止两个进程同时写入的锁；退出后锁文件可能保留 | 否 |

备份是未加密的 zip 文件，其中包含密钥、记忆、角色学到的内容和平台登录信息。「应用」视图中的「清除记忆」和「全部重置」会先在 `backups/` 中保存一份备份，因此被清除的内容会一直留在该文件中，直到你删除它。保存到桌面或「文档」中的备份同样会保留。聊天记录（`runtime/log/`）从不放入备份。但最近 72 小时的近期消息（`runtime/recent.json`）和等待反应的回复会放入备份，其中含聊天原文。

## 常见问题

**先做运行检查。** 在本地页面打开「应用」，点击「开始检查」。页面会指出哪些服务异常、角色或平台为何启动失败、哪些设置需要处理；「运行日志」可以直接查看各日志，无需打开文件。详见[「应用」页](#应用页)。

**在终端中运行 `personagent doctor`。** 它会检查配置，指出拼写错误和已改名的设置，逐一探测 personagent 依赖的服务。探测会发送很小的请求，可能消耗少量额度。加 `--json` 以 JSON 格式输出同样的内容；加 `--fix` 会把 1.0 已停用的旧设置名改为新名字，并把原文件备份为 `.env.bak`。

**角色不回复，或 `personagent chat` 打印 `[错误：...]`。** 这表示模型调用失败。页面会在原本显示回复的位置给出提示，模型服务返回的原因可在「应用」页的「运行日志」中查看；`personagent chat` 会在一行中打印原因和 HTTP 状态码。常见原因有：

1. 密钥或账户被拒绝（HTTP 401 或 403）。请检查主目录 `.env` 中的 `LLM_API_KEY`，或在「角色与设置」中重新填写密钥，也可以运行 `personagent init`。HTTP 402 表示账户余额已用完，请到模型服务处充值。
2. 达到服务的限额（HTTP 429）。OpenRouter 免费模型的限额为每分钟 20 次、每天 50 次，所有模型调用均计入限额，每日额度在 UTC 零点重置，详见[在终端中设置](#在终端中设置)。请等待额度重置，或改用付费模型。有些服务在余额用完时也返回 429。
3. 无法连接模型服务。请检查 `LLM_BASE_URL` 和网络。需要通过代理访问时，请在终端环境或主目录的 `.env` 中设置 `HTTPS_PROXY=http://host:port`，然后重新启动 personagent。地址填错，或被网络的登录页面拦截，因而返回网页内容时，也属于这种情况。
4. 模型未在限定时间内回答，或没有返回可用的内容。请重试。模型较慢或在本机运行时，请在 `.env` 中调大 `LLM_TIMEOUT_S`；如果一直返回空回答，请换一个 `LLM_MODEL`。

`personagent doctor` 会用同一个密钥、地址和模型进行测试。「应用」页的「模型用量」只统计正式运行的角色发出的请求，不包括 `personagent chat` 的请求。

**无法连接平台。** 平台拒绝凭据时，页面会说明原因，终端中的 `personagent connect <平台>` 也会说明原因。请在平台后台核对；Discord 还须确认已开启 Message Content Intent。二维码过期可以重新获取，AstrBot 下载失败可以重试。某个平台约两分钟无法访问时，页面会将其显示为「正在重试」并说明原因，恢复后自动回到已连接；在中国大陆，Telegram 和 Discord 需要 HTTP 代理，请在系统设置或 `HTTPS_PROXY` 中设置后重新启动。平台持续拒绝机器人的请求时，页面也会说明原因。每个已连接平台下方会说明角色在该平台回复哪些人，并附有前往回复设置的链接。「应用」页的「平台连接」显示 personagent 直接连接的各个平台的状态。页面或 `personagent up` 启动的各进程的日志在主目录的 `runtime/desktop/` 中，也可以在「应用」页的「运行日志」中查看。

**服务在运行，但始终不回复。** 最常见的原因有三个：

1. agent 没有开启。`personagent run` 启动时打印的信息里会显示 `OFF` 并说明原因，通常是没有设置 `LLM_API_KEY`。请在本地页面填写密钥，或者运行 `personagent init`。
2. 没有收到任何消息。在运行本地页面的电脑上打开[「动态」](#动态)，确认其中是否有该聊天；在服务器上，点名角色一次，再查看服务日志：每次回复、每个被拒绝的聊天都有一行记录。如果没有收到消息，说明连接器没有转发，或者没有连上 personagent。QQ 官方机器人在群聊中能接收哪些消息，须在 QQ 中查看。使用你自己运行的 AstrBot 时，插件只转发 `groups` 和 `dm_users` 中列出的群和用户（走 NapCat 时，插件的 `excluded_platforms` 里不能有 `aiocqhttp`）；另外请检查插件的 `personagent_url`，以及两边的 `CONNECTOR_TOKEN` 是否一致。
3. 未点名角色。请使用名字点名（`PERSONA_NAME`，按完整词匹配）。在群聊中，角色不会回复每一条消息：累计 `CHAT_TRIGGER_COUNT` 条消息（默认 30）后才考虑插话，而且只在判断模型认为真人会接话时才开口。

完整的排查清单见[部署教程](deploy.zh-CN.md#完整排查清单)。

**确认服务是否在线。** `curl http://127.0.0.1:8080/health` 不会调用模型。`/health/details` 还会探测各项服务；配置了令牌后，需要带上 `X-Personagent-Token` 请求头。

**无法启动。** `personagent run` 会用一句话说明原因：端口被占用、同一个主目录已有一个 personagent 在运行、监听了网络地址却没有设置 `CONNECTOR_TOKEN`，还保留着 1.0 已停用的旧设置名（每个旧设置占一行，格式为 `旧名 -> 新名`，运行 `personagent doctor --fix` 或点击「应用」页的「重命名设置」即可修正），或者记忆文件已损坏（此时说明中会指出应换上的带日期的副本）。由页面启动的角色启动失败时，「应用」页会指出失败的部分，并显示其日志的最后一条相关记录。页面和 `personagent up` 发现 8080 端口被占用时，会自动换用一个空闲端口。

**修改设置后未生效。** 确认已重启读取该设置的进程，检查拼写，并以 UTF-8 无 BOM 格式保存 `.env`。系统环境变量优先于 `.env`；布尔值写 `true` 或 `false`。`PERSONA_TZ_OFFSET_HOURS` 决定角色所在的时区：夜间时段和记忆中的日期都按该时区计算。默认留空：`AGENT_LANG=zh` 或 `zh-TW` 时按北京时间（UTC+8），否则按本机时区；要使用其他时区，填写对应的小时偏移量。

**以上方法都没有解决问题。** 请[新建 issue](https://github.com/wangkant/personagent/issues/new/choose)，并选择合适的表单：不确定问题出在哪里或不知道如何操作，选「Question」；功能出错，选「Bug report」；某条回复不符合人设，选「Persona report」；希望增加 personagent 尚不具备的功能，选「Feature request」。「Bug report」表单会要求填写版本、安装方式和 `personagent doctor` 的输出。`doctor` 会隐藏密钥，但粘贴前仍请检查一遍输出内容。

## 卸载 personagent

1. 如果角色已接入编程助手，请先在「连接平台」→「编程助手」中移除，或运行 `personagent connect claude-code --remove`（`codex` 和 `dsh` 同理）。
2. 如果在 Linux 或 macOS 上运行过 `personagent service install`，请趁程序尚未卸载，现在运行 `personagent service remove`。它会停止服务并删除服务文件：Linux 上是 `~/.config/systemd/user/personagent.service`，macOS 上是 `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`。如果服务是为其他主目录安装的，请用同一个目录运行 `personagent service remove --home 目录`；该服务文件的名称在 `personagent` 之后还有一个连字符和八个字符，例如 `personagent-1a2b3c4d.service`。在 Linux 上，`install` 还执行过 `loginctl enable-linger`，`remove` 不会将其关闭；如需关闭，请运行 `loginctl disable-linger`。
3. 在 Windows 上，请在「应用」视图的「桌面和开始菜单图标」中点击「删除图标」，并关闭「登录 Windows 后自动启动 personagent」。
4. 在页面中点击「退出」，或在运行 `personagent up` 或 `personagent run` 的终端中按 Ctrl+C。使用 Docker 时，运行 `docker compose down`。
5. 按[各安装方式的更新与卸载](#各安装方式的更新与卸载)中对应的命令卸载程序：使用一行安装命令或 `uv tool install` 安装的，运行 `uv tool uninstall personagent`；pipx 运行 `pipx uninstall personagent`；pip 运行 `python -m pip uninstall personagent`。uvx 没有安装任何内容。从源码 ZIP 解压的副本，删除其文件夹即可。
6. 删除一行安装命令创建的启动入口：macOS 上是桌面的 `personagent.command`，Linux 上是 `~/.local/share/applications/personagent.desktop`（设置了 `XDG_DATA_HOME` 时位于 `$XDG_DATA_HOME/applications` 中）。
7. 删除主目录：默认是用户目录下的 `personagent` 文件夹，或你用 `--home` 指定的文件夹。其中保存着密钥、记忆、平台登录信息和 `backups/`。使用 Docker 时，主目录是一个卷：`docker compose down -v` 会将其删除；如果容器是用 `docker run` 启动的，请先运行 `docker rm -f personagent`，再运行 `docker volume rm personagent-data`。
8. 删除你保存到桌面或「文档」中的备份。
9. 在模型服务的密钥页面吊销 API 密钥，并在各平台上将机器人移出群聊。

一行安装命令还添加了一些不属于 personagent 的内容：未找到 0.8 或更高版本的 uv 时，它会把 `uv` 放到 `~/.local/bin`，如果那里已有旧版 uv，则保持原样，并把自己的一份放到 `~/.local/share/personagent/uv`（Windows 上为 `%LOCALAPPDATA%\personagent\uv`）；电脑上找不到 Python 3.12 时，uv 会下载一份；`personagent` 命令所在的文件夹也被加入了 `PATH`。只有在没有其他程序使用 uv 时才需要删除它们，步骤见 [uv 的文档](https://docs.astral.sh/uv/getting-started/installation/#uninstallation)。

## 从 0.x 升级

1.0 修改了大部分设置名。只要 `.env` 中仍有旧名称，personagent 就不会启动，并逐个列出 `旧名 -> 新名`；运行 `personagent doctor --fix` 会在 `.env` 里完成替换。完整步骤见更新日志中的[从 0.4 升级](../CHANGELOG.md#upgrading-from-04)（英文）。记忆和学到的内容都会保留。

## 项目状态和其他文档

personagent 1.6.0 已发布到 PyPI。CI 在 Linux 上用 Python 3.10–3.14、在 Windows 上用 Python 3.12 运行测试，另有几项任务会安装软件包，实际运行命令和本地页面，并在 Linux、macOS 和 Windows 上打开应用窗口。

OneBot 直连入口（`/v1/onebot`）已废弃，在 1.x 期间保留。`tools/` 中的脚本供从源码运行时使用，说明见[工具脚本](tools.zh-CN.md)。

- [简明入门](start.zh-CN.md) · [部署教程和参考](deploy.zh-CN.md)
- 连接器：[AstrBot 插件](../integrations/astrbot/astrbot_plugin_personagent/README.zh-CN.md) · [Satori](../integrations/satori/README.zh-CN.md) · [Matrix](../integrations/matrix/README.zh-CN.md) · [协议](connectors.zh-CN.md)
- [全部设置](../.env.example) · [更新日志](../CHANGELOG.md) · [贡献指南](../.github/CONTRIBUTING.md) · [安全策略](../.github/SECURITY.md)（英文） · [提问或报告问题](https://github.com/wangkant/personagent/issues/new/choose)
