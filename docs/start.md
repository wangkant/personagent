# Start using personagent

English · [简体中文](start.zh-CN.md) · [繁體中文](start.zh-TW.md) · [日本語](start.ja.md) · [한국어](start.ko.md) · [Español](start.es.md) · [Français](start.fr.md) · [Deutsch](start.de.md) · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [Full guide](guide.md)

## Open it

Nothing needs to be installed first: the installer brings its own Python. Paste one line into a terminal.

On Windows, press the Windows key, type `PowerShell`, press Enter, and paste:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

On macOS, open Terminal (in Applications > Utilities); on Linux, any terminal. Paste:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

The first run takes a few minutes. It installs personagent, opens it, and on Windows puts a personagent icon on the desktop and in the Start menu; on macOS it leaves `personagent.command` on the desktop, and on Linux an entry in the application menu. It installs with [uv](https://docs.astral.sh/uv/); when the computer has no uv 0.8 or later, it puts `uv` in `.local/bin` in your user folder. It also adds the folder that holds the `personagent` command to `PATH`. Where PyPI or GitHub is slow to reach, the installer uses mirrors in mainland China by itself. If `raw.githubusercontent.com` itself cannot be reached, the same two files are served at `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1` and `.../install.sh`. Run the same line again to update, and `uv tool uninstall personagent` to remove the program; your home folder stays.

The installer takes its settings from environment variables: `PERSONAGENT_MIRROR` (`cn` uses the mirrors from the start, `off` never), `PERSONAGENT_VERSION=1.5.0` (installs that version instead of the newest, which is also how to go back to an earlier one; personagent then stays on that version until you run the line again without the variable), `PERSONAGENT_NO_START=1` (does not open personagent at the end) and `PERSONAGENT_NO_MODIFY_PATH=1` (leaves `PATH` as it is). The shell that runs the script has to see them: on Windows set the variable first, and on macOS and Linux put it before `sh`, not before `curl`.

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

With Python 3.10 or later already installed, you can install from PyPI instead:

```sh
python -m pip install personagent
personagent
```

On macOS and Linux the command is `python3`. If pip answers `externally-managed-environment`, use the installer line above, `uv tool install personagent` or `pipx install personagent` instead.

With [uv](https://docs.astral.sh/uv/), `uvx personagent` runs it without a separate install step. This page writes commands as `personagent ...`. If you did not install it, put `uvx` in front.

On Windows the page opens in a window of its own. On macOS and Linux it opens in your browser, and in a window too once the `app` extra is installed. The command for that depends on how you installed personagent:

- with the installer line or `uv tool install`: `uv tool install --python 3.12 "personagent[app]"`. The installer line installs personagent without the extra, so run this again after you update with it.
- with pipx: `pipx inject personagent pywebview`, and on Linux `pipx inject personagent "pywebview[qt]"`.
- with uvx: start it as `uvx --from "personagent[app]" personagent` each time.
- with pip: `python3 -m pip install "personagent[app]"`.

A coding agent can do the setup for you: ask it to read [setup-for-agents.md](setup-for-agents.md) and set up personagent.

On Windows you can also download the source ZIP (**Source code (zip)** on the [latest release](https://github.com/wangkant/personagent/releases/latest) page), unpack it and double-click `start.bat`. It creates its own Python environment in the folder, fetching Python first when the computer has none, and opens the same page. The first time, it also puts a personagent icon on your desktop and in the Start menu. The unpacked folder is also the home folder, where your settings, character and memory are kept, so unpack it somewhere it can stay.

To run it from a clone, give it a venv of its own: `python -m venv .venv`, then `.venv/bin/python -m pip install -e .` and `.venv/bin/python -m persona_agent`. On Windows the interpreter is `.venv\Scripts\python.exe`, or you can double-click `start.bat`.

## Sign in and chat

The first time, the page asks three things in turn: the language it is shown in, the character, and the model. **All settings** opens the full settings instead. The warm listener is selected as the character to begin with, and OpenRouter's free models in the last step. There, click **Sign in with OpenRouter**: your browser opens OpenRouter's page, where you sign in or create an account and approve access. personagent receives a key from OpenRouter, verifies it with one small request, saves it and opens the chat. The key is kept on this computer. Until you remove it at [openrouter.ai/keys](https://openrouter.ai/keys), it can spend the credit of your OpenRouter account; the free models need no credit, and their limit is 50 requests a day. If no browser window appears, the page offers a link to OpenRouter's page; **Cancel** stops waiting, and an attempt not approved within ten minutes expires. In a terminal, `personagent init --terminal` offers the same sign-in: it prints an address to open on any device and asks for the code OpenRouter's page shows.

You can also paste a key instead: choose a model service, paste its API key and click **Verify & start chatting**. **Get an API key** opens the selected service's key page. The one small request sent to verify a key costs something only on a paid service. Once a key works, the model name under **Model name and address** offers the models the service lists, with OpenRouter's free models marked; any other name can still be typed. **Model name and address** holds the model name and API address. The character's name, personality and the language it talks in are in the **Character** step, and later in the **Character** section of **Character & settings**. The menu at the top right of the page changes only the language the page itself is shown in.

If Ollama or LM Studio is already running on the computer with a model loaded, or a model service's key is already set in an environment variable (such as `DEEPSEEK_API_KEY` or `OPENAI_API_KEY`), the page says so above the model service, and one click on **Use Ollama** or **Use this key** verifies it and starts the chat. A local model needs no key, and nothing leaves the computer.

The key stays on your computer; click **Show** to check it. Chat messages go to the model service you choose, at that service's usual rates.

Your character replies in the page, with stickers and pictures where it sends them. Messages it sends later, such as one it starts itself, appear in the chat within a few seconds. Your settings are saved, so the next launch goes straight to chat.

Once it is set up, the **Character** section of **Character & settings** has a **Persona** box with the text the character runs on. Rewrite who it is and how it talks, then click **Save persona**. The change applies at once, and what the character has learned is kept. To start from an idea, describe the character in a sentence above the box and click **Write a draft**. To bring in a character someone shared as a Tavern character card (PNG, JSON or CHARX), use **Import a character card** below the box; [the guide](guide.md#character-cards-and-drafts) says what each part becomes.

The **More features** section turns on web search, image understanding and speaking first. Search uses DuckDuckGo by default; a Tavily key makes it more reliable. The **Advanced settings** section holds the settings that were previously available only in `.env`. Until you connect an app, the Chat view shows a short getting-started bar.

Two more views need no app. **Practice** plays a scripted demo and runs a practice group chat, where you can see why the character replies or stays silent. **App** checks every service the character relies on, shows the logs, and holds updates, backups and the desktop icon.

**Activity** shows the chats the character is in, what it said lately, what it remembers and what it has learned. The character decides by itself what it learns and keeps its memory current; nothing there waits for you. You can still undo anything it learned, and forget or restore anything it remembers.

## Bring it to other apps

1. Click **Connect apps** and pick an app. Once connected, your character replies to that app's group chats and DMs.
   - **Scan to connect**: QQ and personal WeChat. Click **Get a QR code** and confirm on your phone.
     - QQ: scan with mobile QQ. QQ creates a bot or lets you pick one you already have, and personagent fetches its keys. If you made the bot yourself on [QQ's bot page](https://q.qq.com/qqbot/openclaw/login.html), click **Paste values instead** and enter its AppID and AppSecret.
     - WeChat: scan with WeChat. The bot chats one to one only, because WeChat does not pass group messages to these bots.
   - **Paste a few values**: Telegram (a token from @BotFather), Discord (a bot token, with Message Content Intent turned on), KOOK, Feishu, DingTalk, Slack, WeCom AI bot, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK and Stoat. The page tells you which values to copy from the app's console. Everything else uses defaults. Twitch also asks you to approve a sign-in through a link.
   - **Advanced**: WeCom apps, WeChat Official Accounts and QQ webhooks need a public address that forwards to their callback port. OneBot v11 (NapCat) and Satori need other software running on this computer.
2. personagent connects QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat itself. The other apps go through AstrBot, a third-party bridge. The first time you connect one of them, personagent downloads AstrBot with a separate Python 3.12 runtime, so keep the page open until it finishes. AstrBot then runs in the background, with no dashboard to sign in to.
3. personagent checks the credentials with the app before saving them. If the app refuses them, the page tells you and nothing is saved.
4. Connected apps are listed at the top of **Connect apps**, where you can set one up again or disconnect it.
5. For any other software that accepts an OpenAI-compatible address, such as Open WebUI, SillyTavern or a script, turn on **Other software** at the bottom of **Connect apps** and copy its address, key and model into that app. The [full guide](guide.md#other-software) describes it.
6. Without the page, for example on a server without a display, `personagent connect <platform>` connects QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK or Stoat from the terminal, with the same steps and checks. `personagent connect` alone lists them. The [full guide](guide.md#connect-a-platform-in-the-terminal) describes the command.

To find a QQ bot, open mobile QQ and go to Contacts → Bots. Chat with it privately, or add it to a group you own. This route uses QQ's official bot platform, so you need no personal QQ account and no extra software. QQ decides where the bot may go. Until the bot is certified, it can join only groups its admin owns, and there is no sandbox to set up. In a group it sees only messages that @ it, unless the group owner turns on receiving all messages on the bot's profile in that group. [QQ's bot guide](https://bot.q.qq.com/wiki/bot_new_product-intro/) covers certification and the rest of the account side.

If a QR code expires, request a new one. If a download fails, retry it without repeating the model setup. Connecting an app opens only that app's groups and DMs to the character; other adapters keep their existing allowlists. LINE is not offered, because AstrBot receives LINE callbacks only through its dashboard, which personagent does not run.

## Next time

Open personagent again. Your settings are kept, and connected apps resume on their own. If it is already running, opening it again brings its window back. Keep it open while you use it: the processes it started stop with it, whether you click **Quit** or close the window, and anything a crash left behind is stopped at the next start. On Windows, `personagent shortcut` puts an icon on your desktop and in the Start menu that opens it without a terminal. Also on Windows, **Run in the background** in the App view lets closing the window leave personagent running behind an icon in the notification area, and the character keeps answering.

Your settings (`.env`), the character (`persona.txt`), its memory and the app logins are kept in one home folder. However you installed it (installer, pip, pipx, uv or uvx), that is the `personagent` folder in your user folder: `~/personagent`, on Windows `C:\Users\<name>\personagent`. A copy run from the source ZIP or a clone keeps them in its own folder instead, and the Docker image in the volume `personagent-data`. `--home DIR` or `AGENT_HOME` names another folder, and when personagent is started in a folder that already holds both `.env` and `persona.txt`, it uses that folder rather than `~/personagent`. **Your data** in the App view opens the home folder. The [full guide](guide.md#install-and-the-home-folder) gives the exact order.

When a newer version is on PyPI, the Chat view shows a notice with a link to the release notes and the update command for the way this copy was installed. A copy unpacked from the source ZIP gets a link to download the new source from the release page instead. **Update and reopen** in the App view installs the update for most installations. personagent asks pypi.org at most once a day, and the request carries only its version number. Set `UPDATE_CHECK_ENABLED=false` in `.env` to turn the check off.

To update a copy unpacked from the source ZIP, quit personagent, copy the contents of the folder inside the new ZIP over the old folder, and start it again with `start.bat`. `.env`, `persona.txt`, `runtime/`, `platforms/` and `backups/` are not in the ZIP, so your settings, character, memory and app logins stay. Files you changed in `data/` are replaced by the shipped ones, so copy them elsewhere first.

## In a terminal

Everything the page does is also available from a terminal:

- `personagent init --terminal` asks the page's setup questions in the terminal.
- `personagent chat` is a practice group chat with the character, and `personagent chat --dm` a one-to-one chat. What it learns there is kept apart from the live character.
- `personagent demo` plays a scripted demo and needs no key.
- `personagent doctor` checks the setup and every service it depends on. Run it first when something does not work.

`personagent start --terminal` shows a menu in the terminal instead of the page, and `personagent up`, `run` and `connect` are for running it without the page, for example on a server. All of them keep your existing `.env`, edited persona and learned memories. The [full guide](guide.md#terminal-commands) lists every command and covers the other platforms.

## Questions and problems

When something does not work, open **App** on the page and click **Run check**, or run `personagent doctor` in a terminal. The guide's [Troubleshooting](guide.md#troubleshooting) covers the usual causes. To ask or report, open [a new issue](https://github.com/wangkant/personagent/issues/new/choose) and pick one of the four forms: **Question**, **Bug report**, **Persona report** (the character said something it should not have) or **Feature request**.
