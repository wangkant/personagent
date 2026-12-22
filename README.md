<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">An agent that behaves like a person, on every platform you use.<br>It has a character of its own, remembers, learns from the people it talks to, and judges for itself when to speak.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><strong>English</strong> · <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent runs on your own computer and keeps everything it stores there. It works wherever you do: in group chats and private chats on QQ, WeChat, Telegram, Discord and eighteen more platforms, in a window on your computer, and inside coding assistants such as Claude Code and Codex. You pick or write its character, and it runs on any OpenAI-compatible model.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.jpg" alt="The chat in the local page, with an example conversation: the character answers in short separate messages and remembers what the person does not eat. The sidebar has the character at the top, then Activity, Connect apps and Practice, with App, Character &amp; settings and Quit at the bottom" width="960">
</p>

<p align="center"><em>The chat in the local page, with an example conversation.</em></p>

## Why personagent

<table>
<tr>
<td width="220" valign="top"><strong>It has a character of its own.</strong></td>
<td valign="top">
Seven ready personalities. Three are characters the community already draws: the DeepSeek whale girl, the GPT dragon girl and the Claude lady, with portraits that blink, think and talk.<br>
Rewrite the persona whenever you like. What the character learned is kept.<br>
Bring in a Tavern character card as one file, or describe a character in a sentence and have the persona drafted for you. Your own character saves as a card to share.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It talks like a person.</strong></td>
<td valign="top">
It writes the way people write in a chat: short, plain sentences in the language of the conversation, with no lists, headings or assistant phrases, and it says so when it does not know something.<br>
On most platforms a reply comes as a few short messages with a pause for typing between them, and Telegram, Discord and Matrix show the typing sign meanwhile.<br>
It picks up the stickers people send and uses them where they fit, and at night it mostly stays out of the talk unless called.<br>
If you turn it on, it starts a conversation after a long silence and comes back to plans people mentioned.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It remembers.</strong></td>
<td valign="top">
Each chat has its own memory: recent messages that survive a restart, a summary of earlier conversation, dated events and facts about people, which it keeps current by itself.<br>
The summary, the events and the facts are listed in the Activity view, where any item can be forgotten or brought back.<br>
Passwords, one-time codes, bank card numbers and Chinese ID numbers that it recognises are never saved as notes; the chat's own record still holds the message, for 30 days unless you change that.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It learns from corrections that hold up.</strong></td>
<td valign="top">
What a correction teaches, like what the group calls the gym, carries into every later reply in that chat.<br>
A troll or a bystander cannot retrain it.<br>
Where reactions cannot settle a change, it decides itself and records why; nobody has to approve anything.<br>
Every change is on record, and any of them can be rolled back.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It knows when to stay quiet.</strong></td>
<td valign="top">
In a group it answers when called. Otherwise a model judges whether a person would chime in.<br>
A burst of messages gets one reply.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It connects to all your platforms.</strong></td>
<td valign="top">
Twenty-two chat platforms connect from one page, by a phone scan or a few pasted values. Most take both group chats and private chats.<br>
A platform you connect answers only the chats you approve: a stranger gets a short code, and you approve it on the page, where <strong>This is me</strong> also makes you the admin.<br>
The same agent answers in a window on your computer and inside Claude Code, Codex and DeepSeek Harness.<br>
Any software that takes an OpenAI-compatible address, such as Open WebUI or SillyTavern, can talk to the same character.<br>
Any other platform can be added through an AstrBot, Koishi or Matrix bridge, or a connector you write.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It works with what you have.</strong></td>
<td valign="top">
Any OpenAI-compatible model: OpenRouter's free models, a paid service, or one running on your own computer with Ollama.<br>
One line installs it, with a Python of its own, on a computer that has nothing installed. The page is in English, Chinese or eight more languages, and signing in with OpenRouter in the browser, or one pasted model key, starts the chat; with Ollama or LM Studio already running, one click does.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It looks things up.</strong></td>
<td valign="top">
When a message asks for something it should check, it searches the web before it answers. No key is needed; a Tavily key makes the search more reliable.<br>
When a search or a tool brings nothing back, it is told so and can say that it could not check, instead of answering as if it knew.<br>
Paste the block from an MCP server's README, and the character can look things up or act through that server's tools, one for a reply, answering in its own voice.<br>
Each tool has a switch and a choice of who may cause its use: you alone, or anyone the character answers. A tool its server marks as destructive stays with you alone.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>It runs where you need it.</strong></td>
<td valign="top">
On your own computer in a window, or on a server, a NAS or in Docker, kept running by <code>personagent service install</code>.<br>
With a page password set, the same page opens from a phone or another computer, behind a sign-in.
</td>
</tr>
</table>

