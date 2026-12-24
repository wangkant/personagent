# Guide

English | [简体中文](guide.zh-CN.md) | [繁體中文](guide.zh-TW.md) | [日本語](guide.ja.md) | [한국어](guide.ko.md) | [Español](guide.es.md) | [Français](guide.fr.md) | [Deutsch](guide.de.md) | [Português (Brasil)](guide.pt-BR.md) | [Русский](guide.ru.md)

- [Install and first run](#install-and-first-run)
- [The character](#the-character)
- [Talking with it](#talking-with-it)
- [Memory](#memory)
- [Chat apps](#chat-apps)
- [When it speaks](#when-it-speaks)
- [Pictures, search and stickers](#pictures-search-and-stickers)
- [Costs and models](#costs-and-models)
- [Privacy and consent](#privacy-and-consent)
- [Backup and moving](#backup-and-moving)
- [Update and remove](#update-and-remove)
- [Troubleshooting](#troubleshooting)
- [Terminal commands](#terminal-commands)

To run personagent on a server, a NAS or in Docker, read the [deployment guide](deploy.md) as well.

<a id="install-and-the-home-folder"></a>

## Install and first run

Nothing needs to be installed first. Open a terminal, paste one line and press Enter. On Windows, press the Windows key, type `PowerShell` and press Enter to open it; on macOS, open Terminal in Applications > Utilities.

Windows:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS and Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

This takes a few minutes. Afterwards personagent opens, and it can be opened again as follows:

| System | Opens in | Open it again with |
|---|---|---|
| Windows | a window of its own | the icon on the desktop or in the Start menu |
| macOS | the browser | `personagent.command` on the desktop |
| Linux | the browser | personagent in the application menu |

If `raw.githubusercontent.com` cannot be reached, replace `https://raw.githubusercontent.com/wangkant/personagent/main/` with `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/`. In mainland China the installer uses mirrors by itself.

Other ways to install:

| You have | Command |
|---|---|
| Python 3.10 or later | `python -m pip install personagent`, then `personagent`. On macOS and Linux the command is `python3`. |
| pipx | `pipx install personagent`, then `personagent` |
| [uv](https://docs.astral.sh/uv/) | `uvx personagent` runs it without installing it |
| Windows, no terminal | Download **Source code (zip)** from the [latest release](https://github.com/wangkant/personagent/releases/latest), unpack it to a folder that can stay, and double-click `start.bat` |

For a window of its own on macOS and Linux, install the `app` extra, for example `uv tool install --python 3.12 "personagent[app]"`.

The first time, the page asks three things:

1. **Language.** The language of the page, and at first also the character's.
2. **Character.** Choose a ready one, describe your own in a sentence or two, or import a character card. Everything about it can be changed later.
3. **Model.** The language model that writes the replies. For OpenRouter's free models, sign in with OpenRouter in the browser. For another service, create an account there, make an API key (a kind of password for programs) and paste it; **Get a key** opens the right page. Many services want a small payment in advance. Ollama or LM Studio is offered when it is running on the computer.

The character starts together with personagent and answers in all connected chat apps for as long as personagent is open.

- On Windows it can stay on after the window is closed and start with Windows: **Run in the background** and **Start with the computer** in **Settings > General**.
- On macOS and Linux it runs in the terminal window; keep that open. The browser tab may be closed. To do without the terminal, see [Keep it running](deploy.md#keep-it-running).

To quit, select **Quit** in the **More** menu at the top right.

personagent is one page, in its own window or in your browser. It has five views:

| View | What it is for |
|---|---|
| **Chats** | Your chat with the character, and every group and private chat of the connected apps |
| **People** | What the character remembers of each person |
| **Character** | Profile, speaking, memory, background notes and character cards |
| **Chat apps** | Connecting the character to chat apps |
| **Settings** | Model, replies, access, general, data |

![The Chats view: the list of chats with a request on top, an open group with a line that says why the character did not reply, and at the right a summary of the chat and what the character remembers from it](welcome.jpg)

## The character

**Character > Profile** holds what makes up the character:

- **Name.** It is also the name that calls the character in a group. A new name keeps everything the character has learned.
- **Picture.** It shows on the page and in character cards, not in the chat apps. Your own can be a PNG, JPEG or WebP file of up to 2 MB.
- **Language.** It is separate from the language of the page. In a chat, the character writes in the language of that chat.
- **Persona.** The text that describes the character: who it is, what it likes, how it writes. Up to 16,000 characters. Every reply sends all of it to the model, so a short persona costs less. Concrete habits and a few lines written as the character would write them have more effect than a list of qualities.

A sentence or two can also be turned into a draft of a persona, with one request to the model. Nothing changes until you save it. Changes apply from the next message.

![The profile of a character: name, picture, language and persona](character.png)

Another character replaces the persona. What the character remembers of people and chats is kept; what it has said about itself and what it learned from corrections is set aside, and returns when you change back. When a ready character has been improved in an update, the new version is offered; a persona you have edited is not touched.

### Background notes

Background notes, under **Character > More**, are knowledge the character uses only when a subject comes up, such as places, people or the history of its world. Each entry has keywords and a text. When a keyword appears in the recent messages, the character is given the text, for at most five entries at a time. An entry set to **Always on** is given with every reply and needs no keyword. World Info files of SillyTavern can be imported.

### Character cards

**Character > More** also reads the character cards of SillyTavern and similar programs, as PNG, JSON or CHARX. A preview shows the name, the persona, the background notes, the example dialogues and the picture; you choose which to use. Many cards ask for narration or actions between asterisks. Remove such instructions in the preview if the character is to write like a person in a chat.

Your own character can be saved as a PNG or JSON card to share. The card contains no keys, no memory and no names of people it talks to.

## Talking with it

Write in **Chats**, in the chat that bears the character's name, or in any connected app. Its replies come as one or several short messages. Several messages in a row receive one reply. With [**Read pictures**](#pictures-search-and-stickers) on, you can also send pictures on the page.

The chats of the connected apps can be read on the page as far back as the [chat record](#what-stays-where) is kept. To take part in one, write in the app itself. Where the character stayed quiet, a line names the reason, for example "No reply: not addressed to the character"; select the line for the full explanation.

The **More** menu of an open chat has:

| Action | Result |
|---|---|
| **New chat** | Starts your own chat afresh. The memory is kept, and the earlier chat stays above for as long as the chat record is kept. |
| **Mute this group** | The character neither answers nor remembers anything there |
| **Forget this chat** | Removes its record and what was remembered from it; see [Make it forget](#make-it-forget) |

You can tell the character things in ordinary words. To make certain that it keeps or forgets something, use the [memory commands](#memory-commands).

If someone sincerely asks whether it is an AI, it says yes. When someone speaks of suicide or self-harm, it takes this seriously and names help.

### Corrections

Correct it as you would correct a person, by quoting its message or using its name:

```text
Alex:  Nova, the deploy failed again
Nova:  check the logs first, then roll back
Alex:  Nova, I was only venting
Nova:  fair. that's a rough end to the day
Alex:  haha yes it is
```

Alex said what was wrong and accepted the second reply; these are the two reactions needed. From then on the character knows, in this chat, how to answer Alex. A correction takes effect as follows:

| What happened | Result |
|---|---|
| The person it answered said what was wrong, or accepted the second try, and another reaction in the same chat agrees | It is used from then on, in that chat |
| The reactions disagree or are not clear | The character decides, and records its reason |
| Only laughter, or remarks of bystanders | Nothing new is learned |
| No new reaction within 30 days | It is set aside |

**Character > Memory** lists what it learned. **Stop using** takes an item out of use for good. **Learn from corrections**, under **Settings > Data > Memory options**, can be limited to you or turned off.

## Memory

The character remembers more than the last messages: what people told it and what matters to them, how long it has known them and how they get on, what happened in each chat, and what it has said about its own life. It tidies its notes from time to time, which takes a few model requests a day.

| Where | What it shows |
|---|---|
| **People** | For you and everyone else, what the character remembers and how the two get on |
| **Chats**, beside an open chat | A summary, and what is remembered from this chat |
| **Character > Memory** | What it has said about itself, and what it learned from [corrections](#corrections) |

![The People view: one person, with what the character remembers of them](memory.png)

Point at an entry to correct or remove it; on a touch screen, open its menu. A removed entry stands in the same place under **Recently removed**, where it can be restored.

### Memory commands

These work in every chat, start with the character's name or a mention of it, and use no model request:

| Say | Result |
|---|---|
| `Nova, remember Sam is vegetarian` | Makes a note |
| `Nova, forget vegetarian` | Deletes every note that these words fit, and the lines it rests on in the chat record. A note that says the opposite stays. If no note clearly fits, the character asks which one is meant. |
| `Nova, what do you remember` | Lists the notes you may see |
| `Nova, what have you learned` | Says what people corrected or liked in this chat |

A note can be read and forgotten by the person it is about, the person who made it and you as the [admin](#who-may-talk-to-it). A note about nobody in particular can be read by the whole group.

The commands work in all ten languages; the guide in each language lists them.

### What stays where

| Told | Known in |
|---|---|
| In private | that private chat. What you say as the admin is also known in your private chats in other apps. |
| In a group, about a person | that group, and private chats with that person |
| In a group, about the group | that group |

With **Share between groups**, under **Settings > Data > Memory options**, what one group told about a person is used in others too.

Passwords, one-time codes, bank card numbers and recognisable ID and account numbers are not saved as notes. The messages themselves, the chat record, are kept for 30 days at first. **Keep chats** in **Settings > Data** changes this, also to **Do not keep**.

### Make it forget

| Do this | What goes | Can it be restored |
|---|---|---|
| Remove an entry in **People**, beside an open chat or in **Character > Memory** | The entry | For 24 hours, in the same place under **Recently removed** |
| Say `Nova, forget …`, see [Memory commands](#memory-commands) | The matching notes and the lines they rest on | No |
| **Forget this chat** in the chat's **More** menu | The chat's record and everything remembered from it. The approval and what was learned from corrections stay. | No |
| **Forget this person** in **People**; not offered for yourself | Everything remembered about them, their private chat and their lines in groups. What others wrote about them, the approval and what was learned from corrections stay. | No |
| **Clear memory** in **Settings > Data** | All memory and all chat records; see [Backup and moving](#backup-and-moving) | The memory, from the backup saved beforehand |

The messages in the chat apps are not touched. What the character removed by itself can be restored for 30 days.

<a id="put-it-in-a-chat"></a><a id="bridges-you-run-yourself"></a>

## Chat apps

Open **Chat apps**, choose an app and follow the steps on the page; **All apps** shows the whole list. personagent checks what you enter and says at once whether the connection works. Except for the scan with QQ and WeChat, use an account made for the bot, not your own.

| App | What you need | Remarks |
|---|---|---|
| QQ | Mobile QQ, to scan the code | Creates an official bot, found in mobile QQ under Contacts > Bots. Until QQ certifies it, it can only join groups you own or administer. In a group it receives only messages that mention it, until the group owner selects it in the member list and lets it receive all. |
| WeChat | WeChat, to scan the code | Connects a separate bot to your WeChat; your own chats are not touched. Private chats only. |
| Telegram | A bot token from [@BotFather](https://t.me/BotFather) | To let it read whole groups, send `/setprivacy` to BotFather, choose **Disable**, and add the bot to the group again |
| Discord | A bot token from the [Developer Portal](https://discord.com/developers/applications) | Turn on Message Content Intent there |
| Slack | Two tokens | The link on the page creates the app with the right permissions |
| KOOK, DingTalk, Feishu / Lark, WeCom AI bot, Mattermost, Misskey | One or two values from the app | For Lark, the international service, also change the server address on the page |
| Matrix | An account for the bot, and your own Matrix ID | Rooms without end-to-end encryption only. Element on a computer can create one. |
| Twitch | A Twitch account for the character and a free Twitch application | Channels only, no whispers |
| IRC, Zulip, VK, Stoat | One to four values from the app | |
| WeCom app, WeChat Official Account, QQ (webhook) | A public address | See the [deployment guide](deploy.md#platforms-that-need-a-public-address-or-other-software) |
| OneBot v11, Satori | The other program, running | Likewise |

On Twitch and IRC the character sends text only. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat are connected by personagent itself. For the others it downloads [AstrBot](https://github.com/AstrBotDevs/AstrBot) the first time and runs it in the background. One you already run can be used instead; see [Through an AstrBot you already run](deploy.md#through-an-astrbot-you-already-run).

Telegram, as an example:

1. In Telegram, open [@BotFather](https://t.me/BotFather), send `/newbot` and choose a name and a username. It sends you a token.
2. In **Chat apps > Telegram**, paste the token and select **Connect**.
3. In Telegram, open your new bot and send it a message. It replies with a code.
4. At the top of **Chats**, select **This is my account** and enter the code. The character answers from your next message on.

### Who may talk to it

At first the character answers only the chats you have approved. A person who writes to it in private receives a code, and the request appears at the top of **Chats**. In a group, the request is made when somebody addresses the character; it then says that the group is not approved yet, and there is no code. Channels you enter for Twitch and IRC count as approved. A request lapses after three days; the next message makes a new one.

| Choice | Result |
|---|---|
| **Approve** | The character answers this chat from the next message |
| **Decline** | It does not answer, and the chat cannot ask again until you undo this in **Settings > Access** |
| **This is my account** | For your own. Enter the code from that chat, and you become the admin in that app: the character knows it is you, and you can have any note forgotten. |

When you turn off **Approval for new chats** of an app in **Chat apps**, everybody who can reach the bot is answered, and each of their messages may cost a model request. The **Allow list** in **Settings > Access** then limits this to the groups and people you list. What the character calls you, what you are to each other and your own accounts stand under your name in **People**.

## When it speaks

In a private chat it answers every message. In a group it answers when it is mentioned, quoted or called by name; otherwise it reads along and considers from time to time whether to join in. **Character > Speaking** has two choices:

| Choice | Options |
|---|---|
| **In groups** | How often it considers joining in: **Often**, **Sometimes**, **Rarely**, or **Never joins in**, which means that it replies only when addressed. At first it is **Sometimes**, about every 30 messages. |
| **Writes first** | Whether it opens a conversation, to ask about something you planned or because you have not talked for a while: **Never**, **To you** or **To anyone**, which means every approved chat. At first it is **To you**. |

It joins in much less often between 02:00 and 07:00. It writes first at most once a day to each person and every three hours in a group, never between 23:00 and 08:00, and not again before somebody has answered. **To you** needs a private chat in which you are the admin; the chat on the page counts. These hours follow the character's time zone; if it lives elsewhere than your computer, set it in **Settings > Replies**.

To make it stop:

| To stop | Do this |
|---|---|
| everything | **Pause** in the **More** menu at the top right. It lasts until **Start**, also when personagent is closed in between. |
| one group | **Mute this group** in the **More** menu of the group |
| unasked replies in groups | **Never joins in** under **Character > Speaking** |

## Pictures, search and stickers

| Ability | At first | Where to change it |
|---|---|---|
| Web search | On, through DuckDuckGo and other search engines, without a key | **Settings > Model > More options**. A free [Tavily](https://tavily.com) key makes it more reliable. |
| Reading pictures | Off | **Read pictures**, in the same place. It needs a model that can see. |
| Emoji and the length of messages | No emoji; messages of ordinary chat length | **Settings > Replies** |
| Stickers | It collects stickers people send, works out what they express, and uses them where they fit | Delete unwanted ones in `stickers` in the personagent folder, which **Settings > General** opens |

While **Read pictures** is off, the character knows that a picture was sent and says that it cannot see it. Of voice messages it knows only that there was one, unless the app supplies the text.

## Costs and models

personagent is free. You pay the service for its model directly.

| Service | Cost |
|---|---|
| OpenRouter, free models | Free, with an account. 50 requests a day and 20 a minute; 1,000 a day once you have bought credits for 10 US dollars. Some of the companies behind them keep what they receive. |
| Zhipu GLM, `glm-4.7-flash` | Free, with an account |
| Ollama, LM Studio | Free. The model runs on your computer and nothing leaves it. A small model talks noticeably worse. |
| OpenRouter (paid models), DeepSeek, SiliconFlow, Alibaba Qwen, Moonshot Kimi, Volcengine Doubao, OpenAI, Google Gemini | Prices of the service |
| Any other OpenAI-compatible service | Prices of the service. Choose it in **Settings > Model** and enter its address there. |

How well the character talks depends on the model more than on anything else. If it seems wooden or forgets the persona, try a larger model first.

One message is usually one or two requests. Others are used to consider joining in, to judge a reaction to its reply, to look something up and to keep its memory in order. **Settings > Model** counts them under **Usage**.

To spend less:

- Choose a small, cheap **Quick model** in **Settings > Model > More options**. Replies still come from the main model.
- Let it join in less often in groups.
- Keep the persona short.
- Limit which groups it replies in.

A **Backup model**, set in the same place, takes over when the main one does not answer.

## Privacy and consent

personagent has no server of its own. Everything it keeps is in one folder on your computer, the personagent folder: `personagent` in your user folder, or the unpacked folder if you use the source ZIP. **Settings > General** opens it.

| In the personagent folder | Content |
|---|---|
| `.env` | Settings, with your keys |
| `persona.txt`, `data/` | The character, its background notes |
| `runtime/` | Memory, the chat record, logs |
| `platforms/` | Logins of the connected apps |
| `stickers/`, `backups/` | Collected stickers, backups |

Keep this folder to yourself: it holds keys and real conversations.

What leaves your computer:

| To | What |
|---|---|
| The chat apps | The character's messages |
| Your model service | The messages of the chat, the persona and the notes needed for the reply |
| Your backup model and picture model, if set | The same, and pictures |
| Search engines or Tavily | The words it searches for, when it looks something up |
| Websites linked in a message | The request for the page, to read its title |
| pypi.org | Once a day, the question whether there is a new version. **Daily update check** in **Settings > General** turns this off. |

Tell the people the character talks to that it is a bot whose messages go to a model service, and ask for their consent before you add it to a group. The rules of the apps and what they may do to an account are in the [deployment guide](deploy.md#which-account-the-bot-uses).

## Backup and moving

**Settings > Data** saves a backup: one file with the settings and keys, the character, its memory, the stickers, the logins of the chat apps and the latest messages of each chat, but not the full chat record or the logs. You choose the desktop, the Documents folder or `backups` in the personagent folder. Whoever has the file can use your accounts, so keep it private.

To move to another computer:

1. Save a backup and quit personagent on the old one; one bot cannot be connected in two places at once.
2. Copy the backup, with its name unchanged, to the desktop or the Documents folder of the new one.
3. Install personagent there and select **Restore from a backup** in the first step of the setup.

Where the setup is already done, restore it in **Settings > Data**; it replaces what is there.

**Settings > Data** can also delete what is there. A backup is saved before either:

| Choice | Deletes | Keeps |
|---|---|---|
| **Clear memory** | What it remembers and learned, all chat records | Settings, character, chat apps, approvals, stickers |
| **Delete everything** | All of that, and the settings, keys, character, logins of the chat apps and approvals | Stickers, background notes, backups |

<a id="removing-personagent"></a><a id="update-and-remove-by-route"></a>

## Update and remove

When a new version is out, the **More** menu at the top right shows it, and **Update** in **Settings > General** installs it: personagent closes for about a minute and opens again. The button is not there for uvx, the source ZIP, Docker or a service. By hand:

| Installed with | Update | Remove the program |
|---|---|---|
| The one-line installer | the same line again, or `uv tool upgrade personagent` | `uv tool uninstall personagent` |
| pip | `python -m pip install -U personagent` | `python -m pip uninstall personagent` |
| pipx | `pipx upgrade personagent` | `pipx uninstall personagent` |
| uvx | `uvx personagent@latest` | nothing is installed |
| The source ZIP | Unpack the new ZIP and copy its contents over the old folder; your own files stay | delete the folder; it is also the personagent folder |
| Docker | `docker compose pull && docker compose up -d` | `docker compose down` |

Quit personagent before the update. Your settings, the character and its memory stay.

To remove everything:

1. If it starts by itself, run `personagent service remove`.
2. Remove the icon: on Windows run `personagent shortcut --remove`, on macOS delete `personagent.command` from the desktop, on Linux `~/.local/share/applications/personagent.desktop`.
3. Quit personagent and remove the program with the command above.
4. Delete the personagent folder, and backups you saved elsewhere.
5. Delete the key at the model service and the bot in each app.

The installer may have added `uv` in `~/.local/bin`. If you do not use it otherwise, [remove it as uv describes](https://docs.astral.sh/uv/getting-started/installation/#uninstallation).

## Troubleshooting

Start with the check in **Settings > General**. It names what does not work and usually what to do. In a terminal, `personagent doctor` does the same.

| What you see | What to do |
|---|---|
| **Not answered** under your message | The reason follows it. Refused key: enter it again in **Settings > Model**. No balance: top up at the service. Limit reached: wait; OpenRouter's daily limit is reset at midnight UTC. |
| It is slow or its answers are odd | Try another model |
| It answers on the page but not in a chat app | Is the app connected in **Chat apps**, and is the chat waiting for approval at the top of **Chats**? |
| It does not answer in a group | Mention it by name. The line in the group under **Chats** gives the reason. On QQ, Telegram and Discord, check the setting in the table under [Chat apps](#chat-apps). |
| A chat app shows **No connection, trying again** | It cannot be reached; personagent keeps trying. In mainland China, Telegram and Discord need a proxy: set it in the system, or as `HTTPS_PROXY=http://host:port` in `.env`, and restart. |
| A QR code has expired | personagent replaces it by itself |
| It gets something wrong about you | Correct it in **People** |
| It stopped when the window was closed | On Windows, turn on **Run in the background** in **Settings > General**. On macOS and Linux, keep the terminal window open. |
| It will not start | In a terminal, `personagent` prints the reason. The logs are in `runtime/desktop` in the personagent folder. `personagent doctor --fix` renames settings of versions before 1.0. |

The logs are in **Settings > General** as well. On a server, continue with [When the bot goes quiet](deploy.md#when-the-bot-goes-quiet).

If this does not help, [open an issue](https://github.com/wangkant/personagent/issues/new/choose) with the result of the check. Keys are left out of it; look it over before you paste it, and do not post real conversations.

## Terminal commands

Daily use needs only the page. The commands are for terminals and scripts; `personagent <command> --help` lists the options. With uvx, write `uvx personagent` instead of `personagent`. `--home DIR` after a command uses another personagent folder, for example for a second character.

| Command | What it does |
|---|---|
| `personagent` | Opens the page |
| `personagent init --terminal` | Asks for the model and the character in the terminal |
| `personagent chat` | Chat in the terminal; with `--dm` in private, otherwise as a small group. It is kept apart from your real chats. |
| `personagent character import FILE`, `export FILE`, `draft "..."` | Character cards; a persona from a description |
| `personagent connect <platform>` | Connects a chat app; without a name, lists them |
| `personagent access` | Lists and decides requests of new chats, and undoes a decision |
| `personagent memory` | Shows, removes and restores what it remembers |
| `personagent learned` | Shows what it learned from corrections, and takes items out of use |
| `personagent doctor` | Checks the setup |
| `personagent shortcut` | Adds the icon again (Windows) |
| `personagent up`, `run`, `page password`, `service` | For servers; see the [deployment guide](deploy.md) |

<a id="measure-it"></a><a id="other-software"></a><a id="coding-agents"></a>

A clone of the repository also has [scripts](connectors.md#scripts-in-tools) for measuring the character and for importing stickers.

Up to version 1.6, personagent could also be connected to coding assistants and serve as an API for other software. Both are gone. An entry left in an assistant is taken out with `personagent connect claude-code --remove`, likewise `codex` and `dsh`.
