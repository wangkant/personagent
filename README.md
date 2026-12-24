<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent and its seven characters, standing side by side" width="100%">
</p>

<h3 align="center">An agent that behaves like a person, on every platform you use.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><strong>English</strong> | <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português (Brasil)</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent brings an AI character into your chats: on Telegram, Discord, Slack, WeChat, QQ and many other platforms, or alone with you on your computer. It writes in short messages as people do, remembers the people it talks to, and judges for itself when to answer.

It is free and runs on your own computer, with a language model you choose; some of these are free as well. The character answers while personagent is open.

[**Install**](#install) | [Platforms](#platforms) | [What it costs](#what-it-costs) | [Guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md) | [What is new](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.en.webp" alt="A group chat about Friday's board games. Sam cannot come and gives no reason. Nova, the character, remembers the fourth driving test on Saturday morning, says to mind the mirrors and promises to keep a chair free." width="920">
</p>

## It knows when to speak

In a group it answers when it is addressed and joins in when it has something to say. Otherwise it stays quiet, and personagent shows you the reason, which nobody else sees.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.en.webp" alt="Two moments of a group chat. Somebody asks for the spare key and gets an answer: the character says nothing, and a line reads: No reply: nothing to add. Then the group votes on pineapple on pizza, and the character votes yes." width="920">
</p>

## It remembers people

What they told it, how long it has known them and what is still to come. You can read, correct and remove what it remembers.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.en.webp" alt="What the character remembers of Lena, each note with its date, among them an allergy to peanuts. In the chat it advises Lena against the satay because of it." width="920">
</p>

## Seven characters, or your own

Choose a ready character, describe one in a sentence, or import a character card. Asked sincerely whether it is an AI, every character says yes.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.en.webp" alt="The seven ready characters, each with a short example of how it talks: DeepSeek-chan, Claude-chan, GPT-chan, the warm listener, the bookworm, the gamer and the dry-witted friend" width="920">
</p>

## One page for everything

The chats of all your apps, the people, the character and the settings are on one page on your computer. The character is the same in every app and answers only the chats you approve.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.jpg" alt="The page of personagent: the chats of all platforms at the left, an open group chat in the middle with a line that says why the character did not reply, and the character at the right" width="920">
</p>

## Install

Nothing needs to be installed first. One line installs personagent and opens it; the same line updates it later.

**Windows:** press the Windows key, type `PowerShell` and press Enter. Paste this line and press Enter:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS and Linux:** open a terminal, on macOS in Applications > Utilities. Paste this line and press Enter:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Then choose the language, the character and the model, and write to the character. The guide has [other ways to install](https://github.com/wangkant/personagent/blob/main/docs/guide.md#install-and-first-run), and the deployment guide covers [servers, NAS devices and Docker](https://github.com/wangkant/personagent/blob/main/docs/deploy.md#on-a-server-a-nas-or-in-docker).

## Platforms

| How it connects | Platforms |
|---|---|
| Scan a QR code | QQ, WeChat (private chats) |
| Create a bot on the platform and paste one to four values | Telegram, Discord, KOOK, Feishu / Lark, DingTalk, Slack, WeCom AI bot, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK, Stoat |
| Needs a public address or other software | WeCom app, WeChat Official Account, QQ through a webhook, OneBot v11, Satori |

Developers can [connect others](https://github.com/wangkant/personagent/blob/main/docs/connectors.md).

## What it costs

personagent is free. The model comes from a service you choose, at that service's prices, and how well the character talks depends mainly on it. Free choices:

- OpenRouter's free models: sign in, no payment, 50 requests a day; a message takes one or two
- `glm-4.7-flash` of Zhipu GLM, with an account
- Ollama or LM Studio on your own computer

DeepSeek, SiliconFlow, Qwen, Kimi, Doubao, OpenAI, Gemini and any other OpenAI-compatible service work too. [Costs and models](https://github.com/wangkant/personagent/blob/main/docs/guide.md#costs-and-models) says what uses requests.

## Privacy

Settings, memory and logins stay in one folder on your computer; there is no personagent server. The model service you choose receives the messages the character reads and answers. When the character looks something up, search engines receive the words it searches for, and a page linked in a message is opened to read its title. Once a day personagent asks pypi.org for a new version, which you can turn off. Tell the people it talks to that it is a bot, and ask for their consent: [Privacy and consent](https://github.com/wangkant/personagent/blob/main/docs/guide.md#privacy-and-consent).

## Documentation

| Document | Subject |
|---|---|
| [Guide](https://github.com/wangkant/personagent/blob/main/docs/guide.md) | Installation, the character, memory, chat apps, troubleshooting |
| [Deployment guide](https://github.com/wangkant/personagent/blob/main/docs/deploy.md) | Servers, Docker, access from other devices, every setting |
| [Connector protocol](https://github.com/wangkant/personagent/blob/main/docs/connectors.md) | Connecting further platforms |
| [Changelog](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) | What is new in each version |
| [Contributing](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) | Working on the code and the translations |
| [Disclaimer](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.md) | Accounts, privacy and licences |

If something does not work or the character said the wrong thing, [open an issue](https://github.com/wangkant/personagent/issues/new/choose) or ask in [Discussions](https://github.com/wangkant/personagent/discussions). Report security problems through the [private form](https://github.com/wangkant/personagent/security/advisories/new).

## Licence

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang. The connectors in `integrations/` are under the MIT License. The pictures of three characters are under [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md), which does not allow commercial use. [NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE) lists every part with a licence of its own.

Many platforms are reached through [AstrBot](https://github.com/AstrBotDevs/AstrBot); the WeChat connection follows Tencent's [openclaw-weixin](https://github.com/Tencent/openclaw-weixin) protocol notes.