It also remembers and forgets when asked in chat (Nova is the default character's name): `Nova, remember Sam is vegetarian`, `Nova, forget vegetarian` ([memory commands](https://github.com/wangkant/personagent/blob/main/docs/guide.md#memory-commands)). What it keeps, and for how long, is in the [memory](https://github.com/wangkant/personagent/blob/main/docs/guide.md#memory) section of the guide.

## Start here

Nothing needs to be installed first. Paste one line into a terminal.

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS and Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

The installer brings its own Python, installs personagent and opens it; on Windows it also puts an icon on the desktop. Where PyPI or GitHub is slow to reach, it switches to mirrors in mainland China by itself. Running it again updates personagent.

With Python 3.10 or later already installed, `python -m pip install personagent` and then `personagent` do the same, and with [uv](https://docs.astral.sh/uv/), `uvx personagent` runs it without a separate install step. On macOS and Linux the command is usually `python3`; if pip refuses with `externally-managed-environment`, use `uvx personagent`, `uv tool install personagent` or `pipx install personagent` instead. On Windows you can also download the source ZIP and double-click `start.bat`, which fetches Python as well when the computer has none.

It opens in a window of its own on Windows, and in your browser on macOS and Linux. The first time, the page asks for its language, the character and the model in three steps. In the last one, press **Sign in with OpenRouter** and approve in the browser, or paste a model API key and click **Verify & start chatting**. OpenRouter's free models are preselected; they still need an account or a key, which costs nothing. `personagent demo` plays three scripted scenes with no key at all. The [getting-started guide](https://github.com/wangkant/personagent/blob/main/docs/start.md) walks through the page screen by screen.

You can also set it up and try it in a terminal, without the page. `personagent init --terminal` asks the setup questions there. `personagent chat` is a practice chat with the character, a simulated group by default and one-to-one with `--dm`; what it learns there stays apart from your real chats. `personagent doctor` checks the setup when something is wrong. If you did not install it, put `uvx` in front of each command. The guide lists [every command](https://github.com/wangkant/personagent/blob/main/docs/guide.md#terminal-commands).

personagent is free. You pay the model service you choose, at its own rates. One message can lead to more than one model request: besides the reply, the character at times decides whether to speak in a group, judges how a reply was received, or tidies its memory. OpenRouter's free models allow 50 requests a day, and some free providers keep what they receive; Ollama runs a model on your own computer with no key.

## Connect your platforms

Open **Connect apps** in the local page:

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.jpg" alt="The Connect apps view of the local page: the platforms that connect by scanning a code or by pasting a few values, the advanced platforms collapsed, and the coding assistants it can join" width="960">
</p>

| On the page | Apps | What you need |
|---|---|---|
| Scan to connect | QQ, personal WeChat | Your phone. WeChat bots get one-to-one chats only |
| Paste a few values | Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat, KOOK, Feishu/Lark, DingTalk, Slack, WeCom AI bot, Mattermost, Misskey | Values from the app's console; the page says which |
| Advanced | WeCom app, WeChat Official Account, QQ webhook, OneBot v11 (NapCat), Satori | A public address, or other software on this computer |

Connected apps start again each time personagent starts. The scan-to-connect apps, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat are connected by personagent itself; the rest go through an [AstrBot](https://github.com/AstrBotDevs/AstrBot) it downloads and runs in the background. On a server without a display, `personagent connect <platform>` connects any of those ten from the terminal, with the same steps and checks as the page, and `personagent up` starts everything without a browser. Setup for each app is in the [user guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md#put-it-in-a-chat), and QQ from zero in the [Chinese deployment guide](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md).

For everything else there is **Other software** on the same page: switch it on, copy the address, the key and the model name into any app that takes an OpenAI-compatible address, and that app talks to your character, with the same memory as everywhere else. The [guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md#other-software) has the details, and `personagent connect api` does the same from a terminal.

Already running AstrBot, Koishi or Matrix? personagent can sit behind it as the agent: see [bridges you run yourself](https://github.com/wangkant/personagent/blob/main/docs/guide.md#bridges-you-run-yourself), the [Satori connector](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.md) and the [Matrix connector](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.md).

## On a server

```sh
personagent page password --random   # prints a password for the page
# then set PAGE_HOST=0.0.0.0 in ~/personagent/.env
personagent up                        # the service, the platforms and the page on port 8090
personagent service install           # keep it running after a reboot (Linux, macOS)
```

Open `http://<the server's address>:8090/` from any device and sign in with the page password. Without a password the page refuses to listen beyond the computer itself. Plain HTTP shows the password to the network it crosses, so beyond a home network use an SSH tunnel, Tailscale or a reverse proxy with HTTPS. In Docker, `docker compose up -d` in a clone of the repository pulls the published image and starts it (`docker compose up -d --build` builds from the clone instead), and `docker compose logs` shows the password made on the first start; images are published at `ghcr.io/wangkant/personagent` with each release. The [deployment guide](https://github.com/wangkant/personagent/blob/main/docs/deploy.md#on-a-server-a-nas-or-in-docker) has each step.

## Coding agents

**Let one set it up.** Give the line below to a coding agent that can run commands on your computer. You paste your model key into the local page yourself, so the key never passes through the agent.

```text
Read https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md and set up personagent for me.
```

**Talk to your character while you work.** Claude Code, Codex and DeepSeek Harness (`dsh`) can reach the character, with the same chat and memory as the local page:

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` takes it out again, and **Coding assistants** under **Connect apps** does both from the page. The [guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md#coding-agents) covers permissions and `--react`, which lets the character say a line when a turn ends.

## Update and uninstall

When a newer version is on PyPI, the page shows a notice with the update command for the way your copy was installed, and `personagent up`, `personagent chat` and `personagent doctor` print it in a terminal (for the source ZIP, a link to the release page instead). With pip that is `python -m pip install -U personagent`; with uvx nothing is installed, and `uvx personagent@latest` starts the new version. The guide says how to update every other way of installing, under [Update and remove, by route](https://github.com/wangkant/personagent/blob/main/docs/guide.md#update-and-remove-by-route). On most installations, **Update and reopen** in the page's App view runs the command for you. Settings, character, what it learned and connected apps carry over.

All of that is kept in the home folder, apart from the program. The home folder is `~/personagent` (`C:\Users\<name>\personagent` on Windows) unless you run from a source ZIP or a clone (then it is that folder), start personagent in a folder that already holds `.env` and `persona.txt`, or name another with `--home` or `AGENT_HOME`. In Docker it is the `personagent-data` volume. **Your data** in the page's App view shows its path and opens it. To remove personagent, follow [Removing personagent](https://github.com/wangkant/personagent/blob/main/docs/guide.md#removing-personagent) in the guide.

## Privacy

Everything personagent stores stays on your machine, in one home folder. The model provider you choose sees the conversations it answers, and once a day personagent asks pypi.org whether a newer version is out (`UPDATE_CHECK_ENABLED=false` stops that). Before you connect it to real people, tell them it is a bot and get their consent; the [guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md#privacy-and-consent) lists what goes where.

## Documentation

- [User guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md): setup, connectors, teaching it, the Activity view, troubleshooting.
- [Deployment guide](https://github.com/wangkant/personagent/blob/main/docs/deploy.md): running it for real, costs, and what to check when the bot goes quiet.
- [Connector protocol](https://github.com/wangkant/personagent/blob/main/docs/connectors.md): for writing your own connector.
- [Tools](https://github.com/wangkant/personagent/blob/main/docs/tools.md): the scripts in `tools/`, for running from a clone.
- [Changelog](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) · [Contributing](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) · [Security policy](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md) · [Disclaimer](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.md)

## Help and feedback

Reports, questions and ideas are welcome, small ones included. Each has its own form: [open a new issue](https://github.com/wangkant/personagent/issues/new/choose) and pick the one that fits.

- Something does not work: **Bug report**. Give the version (`personagent --version`), how you installed it, and the output of `personagent doctor`. If you did not install it, put `uvx` in front of both commands.
- It said the wrong thing: **Persona report**. Give the few messages before the reply, the reply itself, and what it should have said.
- An idea, or something it does not do yet: **Feature request**, one per issue.
- A question: **Question**, or ask in [Discussions](https://github.com/wangkant/personagent/discussions).
- A security problem: report it privately through [the advisory form](https://github.com/wangkant/personagent/security/advisories/new), not in a public issue.

Leave API keys and tokens out of an issue, and change the names and IDs in anything you paste. When a reply fails, the chat in the local page and `personagent chat` name the cause where they can. Before a bug report, **Run check** in the page's App view (`personagent doctor` in a terminal) and the guide's [Troubleshooting](https://github.com/wangkant/personagent/blob/main/docs/guide.md#troubleshooting) often name the cause, and **Copy result** then copies what the check found, ready to paste into the report. [When the bot goes quiet](https://github.com/wangkant/personagent/blob/main/docs/deploy.md#when-the-bot-goes-quiet) is the checklist for a bot that does not answer. The App view also links the guide, the forms and Discussions. [SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md) lists the same routes.

## License

personagent is licensed under the [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang: free to use, change and share, for commercial purposes too. The connectors under `integrations/` are under the MIT License. Versions up to 1.4.0 were released under the MIT License, and versions 1.4.1 to 1.5.0 under the PolyForm Noncommercial License 1.0.0. The three character portraits are licensed under CC BY-NC-SA 4.0, which does not allow commercial use, with credits in [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md).

## Acknowledgements

- Other chat platforms are reached through [AstrBot](https://github.com/AstrBotDevs/AstrBot), [NapCat](https://github.com/NapNeko/NapCatQQ), [Koishi](https://koishi.chat) with [satori-python](https://github.com/RF-Tar-Railt/satori-python), and [matrix-nio](https://github.com/matrix-nio/matrix-nio) with the [mautrix bridges](https://docs.mau.fi/bridges/); the WeChat connection follows Tencent's [openclaw-weixin protocol notes](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md).
- Learning from reactions draws on [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415), [Alexa self-learning](https://arxiv.org/abs/1911.02557) and [BlenderBot 3x](https://arxiv.org/abs/2306.04707); the lorebook follows [SillyTavern](https://github.com/SillyTavern/SillyTavern)'s World Info.
