# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.7.1] — 2027-01-01

### Changed

- **The page has one plain look for every character.** It no longer takes on a colour of the character's own: surfaces are grey, and a single blue marks what can be pressed, what is selected and what is new. The large figure of the character beside the chats is gone; its portrait and name remain. Navigation labels no longer break inside a word in the longer languages.
- **The README is shorter,** in all ten languages.

### Fixed

- **`length: medium` and `length: long` in a `[style]` block now work in private chats.** The instructions to the model still asked for about ten words a line and very short replies. Without the setting, nothing changes. ([#7](https://github.com/wangkant/personagent/issues/7))
- **Two `personagent chat` sessions no longer overwrite each other's memory.** A second session with the same folder is refused with an explanation; `--home` gives it a folder of its own. ([#8](https://github.com/wangkant/personagent/issues/8))
- **No late "what did you mean?"** once the character has answered the person after their complaint, including with a reply to several people at once or one that was delivered only in part. Nor is the question sent when something in the chat was forgotten in the meantime. ([#9](https://github.com/wangkant/personagent/issues/9))
- **That question stays in the history of a private chat** after a restart, and stands there after the message it is about. ([#10](https://github.com/wangkant/personagent/issues/10))
- **Ctrl+C on `personagent up` no longer drops a reply being written.** On the platforms personagent connects itself, it takes no new message, sends the replies under way for up to 30 seconds and then stops; a second Ctrl+C stops without them. Stopping a service or a container sends them too. A message whose picture is still being downloaded is answered as well. ([#11](https://github.com/wangkant/personagent/issues/11))
- **Two changes of a setting in quick succession are both used.** On Windows the page could go on with the first when the second came at the same moment and was of the same length.

### Upgrading

- **A service installed with an earlier version** is still given only 45 seconds to stop. Run `personagent service install` again to give it the time a stop may now take.
- **A container started with `docker run`** is given only 10 seconds to stop. Create it again with `--stop-timeout 60`, as [the deployment guide](https://github.com/wangkant/personagent/blob/main/docs/deploy.md) now shows, and remove it with `docker stop` and `docker rm` rather than `docker rm -f`. With Compose, add `stop_grace_period: 1m` to the service in your `compose.yaml`, or download the file again.

## [1.7.0] — 2026-12-24

personagent now does one thing: a character that talks like a person in the chats you use. The page is new, the character remembers people and stands by what it has said, and what served other purposes is gone.

### Breaking changes

- **Coding assistants are no longer connected.** `personagent connect claude-code`, `codex` and `dsh`, `personagent mcp` and `personagent hook` are gone. An assistant that is still connected finds no tools and reports no error; `personagent connect claude-code --remove`, likewise `codex` and `dsh`, takes the entry out.
- **The API for other software and tools from MCP servers are gone,** with `CHAT_API_*`, `personagent connect api`, `personagent tools` and `mcp.json`. The character still searches the web and reads links.
- **The Practice view and `personagent demo` are gone.** `personagent chat` remains for trying a character in the terminal.
- **The character no longer scores its own replies** (`EVAL_*`, `EVOLVE_*`), and learned items are no longer put into use by hand. It learns from people's reactions as before, and each item can still be taken out of use. `personagent eval` is now `tools/behavior_eval.py` in the repository.
- **The example dialogues, corrections and lorebook entries that used to ship are gone.** They pulled every character towards the same voice.
- **The character starts when personagent opens,** also with an AstrBot of your own. If "Reply to messages" was off, it opens paused.
- **An AstrBot of your own needs the plugin of this version.** NapCat was discontinued in November 2026; the deployment guide says what applies to an existing one.
- **1.6.0 and earlier cannot restore a backup made by this version.** Going back to 1.6.0 itself keeps settings, chats and memory. If the character writes first only to you, 1.6.0 reads that as off, and it shows an empty message for each new chat begun on the page.

### Updating from 1.6.0

- **Your settings, character, memory and sign-ins stay.** A value in `.env` counts also when the page no longer offers it. `personagent doctor` names settings that no longer exist; they can be deleted, as can `mcp.json`, which may hold keys.
- **`persona.txt` is not changed.** If it is the unchanged text of a ready character, the page offers the new version and keeps the old text as `persona.txt.bak`.
- **Lorebook is now called background notes.** Your own files in `data/` are used as before.

### Added

- **A new page with five views:** Chats, People, Character, Chat apps and Settings, in ten languages. The character you chose is shown beside the chat and gives the page its colour, and personagent has a new icon.
- **Every chat in one list.** Groups and private chats of all connected apps can be read beside your own, as far back as the chat record is kept. Where the character stayed quiet, a line names the reason. New chats that ask for approval are at the top. A group on Telegram or Discord has a link that opens it there.
- **People.** The page shows what the character remembers about everybody it has met and how the two get on. An entry can be corrected, removed and restored, and a person can be forgotten altogether.
- **Pause and mute.** Pause stops the character everywhere until you select Start, also when personagent is closed in between. A single group can be muted without a restart.
- **Pictures in your own chat.** Once the character can read pictures, you can add, paste or drop them there.
- **Access from other devices is set up on the page.** Under Settings > Access you allow it, choose a password and see who is signed in. Before, this needed an entry in `.env` and a restart.
- **The character stands by what it says about itself.** A cat or a class it mentions is still true next week, in every chat. What it says to one person or promises somebody stays in that chat.
- **It keeps its word and knows how long it has known somebody.** What it promised for a day comes up when the day arrives, and it notices how long it has been since the last time.
- **More from the chat apps.** The character sees pictures on WeChat and sends stickers on WeChat and the official QQ bot. The typing sign shows on every app personagent connects itself, except Twitch, as far as the app allows it, and on Mattermost. The page names a chat that the character cannot serve, such as an encrypted Matrix room or a group in which it may not write.

### Changed

- **It talks more like a person.** About 3,000 characters of guidance replace some 25,000, and your persona takes precedence over them. Each reply needs far fewer input tokens. In Chinese and Japanese, the punctuation follows the sample lines of the persona. Names of up to 32 characters are read in full, instead of the first 8.
- **The seven ready characters are new, and drawn as one set.** Each has a place to live, people around it, opinions and matters that go on.
- **It decides for itself whether to join in,** from its character and the conversation.
- **Writing first is one choice:** never, to you, or to anyone it may chat with. It writes at most once a day to a person, never at night, and not again before the person has answered.
- **The first run asks for the language, the character and the model.** The character can be a ready one, a character card or a sentence of your own, or everything comes back from a backup.
- **Background notes can always be on,** also those a character card marks so. The page tells when a note was last used, and a changed note counts from the next message.
- **The settings are few and saved together.** A refused value is named, and the character restarts at most once. Limits and timings are no longer on the page; the deployment guide lists them.
- **New chat keeps the earlier chat** for as long as the chat record is kept.
- **Asked what it has learned, the character answers in plain sentences.** A new name keeps what it learned.
- **From another device,** a character card can be downloaded, and the model's key is no longer shown in full.
- **The chat apps are connected by the rules they have today,** and the steps match what each app's site shows. Lark, outside China, can be connected with its own server address. An IRC network is told that this is a bot and, if you enter your nickname, who runs it, as Libera.Chat requires.
- **Replies stay where the question was asked,** in topics of Telegram and Zulip and threads of Matrix, Slack and Mattermost. On Feishu / Lark they no longer each quote the message they answer, and on DingTalk they are plain text without the title "AstrBot". A Discord thread is approved with its channel. Other bots are not answered on IRC, Zulip, KOOK, Mattermost and Misskey.

### Fixed

- **A message can no longer stop the character.** A row of `@` before its name, or a long run of spaces, kept it busy for minutes or for good. A character card with long gaps in its text did the same to the page.
- **Nobody gets past the approval of new chats.** An app whose connecting was cancelled stayed connected and answered everybody, and on Windows this could also happen for an instant while the settings were saved. An IRC name that the network does not confirm cannot be made your account, since anybody can take it.
- **The latest messages are no longer lost on Windows** when personagent quits, updates or saves a setting.
- **No gap in the chat record.** A private chat that began with a memory command after some quiet days was not recorded for a while, and after a long silence a note could show the wrong messages as its source.
- **What is forgotten stays forgotten, and nothing else goes with it.** A forget works in more languages and also on a full disk; when it is unclear which note is meant, the character asks. "Do not keep" also deletes the latest messages of the chat apps, which stayed on disk before.
- **A restore puts back the whole backup or changes nothing.** The backup now holds the character's picture. Who may open the page, and the password for it, stay as they are on this computer. Clear memory keeps who may chat, and stickers work again after Delete everything; only Twitch has to be connected again after a restore from there.
- **Replies that were never sent.** Everyday sentences, prices, times, sums, `<3`, `25℃` and units such as `㎡` pass the filters or are written out. A closing "hope this helps" is cut instead of costing the whole reply.
- **Messages around a restart are answered,** once and in the order they were written, on more apps than before. Adding or removing an app waits for the replies under way, and the apps start again by themselves after a crash.
- **Errors are named as what they are,** such as an empty account, a wrong key, an unknown model, a damaged file or a full disk. After a failed reply the character asks to be written to again, and the page waits 7 minutes for a slow model instead of 2.
- **Memory commands are read in more forms:** with the character's `@name` in front on Telegram, IRC and the official QQ bot, and with Spanish vos (`anotá`, `olvidate de`). Somebody mentioned in a command keeps their name. ID and account numbers of more countries are not saved as notes, while order and phone numbers are no longer taken for one.
- **More of a message is understood,** such as quotes, forwarded messages, polls, places and QQ faces. Discord pictures arrive through a proxy, Telegram admins who post anonymously are answered, and a Telegram group that becomes a supergroup keeps its approval and its memory. On Matrix no message of a burst is missed, and the character follows you to an upgraded room.
- **More replies arrive.** The official QQ bot also sends one when the message it answers is too old or was answered too often. A picture that is refused no longer costs the words on Discord and Stoat. A message whose connection never opened is sent once more.
- **An app can be set up again without typing everything once more,** also IRC while it is connected. A bot that is refused no longer replaces the one that worked, a banned or renamed Twitch channel no longer stops the others, and a WeChat sign-in that asks for digits can be finished.
- **Through AstrBot and Satori.** A message that only mentions the character is answered at once; AstrBot waited a minute and took whatever was said next as the call. The Satori connector keeps trying for as long as its server is away.
- **The key of a new model service is no longer sent to the backup model's old address.**
- **Windows.** The installer works with a user name that is not ASCII and says what to quit when personagent is running. A folder that refuses writes no longer freezes the character, and closing the window ends personagent at once.
- **An update that changed nothing is no longer reported as done,** and model use counts short sessions.

## [1.6.0] — 2026-12-21

For the people who find personagent by themselves: the page is rebuilt around the character, with a first run in three steps and settings one section at a time; a message that got no reply says why, on the page and in the terminal; and there is a place to ask, to report and to suggest.

The licence is Apache 2.0 from this version on.

### Added

- **A place to ask, report and suggest.** The README has a "Help and feedback" section in all ten languages, and the issue chooser has four forms: Bug report, Persona report, Feature request and Question, beside Discussions. `SUPPORT.md` says what to check first and which form is for what, the contributing guide welcomes suggestions and describes a small first contribution, and the security policy covers the page from another device, approval of new chats, MCP tools and the OpenAI-compatible API.
- **The terminal says where to turn.** `personagent --help` and `personagent doctor` end with the link to the guide's troubleshooting and the link for problems, questions and ideas. `personagent help`, `personagent help <command>` and `personagent version` are answered.
- **`personagent doctor` says what produced it.** Under the title it prints the personagent version, the Python version, the system, how this copy was installed, and where the home and its `.env` are, with your own folder written as `~` there and in the commands it suggests, so the output can be pasted into a report. `doctor --json` carries the same as `version`, `python`, `platform`, `install`, `home` and `env_file`. No key or setting value is printed.
- **`personagent chat` reports a new version.** It prints the same notice as `personagent up`, with the command for this installation, and asks PyPI at most once a day in the background unless `UPDATE_CHECK_ENABLED=false`.
- **The App view links the guide and the places to ask.** At its top, **Guide**, **Report a problem or suggest something** and **Discussions** open the guide, the issue forms and the discussions on GitHub.
- **The health check's result can be copied.** **Copy result** copies it as text to paste into a report, with the version, the system and how this copy was installed, and with your user folder written as `~`.

### Changed

- **The licence is now Apache 2.0.** personagent is free to use, change and share, for commercial purposes too. The connectors under `integrations/` stay under the MIT License, and the three character portraits stay under CC BY-NC-SA 4.0, which does not allow commercial use. Versions 1.4.1 to 1.5.0 were released under the PolyForm Noncommercial License 1.0.0 and copies of them stay under it. A `NOTICE` file names the parts and their licences.
- **The local page has a new look.** Settings stand in boxes, fields have an edge that turns blue while you type in them, and the greys are cooler. It replaces the white page without boxes that came before.
- **The sidebar is in a new order, and Quit is at its foot.** The character is at the top, with its state under its name, and opens the chat. **App**, **Character & settings**, **Quit** (**Sign out** on another device) and the version number are at the bottom. Quit and the state were at the top right before. The sidebar shows only icons in a narrow window or when you close the sidebar.
- **New chat and Forget this page's chats are in the ⋯ menu** at the top right of the chat. **Memory commands** is in the message box.
- **Character & settings shows one section at a time:** Model, Character, More features, Tools and Advanced settings. The character's name, personality and language, the Persona box, the character card and the lorebook are under Character; the model's name and address are under Model.
- **The first run is three steps:** the page's language, the character and the model. **All settings** leaves them for the whole page.
- **`/reset` in `personagent chat` asks first.** Typed at a terminal, it says what it deletes and waits for a second `/reset`. Piped input is unchanged.
- **The terminal chat's banner names `--dm` and `--name`,** and says so when a name longer than 8 characters is shortened for the character. A message over 1000 characters is answered with a note that only the first 1000 were read.
- **`personagent chat` and `personagent demo` follow the system language before setup.** Their messages use `AGENT_LANG`, else the system's language, as the rest of the command line does. Without a key they name `personagent init --terminal`, which asks in the terminal; before, they named the command that opens the page.
- **A group turn in `personagent chat` ends after one and a half `LLM_TIMEOUT_S`,** as the live character's does, and `...` shows that a slow reply is awaited; before, a model that hung could leave the screen blank for about six minutes.
- **The guide covers every way of installing.** It gives the update and uninstall command and the home folder for each route, says what to remove on macOS, Linux and Docker, and explains a failing model call under Troubleshooting. The deployment guide says what a health check costs.

### Fixed

- **You can leave the chat while a reply is on its way.** The other views open and the reply is in the chat when you return; before, the page asked you to wait.
- **The page says why a reply failed.** A refused key and a used-up limit each have their own sentence in the chat; before, every failure read the same.
- **A lost connection to the app is said as such on the page.** Saving or sending after personagent was closed says that the connection was lost and to open it again; before, it read "The operation did not complete. Try again."
- **Replies a model sent in another shape are no longer lost.** A reply that arrives as a list of parts, after a `<think>` block, as a list of lines, or as one text under a key such as `response` is read; before, the character said nothing. An object whose only text sits under any other key is still dropped. The tidy-up of memory reads a JSON object wrapped in prose.
- **Each provider is asked in its own spelling.** Thinking is switched off with `enable_thinking` on the Qwen-family hosts and with `reasoning_effort` where that is the control. A refusal of JSON mode (including OpenRouter's 404), of a fixed temperature or of an effort level is learned and the call repeated without it. A 429 that says the balance is gone is reported as a billing problem, and a conversation too long for the model has its own message.
- **Web search finds more and names its source.** The keyless search asks in the region of the chat's language, asks again across a fixed list of engines when an answer is empty, stays within 20 seconds, and also runs when Tavily fails. Every result keeps its address.
- **A lookup that failed is said, not hidden.** A search that found nothing and a tool that failed or was refused now leave a short line for the reply, and the character says it could not check instead of answering as if it knew. Tool arguments sent as an object are read.
- **ID numbers, card numbers, passwords and one-time codes are never saved as notes.** A Chinese ID number with a correct check digit, a card number that passes the Luhn check, or a password or code word followed by its value is refused by every path that keeps a note, and the person who asked is told so in their chat language. Order numbers, phone numbers and group ids are kept as before. The chat log still holds the line as typed.
- **A tool its MCP server marks destructive cannot be opened to anyone.** It is offered only on the admin's turns, even where an older `mcp.json` says anyone. Tools without that mark behave as before.
- **`personagent chat` names the cause when a reply fails.** The error line carries the model service's own reason. An empty balance, OpenRouter's daily free limit, a model that is too slow and an empty answer each have their own sentence; before, they read "check LLM_API_KEY", "wait a moment", "could not reach the model provider" and "the model chose PASS". A fault in personagent itself says so, keeps its traceback in `runtime/trial/chat-error.log` and names where to report it.
- **The prompt of `personagent chat` edits lines on macOS and Linux.** The arrow keys move the cursor and recall earlier lines, and a long paste arrives whole; before, the arrows typed escape codes into the message.
- **Ctrl+C in `personagent chat` leaves with the goodbye line.** On macOS and Linux the first Ctrl+C at the prompt seemed to do nothing and the next line ended the chat without a word.
- **Slash commands are read by their first word, in any case.** `/help me` and `/Quit` work.
- **A SOCKS proxy no longer breaks every model call.** personagent installs httpx with its SOCKS support, so `ALL_PROXY=socks5://...` works; before, setup and `personagent doctor` passed and every message failed.
- **A model on this computer is asked directly.** Ollama, LM Studio and any other model or embedding address on this computer that starts with `http://` is reached without the proxy set for the internet, as setup and `personagent doctor` already reached it.
- **A web page where the model should be is said plainly.** When `LLM_BASE_URL` answers with a page (a wrong address, a network's sign-in page), the call is not repeated, `personagent chat` says to check the address and the network, and the page no longer shows the model as reachable.
- **A damaged or wrongly saved file is one sentence, not a traceback.** `personagent chat` names a damaged `persona.card.json` or trial file, a card saved with a BOM loads, and every command, and the dialog of the desktop icon, says when `.env` is not saved as UTF-8.
- **An empty balance is no longer something to wait out.** When a service answers HTTP 402, `doctor` says to top the account up or use another key, and the page's health check files it under the account's limit.
- **Messages link the deployment guide instead of naming `docs/deploy.md`,** which an installed copy does not have, and `doctor`'s hints spell the command as this install runs it, such as `uvx personagent ...`.
- **`personagent start` on Linux without a display opens no browser.** It prints the link and names `personagent up --page`. `--browser` still opens one.
- **`personagent run` no longer exits 0 when the service failed to start.** It exits 3, so a service manager starts it again. A refused start still exits 2.
- **A service finds the programs your tools need.** `personagent service install` writes the PATH of the terminal it is run from into the systemd unit and the LaunchAgent, so a tool started with `uvx` or `npx` is found. When PATH changes, run it again; on Linux too it now restarts a running service.
- **After an update on macOS and Linux the reopened app leaves a log** in `runtime/desktop/app.log`, and a start that failed without a terminal says where to report it.
- **Saving a card or a backup finds Desktop and Documents on a Linux desktop in any language,** read from `user-dirs.dirs`.
- **Updates find uv where the installer put it,** and the installers no longer run an old uv they had just rejected. A failed install ends with the manual way and the address for reporting it.
- **Setup's key test reads the answer.** An address that answers with a web page (a wrong Base URL, a network's sign-in page), with something unreadable or with an error inside a normal answer no longer gets "It works."; setup says what came back and what to check. `personagent doctor` says it in the same words, where it printed `JSONDecodeError` on every row.
- **Gemini's errors are read for what they are.** A wrong key is reported as the key; before, `personagent chat` pointed at the model name and the address. The free tier's limit per minute is a limit to wait out, so the call is repeated or goes to the fallback model; before, it was handled as an account problem.
- **`personagent chat --dm` says when the model sent nothing,** as the group chat does; before, it read "stays quiet: no usable reply came back". A chat in which nothing was said is no longer taken for an earlier session.
- **Leaving the first setup at the model or key step keeps the language you chose;** the commands after it were in English.
- **The new-version notice names your home.** Under `uvx`, the command it prints includes `--home` when you use a folder other than the usual one, so the copied command opens the same character.
- **`personagent service remove` says when no service is installed.** Before, it reported one as removed.

## [1.5.0] — 2026-11-16

Beside the mature assistants: a connected platform answers only the chats its admin approves, OpenRouter signs in without a pasted key, the character uses tools from MCP servers, and personagent runs on a server or in Docker with its page behind a password.

Starting from nothing: one line installs personagent on a computer with no Python, the setup page offers the model the computer already has, a shared character card becomes a character with one file, and any software that speaks to an OpenAI-style address can talk to the character.

Thirty people's worth of first use, simulated in two rounds: a newcomer, a group owner, someone who writes their own character, a person who wants to see and manage what is remembered, a sysadmin without a display, a connector author, native readers of eight languages, someone who uses only the keyboard, someone upgrading from 1.4.4, a reader who checked the docs against the product sentence by sentence, and others. What follows is what they ran into.

### Added

- **Approval of new chats.** A platform connected from now on answers only the chats its admin approved; a home set up before keeps answering as it did until its owner changes it. A stranger who writes to the character gets one fixed line with a short code and no model request is made; a group that was not approved gets silence, and one line a day when someone calls the character there. The requests show under the connected platform in Connect apps with **Approve**, **Decline** and, for a direct message, **This is me**, which also makes that person an admin once you type the code your own chat received, so becoming the admin no longer needs anyone to find their own id, and a stranger who wrote first under your name cannot be confirmed by mistake. `personagent access` does the same in a terminal (`list`, `approve`, `admin`, `decline`, `undo`, `policy`), the setting is `ACCESS_APPROVAL_PLATFORMS`, and approvals take effect without a restart. Approved and declined chats are kept in `runtime/approvals.json`, beside `ADMIN_IDS`, `ACCESS_DM_USERS` and `ACCESS_GROUPS` and never in place of them; a declined chat stays unanswered whatever the policy, and reconnecting a platform keeps the choice made for it. On IRC a sender who is not identified with the network's services can be approved but not made an admin. The page's own chat, the coding assistants and the API are not subject to it.
- **Sign in with OpenRouter instead of pasting a key.** With OpenRouter chosen, one button opens the browser at OpenRouter's approval page, OpenRouter sends the browser back to the page on this computer, and personagent exchanges the one-time code for a key, checks it and saves it; the key never passes through the page. From another device, or in the terminal's setup, the code OpenRouter shows is pasted instead. The key can spend that account's credit until it is removed at openrouter.ai, and the page says so.
- **The model is picked from the service's list.** Once a key works, the model field offers what the service lists, filterable, with OpenRouter's free models marked; a typed name is still accepted.
- **Tools from MCP servers.** **Tools** in Character & settings adds a server by pasting the block from its README, or by a command or an address, and shows its tools, each with a switch and a choice of who may cause its use: the admin only, which is how every new tool starts, or anyone the character answers. The decision that already settles whether to search the web now also offers these tools; at most one is used for a reply, its answer enters the reply as untrusted material, and the character still answers in its own voice. With no tool switched on nothing changes, in behaviour or cost. **Check** connects and lists a server's tools with the exact reason when it fails, and a tool can be tried by hand. The client is personagent's own, over stdio and Streamable HTTP, tested against the official SDK's server. Servers start and stop with the character, a program starts without the service's own keys in its environment, an entry marked `"disabled": true` is not started and a hand-written `mcp.json` keeps what personagent does not read, values under `env` and `headers` are kept as secrets, and Activity, the practice group and `/why` say which tool a reply used. `personagent tools` does the same in a terminal. A tool counts as used by the admin only when the admin wrote the message being answered, and then only the admin's own lines are read to decide. From another device, a server that runs a program cannot be added, nor one at an address inside the computer or its network.
- **The page from another device, behind a password.** `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD` and `PAGE_ALLOWED_HOSTS` let the page listen beyond the computer; it refuses to without a password of twelve characters or more. Another device gets a sign-in page and a session cookie, failed attempts are slowed and capped per address with those still being checked counted in, two passwords are checked at a time, and what only makes sense on the machine itself (opening a folder, the desktop icon, saving a card to the desktop, connecting a coding assistant or an AstrBot folder, updating in place) is hidden or refused there. On the computer itself nothing changes: the token link works as before. `personagent page password` sets the password without echoing it, or prints a random one. Plain HTTP shows the password to the network it crosses; the deploy guide has the safe ways (an SSH tunnel, Tailscale, a reverse proxy with HTTPS).
- **`personagent up` serves the page on a server**, when the page is set to listen beyond the computer or with `--page`, and starts the character as soon as a model is set up there.
- **`personagent service install`** keeps personagent running after a reboot: a systemd user unit on Linux, a LaunchAgent on macOS, the start-at-sign-in entry on Windows; `remove`, `restart`, `status` and `--dry-run` go with it. A stop from the service manager lets the character save what it holds, a start that is refused (setup not finished, a damaged memory file) is not tried again in a loop, and each process's log is set aside once it passes 10 MB.
- **Docker.** A `Dockerfile` and `compose.yaml`: the container runs as a non-root user with the home on a volume and the page on port 8090 behind a password, which is generated and printed once on the first start when none is given. CI builds the image and checks the sign-in on it, and each release publishes it to `ghcr.io/wangkant/personagent` for amd64 and arm64.
- **One-line installers that bring their own Python.** `irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex` on Windows and `curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh` on macOS and Linux fetch uv from a package index (checking its SHA-256), install personagent with a Python that uv manages, add a way to open it without a terminal (a desktop and Start menu icon on Windows, `personagent.command` on the macOS desktop, an application menu entry on Linux) and open it. Running the line again updates, and a copy installed earlier with pip or pipx in the same folder is replaced; a uv older than 0.8 found on the computer is left alone and the installer brings its own. Where PyPI or GitHub cannot be reached, the installers switch to mirrors in mainland China by themselves, and the installed copy keeps using the mirror for later updates; `PERSONAGENT_MIRROR=cn` or `off` decides it beforehand. CI runs both installers on Linux, macOS and Windows.
- **`start.bat` fetches Python when the computer has none.** The source ZIP used to stop with "python not found"; it now builds its environment with a Python that uv brings, through the same mirrors when needed.
- **The setup page offers what the computer already has.** When Ollama or LM Studio is running with a model that can chat, or a model service's key is set in an environment variable (`DEEPSEEK_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY` and six more), the page says so above the model service, and one click verifies it and starts the chat. A key from the environment is read on the server, sent only to the service it belongs to and never to the page.
- **An OpenAI-compatible API, so any other software can talk to the character.** **Other software** under Connect apps switches it on and shows the three values to copy: the address (`http://127.0.0.1:<port>/v1`), a key and the model name (`personagent`). The service answers `GET /v1/models` and `POST /v1/chat/completions`, streamed or not, in OpenAI's shapes and error format. The character keeps its own persona and memory: of a request only the newest user message is read, text or pictures, as a message in a one-to-one chat named by the request's `user`. Replies are text. Without a key only programs on this computer may call, and a service that listens beyond this computer must have one. `personagent connect api` does the same from a terminal, `doctor` has a row for it, and the settings are `CHAT_API_ENABLED` and `CHAT_API_KEY`. A connector may now declare the `text_only` capability, and the character then sends no stickers there.
- **Character cards.** **Character card** under the Persona box reads a Tavern card (V1, V2 or V3; a PNG, a JSON file or a CHARX archive) and shows what it would change before anything is saved: the name, the persona composed from the card's description, personality, scenario and instructions, the example dialogues, the lorebook entries with the reasons any were skipped, and the picture, each with its own checkbox. A persona you wrote is backed up as before, and so are your own example and lorebook files. **Save as a character card** writes the current character as a PNG or JSON card, without keys, memory, learned items or anyone's name. Card files are read with bounds on every size, nothing a card links to is fetched, and its text is treated as untrusted, with control characters removed. A picture of your own is kept as `avatar.<type>.bak` before a card's replaces it. `personagent character import`, `export` and `draft` do the same from a terminal.
- **A persona drafted from a sentence.** Describe the character in a sentence or two above the Persona box, and one request to your model writes a draft in the character's language: who they are and concrete habits, in the form the shipped personas have. The draft is not saved until you save it, and **Restore the previous text** brings the old text back. The request is counted under its own purpose in the App view.
- **Memory has a record under it, and notes are checked against it.** After Anthropic's "The components of agent memory": each chat keeps a searchable record of its own messages for `MEMORY_LOG_DAYS` days (30; `0` turns it off) in `runtime/log/`. Facts and events record the lines they rest on. Consolidation now also reviews a few existing facts against those lines, the most used and never checked first, and confirms, corrects or ends them under the same rules as any other change; a quiet chat with notes due gets one such review a day, inside the existing limits. A reply asked about a past time may quote up to three lines of the record. A note's source is a line that carries most of its words; a memory command said one to one is written to the record and is its own source. Every kind of forgetting reaches the record: a forgotten note takes the lines it cites with it, except a line another note still rests on, and the character's own lines that read it back. Backups leave the record out, a restore keeps it, and Activity shows for each fact whether it was checked and the lines behind it. The instructions for writing notes say what memory is for rather than adding rules. No wiki layer was added: one chat holds a few dozen notes, where the article finds such a layer does not pay.
- **A picture of your own for the character.** Character & settings takes a PNG, JPEG or WebP of up to 2 MB as the character's picture on the page; it is kept in the home and shown only there. With a persona you wrote, one of the three portraits can be chosen on its own, without its personality.
- **A lorebook panel.** Character & settings lists the background entries in use, says whether they are built in or your own, and lets you add, edit, delete and import them, a SillyTavern World Info export included. The word filter and the examples show where they come from, and `doctor` has a row for custom data files.
- **Three settings for a group's owner**, all off by default: reply only when called (`CHAT_ONLY_WHEN_CALLED`), stay silent in chosen groups (`ACCESS_PAUSED_GROUPS`) and let only the admin's corrections teach (`REACT_LEARN_ADMIN_ONLY`). "Reply to messages" now leads the first group of Advanced settings.
- **Start the character from Activity**, without sending it a message first.
- **Model usage by purpose**: the App view lists today's requests as replies, the decision to speak, learning, memory, search and checks.

### Changed

- **A platform that cannot be reached says so.** A connected platform used to stay "connecting" for as long as it could not get a session. After two minutes without one its row reads Retrying with the reason: the platform cannot be reached (with what to set where Telegram or Discord need a proxy), the sign-in is being refused, or the platform has paused the session; it returns to connected by itself. `doctor` prints the same sentences. The websocket platforms now follow the system's proxy settings as the others do (`websockets` 15 or later).
- **Each connected platform says who the character answers there**, with a button that opens the setting which limits it. The defaults are unchanged.
- **Matrix signs in with the bot account's password**, once, and keeps only the access token and device it gets back. The access token Element shows now expires within minutes on homeservers such as matrix.org, so such a token is refused with the reason before it is saved, and a token that stops working reads as an expired sign-in. A long-lived token can still be pasted. The card says that Element's "Start chat" rooms are encrypted and will be declined, and an invitation from an ID other than yours is named in the status instead of declined in silence.
- **The first AstrBot-backed platform downloads through mirrors when it has to**, as the installers do, shows which step it is on, and stops with a sentence of its own when nothing has arrived for five minutes. `PERSONAGENT_MIRROR` (`auto`, `cn`, `off`) decides it beforehand.
- **Platform cards.** Telegram's steps state what a bot receives with privacy mode on, off and as an admin, and name `/setjoingroups`. Discord's turn Public Bot off and list every permission the connector uses. Lark, Slack, the WeCom AI bot and DingTalk have numbered steps, as far as each platform's documentation could confirm them. The IRC card says what an admin's id means.
- **`personagent connect discord` and `connect qq` wait for the platform's verdict on the session**, as the page does, instead of reporting success after the token check alone.
- **The Persona box takes 16,000 characters** instead of 4,000, since shared character cards are often longer; the page says how long the persona is and that every reply sends all of it.
- **The three community characters answer to names of their own**: GPT-chan, DeepSeek-chan and Claude-chan (GPT娘 and the like in Chinese, GPTちゃん in Japanese, GPT쨩 in Korean) instead of the products' names. A character already called ChatGPT, DeepSeek or Claude keeps its name and what it learned.
- **The Satori and Matrix connectors and the AstrBot plugin send voice messages, videos, files and images they cannot fetch as media segments**, as the connector protocol asks, instead of words such as "(sent a voice message)" that the character read as typed by the sender.
- **The page chat says when it shows only the most recent messages**, starts at one of your own messages, and keeps a message that was never answered, marked as such, with Send again.
- **The top bar tells a model that cannot be reached from a running one**, and reads Stopped after Quit. Clear memory keeps the usage record.
- **Japanese uses one word per concept** across the page, the terminal and the docs (連携 for connecting a platform, DM, 訂正, 既定値, メモ and nine more), with line breaks that keep phrases whole.
- **Each thing has one name in every language.** Native readers of German, French, Spanish, Brazilian Portuguese, Russian, Korean, Japanese and Traditional Chinese found the home folder under three names, one word for the program's log, the chat record and the list of what was learned, and the three characters under up to four names each. The page, the terminal and the docs now agree in each language: the home folder carries the App view's name, the three kinds of record have a word each, and the characters are called GPT-chan, DeepSeek-chan and Claude-chan (in each language's form) wherever they are named, in the two other characters' own texts as well. French calls the lorebook « notes de contexte » and the Practice view « Répétition »; Traditional Chinese says 被點名 for being called by name and keeps 呼叫 for calling a model, and its guide's examples are in Traditional characters; command help in German and Russian uses one verb form.
- **Forget this chat on the page also forgets the page's earlier chats.** New chat starts the conversation over and keeps what the character remembers, so a fact noted before New chat was still recalled afterwards, while Forget this chat answered that nothing had been noted. It now clears every chat of the page, and New chat says that memory is kept.
- **Choosing a personality or a portrait over a persona you wrote asks first** and keeps your text as `persona.txt.bak` in the home, with a dated copy beside it for each replacement; restoring the built-in lorebook keeps dated copies the same way. An emptied name box keeps the name instead of renaming the character.
- **The memory command menu under the chat box follows the character's language** in all ten languages; it used to offer the English commands to every language but Chinese. A note is acknowledged with words that say it was saved, and asking to remember the same thing twice keeps one copy.
- **Platform cards say how the bot gets into a group.** The QQ, Telegram and Discord cards have numbered steps that end with adding the bot to a group or server (Telegram's privacy mode included); the NapCat card warns about the account and shows the address to enter; the QQ webhook card says who needs it. The group of platforms that take up to four values is no longer titled "one or two".
- **The hints for your own accounts and for the groups to reply in say which ids work.** A QQ bot connected by QR code sees an openid, not a QQ number; both hints point at Choose from recent chats.
- **Backups default to the `backups` folder in the home** instead of the desktop, the choice is remembered, and the questions before Clear memory and Reset all say that the backup keeps what was deleted, the API key included, until the file is deleted.
- **`personagent --help` lists every command with its purpose.** `up --help` says where it listens, where the logs go and how to stop it; `learned list` gains `--all`; `chat` accepts `/help`; empty states of `learned` and `memory` use the page's words.
- **`up` reports what it did.** It prints the address and the log folder, flushes its lines when its output is a file, and says so when the port was taken and another was saved.
- **`doctor` shows one problem once.** Rows that fail for the same reason point at the first, a row that was not asked no longer reads as a failure, the result names what to fix first, and `--json` rows carry a stable `id`, a `status` of `ok`, `failed` or `skipped`, the table's sentence as `detail` and the raw error as `error`. Empty leftovers of removed settings no longer raise a warning.
- **Errors to connectors name the problem.** `/v1/events` and `/v1/outbox` say which field is missing or not valid, why an event counts as stale, which header made a request count as not local and which check of the envelope failed, and `/health/details` says which header it wants. A `platform` name with a colon is refused, since it would split one chat into two; names are case-sensitive. A request carrying `X-Forwarded-For` is answered `non_local_request`, as documented; the other `code` values are unchanged. The SDK logs a turned-off outbox as a warning and repeats the agent's own sentence when a pull is refused. `run` prints whether callers are checked by token or accepted from this machine only.
- **A forget finds what it means, and says what happened.** "Forget about the cats" finds the note "I have a cat": inflected words match, in Russian and Korean as in English, and a word too short to search for names the one note that holds it. With several candidates the character asks which. It answers that something was forgotten only when something was: a note, an event or lines other than the command's own. A note in the first person is read back as "you said: …", so "I'm allergic to peanuts" no longer sounds like the character's allergy. Acknowledgements that read as a goodbye are gone, a reply to a memory command keeps to the chat's Chinese script, and "小夏你记住…" is read as a command.
- **Settings refuse an id that names no account.** A bare entry must be a QQ number and a prefix must be a platform's name; "telegram-100" used to be saved as a QQ entry and switch every QQ group off.
- **Command hints print the launcher you used.** Started through `personagent` by its full path, the hints show that path instead of `python -m persona_agent`. A misspelt leading option is reported as an unknown option, `chat` echoes piped input and answers an unknown command in one line, `init --help` says that `--key-env` copies the key into `.env`, and `memory forget` says when the chat is not known.
- **The page says what a key is and what each button saves.** First use has a line under the key field on what an API key is and where it comes from, and a key pasted with other words around it gets its own message. The fold under the model service is "Model name and address" instead of a second "Advanced settings", each Save button names what it saves, and the chat's forget button is "Forget this page's chats" with a confirmation of three sentences.
- **Replies that are turned off show as turned off.** The top bar reads "Replies off", the chat has a notice with a button that opens the setting, and a message that got no answer says why. The practice group follows "Reply to messages" and "Reply only when called", so both can be tried before going live; it starts with you as the speaker and says that its demo is played by a sample character.
- **A forget asked for in the page's chat takes the words off the page**: the earlier messages that hold them, the replies to those, an answer to "what do you remember" that quoted them, the page's saved history and Activity's recent lines. An answer to a memory command arrives as one message per line, never cut inside a line.
- **Quit asks first when a platform is connected**, naming the platforms the character will leave.
- **The keyboard reaches everything and keeps its place.** The memory command list takes the focus and closes with Esc; a platform's panel focuses its Back button, Esc goes back and the focus returns to the platform's tile; a lorebook entry's Edit starts at its name; buttons that repeat down a list are named after their item for a screen reader; the focus stays put after saving, deleting, importing and restoring; the current view is marked in the navigation.
- **Lorebook import says why it skipped entries**: disabled, without keywords, without text, already in the list, and always-on entries and secondary keywords, which this lorebook does not have.
- **Activity tells the page's current chat from an earlier one**, and the list of what the character has learned refreshes when the character starts or stops. The App view's log leaves out the page's own polling. A failed web search in the health check says what to change, in the page's language.
- **Narrow windows keep the status dot**, Korean no longer breaks lines inside words, and underscores show in every field.
- **Docs.** The guide, the deploy guide and the quick start were checked sentence by sentence against the product in ten languages: what each kind of forgetting removes and what it leaves, what a backup holds, what a request in the usage numbers counts, the setting behind each control that keeps the character in check, and that the free models still need a key, which costs nothing. The connector protocol defines `handled` and `owned` together, documents repeated and merged messages, lists every error code and has a section on trying a connector locally; the SDK has a README with a complete example. The guide documents the lorebook, word filter and example file formats, what each file in the home holds, how to keep the character in check, and how to remove personagent. All in ten languages.

### Fixed

- **The desktop icon could not be made in a folder whose name the system's code page cannot spell**, such as a Chinese or Korean folder name on an English Windows. The link is now written elsewhere and moved into place, and read the same way.
- **The page chat's owner could be read stale** when it was written twice within one tick of the clock; it is read by content now.
- **One picture that could not be sent took the rest of the reply with it.** On every platform personagent connects itself, a failed picture or message is now skipped and the remaining messages still go out; sending stops only when the platform says the chat takes nothing more.
- **In a group, the typing sign showed for up to a minute before the character decided to stay quiet.** It now shows only for a message addressed to the character in a group it may answer, and goes off when no reply follows. One-to-one chats are unchanged.
- **Telegram answered old messages again after a restart.** The place it has read up to is now kept between runs.
- **A Discord mention of the bot's own role did not call it.**
- **WeChat's one-hour session pause was treated as a lost login**, asking for a new scan; personagent now waits and resumes. A WeChat message without an id was given a random one, so a message delivered twice was answered twice.
- **VK forwarded messages reached the character as the sender's own words, without their content.** They arrive as forwarded messages with their author's name.
- **On IRC, a channel for registered nicknames could refuse the join**, because it came before NickServ had answered. Where the server reports services accounts, an admin is recognised by account, which someone who takes the nickname cannot claim.
- **Refusals the page could not explain**: WeChat scans that need a verification code or hit an account already bound, a declined Twitch sign-in, and Discord or QQ sessions refused for their intents or sharding each have a sentence that says what to do.
- **A second `up` on a running home rewrote `SERVER_PORT`** before it found the home in use, so the next restart moved the service to another port. It now refuses first and changes nothing.
- **A redelivered message was answered `owned: false`**, the flag that tells a connector to answer the message itself. It is `owned: true` with no replies.
- **`memory`, `learned` and `doctor` on a `--home` that does not exist** created the folder or blamed the key. They name the missing folder and create nothing.
- **A piped `init --terminal` refused to ask its questions after writing `.env` and `persona.txt`.** It writes nothing.
- **The App view said "This is the latest version" before any check had been made**, beside "No check has been made yet".
- **Two buttons of the practice group stayed in English** in the eight languages that load after the page; a fact noted in an earlier page chat was labelled "from a group"; an API key pasted with other words around it was reported as a network problem; with Ollama chosen the key box still asked for an `sk-` key.
- **The image understanding hint claimed that text in images is read when it is off.** That holds only for QQ through OneBot.
- **The agent's log held the text of memory command replies**, so a note stayed readable there after it was forgotten.
- **Lorebook entries reached the model with `{admin_name}` unfilled.** It is filled with the name the character calls you, or "the admin" while there is none, and the name works as a keyword.
- **A persona pasted over 4,000 characters was cut without a word**; the page keeps it whole and says it is too long. Changing only the service address asked for the key with the message for a wrong key.
- **Clear memory and Reset all were refused with "running in another process"** on a character started the usual way: the stopped service had not yet let go of the home. They wait for it.
- **The last reply of a chat was not written until another message arrived**, and recent messages were written once a minute. A stop lost the reply, and after the restart its question was taken for unanswered and merged with the next message. Both are written within seconds of a turn.
- **Forget this chat left the replies awaiting a reaction on disk**, with the chat's lines in them; forgetting a note on the page or in the terminal left the message it came from among the recent messages.
- **A note removed after New chat could not be restored**: it belonged to the earlier page chat, and the new one listed nothing as removed.

### Removed

- **`tools/auto_reviewer.py`**, which asked a person to approve each before/after pair into the shared feedback pool. Learning no longer waits for a person: set `EVOLVE_AUTO_ENABLED=true` and the character decides for itself. Pairs already approved into `runtime/feedback.<lang>.jsonl` are still used. `REVIEWER_MODEL` is no longer read: `doctor` warns about it, and the service starts.
- **`tools/evolution_benchmark.py`, `tools/scenario_probe.py` and their scenarios in `data/benchmark/`**, with the `judge` extra (`anthropic`) that only they used. Use `personagent eval --suite learning` to measure learning. `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL` and `BENCH_EVAL_DELAY_S` (and its pre-1.0 name `BENCH_EVAL_DELAY`) are no longer read: `doctor` warns about them, and the service starts.
- **`data/evals/address.jsonl` no longer ships in the package.** Only the project's tests read it; it is now `tests/data/address.jsonl`.
- **The startup re-judging of stickers tagged before 0.2.0.** A sticker's fit with the persona is judged when it is tagged; the check of how a sticker looks still runs at startup.
- **The copy of state files from the folder layout before 0.2.0**, where `memory.json` and the like sat beside `.env`. State is read from `runtime/` only.
- **Code nothing called**, found in a pass over the whole package: unused helpers and constants, a per-turn time zone override nothing set, the `{conv, note}` form of the dashboard's forget request, fields the local page's API returned and the page never read, and two terminal sentences in nine languages that no command prints.

## [1.4.4] — 2026-11-13

### Changed

- **On Windows the app window has no title bar of its own.** The page's top bar is the bar: dragging it or the empty part of the side bar moves the window, a double click maximizes it, and Minimize, Maximize or Restore, and Close are at its right end, named in the page's language. Close does what the system's button did: it hides the window when personagent is set to keep running in the background, and asks first while a platform is connected. The window keeps the system's resize borders, shadow, snapping and taskbar entry, and a maximized window leaves the taskbar visible. The top bar now stays in place when a long page scrolls. With the taskbar set to hide itself, a maximized window stops two pixels short of that edge so the taskbar can still be called up. A WebView2 too old for this, a page that does not load, and the window on macOS and Linux keep the system's title bar, and a browser tab opened on the same address shows no window buttons.

## [1.4.3] — 2026-11-12

personagent is now described as an agent that behaves like a person, on every platform you use, and this release makes it more like one where it shows: replies go out at a typing pace, and what a model wrote as ordinary prose is sent as separate, readable sentences.

### Added

- **Replies on the platforms personagent connects itself arrive at a typing pace.** On Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat, QQ and WeChat a reply used to go out as a burst. Each message now follows the time a person takes to type it (six to eight characters a second and a short pause, at most seven seconds), as on QQ through OneBot, and the wait for the model counts toward the first one. Telegram, Discord and Matrix show their typing sign meanwhile, and shortly after a private message or a message addressed to the character arrives. A typing sign that the platform is slow to accept is given up after two seconds, so it delays a message by two seconds at most. A reply to a chat waits for the reply before it. A message the character sends on its own pauses six seconds at most in all and waits five seconds at most behind a reply.
- **The page's chat shows a reply the way it is written.** Three dots stand for the character typing, and the messages of a reply appear one at a time instead of together. What the character sends on its own arrives the same way.

### Changed

- **Sentences a model wrote as ordinary prose are no longer run together.** The default style never sends a Chinese or Japanese full stop, an ellipsis or a long dash. They used to be removed, which joined three sentences into one long message with spaces, glued the words on both sides of an ellipsis together, and left two English clauses with nothing between them. A full stop now ends a message; short sentences still share a line, and a reply gains three messages at most this way. An ellipsis between words becomes a comma in Chinese and Japanese and three dots elsewhere. A long dash between words becomes a comma, one between numbers stays a range, and a single one with no spaces between Chinese, Japanese, Korean or Russian words stays a space. Before a sticker, an emoji or another mark, an ellipsis or a long dash is removed as before.
- **The speaking rules ask for text that is easy to read.** In groups and in private chats the character is told to keep one thought to a line, to use the words people say aloud, to give the answer first with at most one small example when asked to explain something, and to leave out essay connectives such as "first, second, finally" and "in short" in any language. The lines the rules quote as examples are not to be copied or translated word for word.
- **personagent is described as an agent that behaves like a person, on every platform you use.** The README in all ten languages, the cover picture, the package description and the terminal help no longer introduce it as a character for group chats only. The README's opening table now lists what makes it like a person (its character, memory, learning and judgement of when to speak) and then where it works, and the section "Put it in your group" is named "Connect your platforms". No ability changed.

## [1.4.2] — 2026-11-12

The character decides by itself what it learns, and nothing waits for a person any longer; a memory that keeps the thread of each chat across restarts, with dated events and facts it keeps current; the character's abilities after an audit; and `personagent connect <platform>` for servers without a display.

### Added

- **The character decides what reactions cannot settle.** Where a person used to be asked, the character now judges with one model call and records its decision and reason in the ledger: two people's corrections that disagree, two rewrites of the same reply, a reply worth repeating that a person approved, a correction from the person the reply was for that nobody confirmed within `REACT_FIX_WINDOW_S`, and a complaint about an item already in use. It puts the item in use, sets it aside or keeps observing it. It never puts in use a rewrite that the person it concerns refused. Before it decides, rules in the code discard a wording or lesson that carries a link, a mention of everyone, an instruction to the character or an advertising marker. An item is judged again only when the accepted reactions for or against it in its own chat change, and a failed or unusable answer changes nothing. A bystander's complaint about an item a person put in use by hand is recorded and withdraws nothing. Evidence that meets the rule still puts an item in use with no model call. `PROMOTE_JUDGE_ENABLED` (on) turns this off, and `PROMOTE_JUDGE_MODEL`, `PROMOTE_JUDGE_INTERVAL_S` and `PROMOTE_JUDGE_BATCH` set the model and the pace.
- **Items under observation are set aside after a time limit.** An item with no new reaction for `PROMOTE_OBSERVE_MAX_DAYS` (30 days; 0 = never) is set aside, and its record says so.
- **A person can bring back what the character, the time limit or a rule withdrew.** `personagent learned restore <id>`, **Bring back** in **What the character has learned** and the API action `restore` put in use again, after checking for a rewrite already in use, what the character or the time limit set aside and what the character or a rule took out of use. What a person undid or set aside, and what a content rule discarded, stays as it is, and the command says so in a sentence.
- **A memory that outlasts the conversation window.** Every message carries the time it was sent. The recent messages of each chat are kept on disk for 72 hours (`runtime/recent.json`, `MEMORY_KEEP_RECENT`), so a restart keeps the conversation. When older messages leave the window, one model call on the judge model reads that stretch of the chat and updates a running summary of earlier conversation, dated events with the people who took part, and the facts about people and the group: it adds, updates, ends and merges them. Each change is checked on its own, and a fact about a person must come from that person's own words. It replaces the earlier tidy of notes.
- **Recall chooses what to remember.** Each reply receives, within `MEMORY_PROMPT_CHARS` (2,400 characters), the summary and the facts and events that best match the message, weighed by how recent and important they are and how often replies drew on them. A person named in the message is recalled even when quiet. A time such as yesterday or last week, in any of the ten chat languages, brings that time's events first; when nothing is remembered from then, the character is told so and does not invent it. A fact is a person's own only when that person's own lines carry it. What one member says about another is kept as said by that member, never leaves its chat, and never changes, ends or merges into that person's own facts; a group fact that names someone needs that person's own line. Event dates and the day of a plan are taken in the character's time zone. The decision whether to speak sees only the summary.
- **What the character removes can be restored.** What it replaces, merges, ends, removes to make room or rewrites is kept for 30 days (`runtime/memory_trash.jsonl`); an item forgotten on the page or in the terminal, for 24 hours. A forget asked for in chat stays final, and an old message cannot bring it back. After it, or after **Forget this chat**, the daily `.bak` copies are written again and `memory.json.pre-v2` loses what was forgotten. A forget that lands while a consolidation of that chat is running discards that consolidation's answer.
- **Remembers shows everything a chat remembers.** In the Activity view: **Always in mind** with the date it changed and **Restore previous version**, **Earlier in this chat**, **Facts** with whom each is about, **Said by**, when it was first noted and last used, dated **Events**, and **Recently removed** with the date until which each item can be restored. Every item can be forgotten, the forget can be undone, and a line shows how many of today's consolidation calls are used. **Forget this chat** is offered for every chat.
- **`personagent memory`** lists what each chat remembers (`list`, `--chat`, `--json`), what can still be restored (`removed`), forgets an item by id or by a unique start of it (`forget`, and `forget core --chat` for the core note) and restores one (`restore`). It goes through the running service, or edits the files when the service is stopped.
- **Memory settings.** A **Memory** section in **Advanced settings** holds `MEMORY_CALLS_PER_DAY` (40 consolidation calls a day for all chats; 0 turns consolidation off), `MEMORY_TIDY_EVERY`, `CHAT_CONTEXT_MESSAGES`, `MEMORY_PROMPT_CHARS`, `MEMORY_EPISODES_MAX` (120 events per chat) and `MEMORY_KEEP_RECENT`. A chat is consolidated at most 16 times a day, at least 20 minutes apart; failures back off from 10 minutes to 6 hours, and three in a row pause consolidation for an hour. A malformed answer counts as a failure, and its valid changes are still kept.
- **A private chat can follow up on a plan.** When the character remembers a plan for a given day and may speak first in that private chat, it can ask after it once in the three days after.
- **A correction that teaches a fact is remembered.** When an accepted correction teaches a standing fact, such as how someone likes to be called, but carries no better reply, the fact is kept as a remembered fact of that chat.
- **Model use per model and per day.** personagent counts requests, tokens and, where the provider reports it, cost from every model response. The App view shows today and the last 7 days, and `personagent doctor` prints the same (`doctor --json` adds `model_use`). The counts are kept for 8 days in `runtime/model_usage.json`, which is written in the background, so counting never delays a reply.
- **Nicknames in the persona card.** `aliases` in `persona.card.json` lists names that call the character as its name does. Names are matched ignoring case, full-width letters and accents; ñ, ã, õ and й in a message count as letters of their own.
- **`personagent connect <platform>` connects a platform from the terminal.** QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat are connected with the same steps, checks and saved form as **Connect apps**, so a server without a display needs no page. `personagent connect` alone lists the ten platforms and which of them are connected. Each value is also an option; `--no-input` asks nothing and exits with code 2, naming any missing value; `--remove` disconnects. QQ and WeChat print their QR code in the terminal, with the personagent window as the fallback, and Twitch prints a link and a code and waits for the approval. `personagent up` then runs personagent with its connected platforms. In `personagent start --terminal`, option 3 offers these platforms and option 5 starts personagent with them.
- **The page's chat shows pictures.** Stickers and pictures the character sends appear in the Chat view and stay in its history. A picture that is no longer stored shows a short note in its place, and the page serves a stored picture only while a message in its chat shows it.
- **The page's chat shows what the character sends later.** The answer to a memory command sent while a reply was on its way, and a message the character starts itself, appear within a few seconds while the Chat view is open, without a reload, and stay in the history. The local page is an outbox connector of its own (`connector_id` `local-welcome`) and receives only the deliveries for its own chat. A message that arrives while the chat is being forgotten is not counted as delivered, and a restarted character service is pulled at once.
- **What a coding assistant says reaches the page's chat.** What is said through `talk`, and a remark after a coding turn, appear in the Chat view marked **via a coding assistant**, also when no page was open at the time. A hook's cue does not appear.
- **`personagent eval --suite memory` measures memory with no model and no key.** Its cases, in English and Chinese, each test one mechanism, from recall, updates and time words to forgetting, restoring, restarts, room boundaries and the call limits. Consolidation answers are written in each case, and the report counts the cases that hold per mechanism: 21 cases per language, all of which hold in this version.
- **Offline checks of addressing and of the eval itself.** `data/evals/address.jsonl` holds lines in all ten chat languages that do or do not call the character, and the tests check each one with no model. The `speak` suite of `personagent eval` adds turns where the admin calls the character and turns in a quiet room where it may start a conversation (80 cases per language), and a `learning` case may omit the accepted retry, so that the character decides alone after the fix window, as in a live chat (25 cases per language).
- **The app window is tested on Linux, macOS and Windows.** A CI workflow installs personagent with the app extra, opens the window, sets the page up and chats inside it with a stand-in model (`tools/window_smoke.py`).

### Changed

- **Nothing the character learns waits for a person.** The Activity view has no **Waiting for you**, **Keep** or **Discard**. **Learned** says how each item came into use: because the reactions agreed, by the character's own decision with its reason, or by a person. **Still under observation** says in one sentence where each item stands and when it will be set aside, with no buttons. The dot on Activity means only that something new came into use since you last looked, and the per-chat count of waiting items is gone.
- **What the character has learned has three tabs**: **In use**, **Observing** and **Set aside**. Each item says who decided it and why: the reactions, the character, a person, the time limit or a rule. The actions are optional: **Put into use now**, **Set aside**, **Undo** and **Bring back**.
- **The terminal says the same.** `/why` and the trace in `personagent chat` show how many agreeing reactions an item has of how many it needs, that the character is deciding it, or that it looked and keeps observing, with its reason; the state `proposed` reads `observing`. `personagent learned` lists the items under observation by default, with the date each will be set aside, says for decided items who decided and why, and `show` prints the character's record and the judge and model of each step. The character's own answer to "what have you learned" counts items under its own review and says "decided by me" or "put in use by hand", in all ten chat languages. Nothing is described as left for the admin.
- **`PROMOTE_AUTO_ENABLED=false` stops new learning altogether.** Nothing new is put in use, neither through reactions nor by the character's decisions; what is in use stays. With `PROMOTE_MIN_SPEAKERS=2` an item the second person has not yet confirmed stays under observation.
- **Forget this chat forgets everything that chat remembers**: its facts, events, summary, core note, recent messages and the removed items that could still have been restored. It no longer deletes notes about you that other chats keep, and the confirmation says so.
- **In a group, "what do you remember" lists only that group's notes**, even with `MEMORY_SHARE_ROOMS` on, followed by up to three dated events the caller took part in. A forget in chat also removes matching events, sentences of the summary and recent messages.
- **`CHAT_CONTEXT_MESSAGES` and `MEMORY_TIDY_EVERY` keep their names with a new meaning.** The first is the number of recent messages kept per chat for replies and consolidation; a reply reads at most the last 60, or 30 when called. The second is the number of notes written in replies that also starts a consolidation, and 0 turns off every memory model call.
- **Memory files migrate on the first start.** Notes gain an id, an importance and a use count. The old file is kept as `memory.json.pre-v2`, and `memory.json`, `core_memory.json` and `episodes.json` are copied to `.bak` once a day. A damaged one stops `personagent run` and `up` with one sentence naming the copy to put in its place, instead of a traceback. An earlier version still reads the migrated `memory.json` and ignores the new files.
- **The core note is shown as 常驻记忆 in Chinese** (常駐記憶 in Traditional Chinese), and the French, Korean, Portuguese and Russian names say "always present".
- **A model failure in the page's chat is reported in words** with **Send again**, where the character used to answer with an in-character excuse.
- **The health check probes each model where the agent sends that work.** **Group chat replies** probes `LLM_MODEL`. The new **Web search decision** row probes the judge model and fails when it does not call the search tool, because search would then never run. The new **Reaction judge** row probes `REACT_MODEL` and is skipped while `REACT_LEARN_ENABLED` is off, and **Self-review model** follows `EVAL_ENABLED` and the resolved `EVAL_MODEL`.
- **Activity explains every outcome of a turn** in the page's language: the model did not answer; the reply was held back by a safety check; the reply could not be delivered; the character considered starting a conversation and decided against it; the message was answered in the same reply as another. An unknown reason reads "for another reason".
- **Several callers are answered together.** When several people call the character within one short wait, one reply answers them all and mentions the latest caller. When that reply is not sent, Activity shows a line with the reason for each caller.
- **The admin calling the character in a group is answered as a call**, and a long message that calls it reaches the model whole, up to 1,000 characters.
- **A picture that is slow to read keeps its place.** In a group the reply waits for its caption, up to 20 seconds when nothing else is running, and answers the picture and the text after it in one turn and one model call. In a private chat, a picture the character cannot see is named as unseen, so it asks instead of describing it.
- **Voice, files, videos and forwarded messages reach the model as what they are**, with a voice message's transcript where the platform gives one, and mentions carry the person's name. A mentioned person's name and the words of a forwarded message are marked as not the sender's own, so they call no one and run no memory command; a mention of the bot inside a forward on Discord or Telegram is not a call. The persona card's `reply_style` now reaches the prompt: `"emoji": true` allows emoji as the character uses them, and a `max_chars` below 800 is stated as a length limit.
- **The web search decision reads the three lines before the message**, so "what do you think of it?" is looked up for what "it" is. Whether the decision is made still depends on the message alone, so the cost is unchanged.
- **Stickers are collected on every platform.** Pictures posted in groups that arrive inline or marked as stickers, on the directly connected platforms and through connectors, enter the sticker library as on QQ. A photo a connector sends only as a link does not.
- **Learning from reactions is stricter about whom a reaction concerns.** An @ with no quote is matched to the sender's own latest reply first. The reaction judge writes its follow-up question in the chat's language, and a question in another language is not sent. A person's complaints about replies to themselves no longer block them from teaching.
- **A connector that pulls the outbox keeps its conversations.** An event from a connector without the outbox capability no longer replaces the route that a different connector with it holds for the same conversation. A pulling connector, the local page among them, therefore keeps reaching a conversation after another program, such as a coding assistant, has spoken there, and the character's own messages keep reaching the page. An event from the same connector, or from any connector with the outbox, replaces the route as before.
- **For connectors and scripts.** A group message more than 10 minutes old when it arrives, within two minutes of its platform's first message since the start, is kept as context and not answered; later, a connector whose clock runs behind is still answered. A mention of the bot after a `forward` segment is not a call. New segments `media` (voice, video, file, an unfetched photo or a sticker) and `forward`, and `name` on `mention`, are read; see the connector protocol. An item of a DM response may carry `"reason": "excuse"`, which marks the short message sent when the model failed. In the Activity API, `pending` is now `observing` in `GET conversation` and in each chat of `GET conversations`, which also gains `latest`; each item carries `standing` or `by` and `why`; `restore` is a new candidate action, and `promote` no longer brings back a rolled-back item. New memory routes are `memory/restore`, `memory/forget_chat` and `memory/list`, and `memory/forget` takes `kind` and `id` and returns the `tid` to restore. The page's own `/api/activity/decide` accepts only `rollback`. The ledger gains a `review` row and `judge` and `model` fields on lifecycle rows; an earlier version moves a `review` row aside as an unknown row kind and keeps working.
- **The Twitch tile on Connect apps says "Channels only"**, where it said "Groups and DMs". The character chats only in the listed channels; Twitch whispers are not supported.
- **One formal register in every language.** The documents and the terminal text in all ten languages use formal written language and the names the app shows. The German terminal chat says "Auf Wiedersehen." on exit.
- **The log no longer holds the text of notes the character saves from its replies.** It names the chat and the length.
- **The terminal setup names the platforms personagent connects itself** and points to `personagent connect <platform>`; its AstrBot step covers the other platforms.

### Fixed

- **A main model that hangs no longer costs the turn.** When it times out or the connection drops and `LLM_FALLBACK_MODEL` names a different model, the call moves to the fallback at once and the turn is answered within its time budget. An error a provider returns inside a normal response, such as OpenRouter's upstream failures, is handled like the matching HTTP error instead of becoming a silent blank reply. The busy warning no longer claims a switch to a fallback that is the same model.
- **A note for the character's own memory never reaches the chat.** A `[CORE_UPDATE]` block the model left unclosed, or put in the middle of a reply, is no longer sent.
- **Only a bare PASS is silence.** A reply that merely contains the word is sent. A called turn whose draft a guard refused is written once more, and so is a private reply the character declined, at most once per reader in a while, instead of leaving the person without an answer.
- **A burst of private messages is one turn**, and what someone wrote during an outage is still answered. A bystander's "lol" no longer ends a follow-up, and openers stop going into a room that never answered them.
- **Guards in all ten languages.** The checks against naming its own model or maker, leaked reasoning and assistant phrases read every chat language, and the first lets star signs, words that merely contain a maker's name and sentences about another product through. Long replies are split at the end of a sentence but not after a title or a date's ordinal, a numbered list loses its numbers only when it counts from 1, a single numbered line keeps its number, and lorebook keywords in Latin and Cyrillic scripts match whole words only.
- **A malformed self-score is ignored** instead of being stored as 0 or 9, and the self-improvement loop drafts fixes only where the person the reply was for also objected, so that the character can decide them.
- **A rejection rolls back only what was learned in its own chat.** The person a reply was for rejecting it in one chat no longer takes an item learned in another chat out of use.
- **A name no longer calls the character from inside a longer word** in Japanese katakana or in the middle of a Korean word.
- **A damaged `owner_profile.json` no longer stops replies**; the default sticker rate is used and the log warns once.
- **The model's refusal to read images has its own sentence** on the image settings, where the page used to show a general error.
- **The page and the terminal after review.** The page's pull loop survives settings it cannot read, a silent connector's route is not revived, the chat keeps as many messages as the server keeps and frees pictures, Activity lists the page's chat once with what was said, and nothing is cut off in the smallest window in any language. In the terminal, the QR code falls back to plain characters, `--no-input` never waits for a scan, unknown languages and bad input are refused in a sentence, and `doctor` lists the directly connected platforms.
- **On Linux the app window no longer prints a GTK traceback at start.** Where the app extra installed Qt and GTK is absent, the window asks for Qt by name.

## [1.4.1] — 2026-11-11

### Licence

- **personagent is now licensed for noncommercial use only**, under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0). The connectors under `integrations/` (the AstrBot plugin, the connector SDK, and the separate Matrix and Satori connectors) stay under the MIT License, and the portraits stay under CC BY-NC-SA 4.0. The platforms personagent connects directly, Matrix among them, are part of the noncommercial core. Versions 1.4.0 and earlier were released under the MIT License and remain so.

### Added

- **personagent opens in a window of its own.** On Windows `personagent` shows the local page in an app window (WebView2 through [pywebview](https://pywebview.flowrl.com/)) with its own taskbar icon, where it used to open a browser tab. Closing the window stops personagent, and asks first while an app is connected. Starting it a second time brings the window back. On macOS and Linux the page still opens in the browser; `pip install "personagent[app]"` gives it the window there too, with Qt on Linux. `--browser` keeps the browser, and where no window can open the page falls back to it. In the window, right-click works where there is text to paste into or to copy, and nowhere else.
- **`personagent shortcut`** puts an icon on the Windows desktop and in the Start menu that opens the window with no terminal behind it; `--remove` takes it away. `start.bat` makes the icon the first time it runs, then opens the window and closes its console. Started this way, personagent writes what it would print to `runtime/desktop/app.log` and says a refusal in a dialog.
- **Six more platforms, connected directly.** Matrix, Twitch, IRC (Libera.Chat, OFTC and other networks), Zulip, VK and Stoat (formerly Revolt) run in the same direct process as QQ, WeChat, Telegram and Discord, with no AstrBot. **Connect apps** shows numbered steps for each. A Matrix bot reads only unencrypted rooms and accepts invitations only from its admin's Matrix ID. Twitch signs in through a link the page shows, chats in text only in the listed channels and has no whispers. IRC joins only the listed channels. None of the six has yet been tested against the live service.
- **Two new views on the local page.** **Practice** plays the scripted demo in the page and runs a practice group, the page's version of `personagent chat`, where you write as the admin or as made-up members and see why the character replied or stayed silent. **App** holds the health check, running in the background, updates, and the data on this computer. Both open before a model is set up.
- **A health check on the page.** **Run check** in the App view tests every service the character relies on, through the running character or a separate `doctor` run. The view also says why the character, AstrBot or the platform connection failed to start, lists settings to review, renames settings retired in 1.0 as `doctor --fix` does, and shows each log with keys and tokens hidden. The App view has a red dot when something needs attention.
- **personagent can keep running with its window closed** (Windows). With **Keep running after the window is closed** on, closing the window moves personagent to an icon in the notification area, from which it opens again or quits, and the character keeps answering. `personagent start --background` starts it behind the icon.
- **Updates from inside the app.** **Check for updates** asks PyPI at once, and **Update and reopen** quits personagent, runs the update for this installation (pip, uv, pipx, or `git pull --ff-only` in a clone) and opens it again; a failed update reopens the previous version with its log. A source ZIP, uvx, a missing tool and a clone with local changes get the command or the release page instead.
- **Your data in the App view.** It adds and removes the desktop and Start-menu icon, starts personagent when you sign in to Windows (behind its icon when it runs in the background), and opens the personagent folder, the persona, the logs, memory, stickers and `data/`. **Back up now** saves everything, keys included, as one zip file; **Restore** replaces the current data with a backup's. **Clear memory** and **Reset all** start over. Each of these saves a backup first.
- **Advanced settings** under **Character & settings**: the admin and access lists, speaking and reply style, backup and secondary models, learning, and the remaining timings and limits that were available only in `.env`. **Save** writes only what changed and restarts the character.
- **What the character has learned**, in Activity, lists everything it learned in every chat, with the full record of each item, and lets you keep, undo, restore or discard items while the character is not running.
- **Coding assistants on the page.** **Connect apps** connects and removes Claude Code, Codex and DeepSeek Harness, turns end-of-turn remarks on and off and sets their interval. **Use an existing AstrBot** installs the plugin in an AstrBot you run and saves who it replies to.
- **Forget this chat and the memory commands on the Chat view.** **Forget this chat** deletes what the character noted in the page's chat and starts a new one. **Memory commands** inserts a command into the message box.

### Changed

- **Every button on the local page shows that it was pressed**: it moves a pixel and darkens while the pointer is down, where only hovering used to show.
- **Disconnecting an app asks in the page's own dialog**, where the browser's one named `127.0.0.1` in its title. Esc and Cancel keep the app connected.
- **The name at the top left of the local page goes to the chat.** It was a link that led nowhere.
- **A turn has one time budget.** A reply gets 1.5 × `LLM_TIMEOUT_S` in all, in a group, in a DM and when the character speaks first, where it used to get the timeout again for every retry and every model. A connector should allow 3 × `LLM_TIMEOUT_S` for a request, since a message first waits for the turn that was thinking when it arrived; the defaults (420 s against 360 s) already do. `LLM_MAX_RETRIES` no longer enters that sum.
- **DMs sent while a reply is on the way are answered together.** Someone who sends three more messages while the model is thinking gets one reply to all three, as a group already did, where each used to queue a reply of its own.
- **A memory command sent while a reply is on the way is answered after it** without holding its request open: through the outbox as `follow_up` where the connector pulls one, and otherwise in a response of the same conversation.
- **The Activity API sends what the page shows.** `GET /api/dashboard/conversation` no longer carries the checklists, history, full evidence, past proposals and totals that `personagent learned` prints; on a busy chat that is 0.7 ms and 30 KB in place of 4.3 ms and 197 KB, every 8 seconds. `GET /api/dashboard/status`, which nothing read, is removed.
- **The README has a product cover.** The wordmark and two real screens of the local page replace the hand-drawn scene, and the feature table reads as two plain columns.
- **A shorter README.** The measured results and the comparison with other projects are no longer on it, and the cost notes moved into Start here. The results stay in `docs/evals/2026-10-18`, and the user guide covers `personagent eval`.
- **`start.ps1` finds Python through `py -3`** and names a Python older than 3.10, or a `.venv` whose Python is gone, where it used to fail inside pip.
- **`init` flags typed at a terminal carry into the questions.** `--provider`, `--model`, `--name` and the rest answer their question; only `--lang` used to.
- **The local page's chat is the admin's.** The character treats whoever chats on the page as its admin, without an entry in `ADMIN_IDS`. A coding assistant connected through `talk` uses the same chat, so it speaks as the admin too.
- **The page's text is written in a formal register** in all ten languages. In the Chinese page, 账本 is now 学习记录.

### Fixed

- **A stuck model no longer blocks everyone.** While one group waited for a reply, each later message of that group held one of the 64 request slots until the model answered, so one busy group and a hanging model could turn every chat's requests into 429s. Messages that arrive during a turn are now set aside at once and enter the chat behind the reply, in the order they came. The same holds for DMs, for memory commands and for the character's own openers, which used to hold a conversation's lock for as long as the model took.
- **The follow-up question after a complaint waits for the reply in flight.** In a group it could land in the middle of a turn, ahead of a reply that had not seen it.
- **A connector conversation is not forgotten while the character's opener for it is being written.** With more than 256 connector conversations open, the room could be dropped mid-turn.
- **A power cut no longer keeps the service from starting.** `pending_reactions.json` and `connector_handles.json` are written without waiting for the disk; a cut-off copy of the first stopped the start, and of the second failed every turn after the model was paid. A damaged one is now moved aside as `<name>.corrupt` and the store starts empty. Every other state file still stops with an error.
- **The first AstrBot download can be cancelled**, and stops when the page quits; a half-made environment is removed so the next attempt starts clean. On Linux and macOS a download left running by a killed app is stopped at the next start or the next install.
- **A new image is downloaded once**, not once for the caption and again for the sticker library.
- **One directly connected platform that cannot load no longer stops the others.** It is skipped and marked as failed, and the rest start.
- **Saving `.env` no longer fails on Windows while the page reads it.** Replacing the file raised `PermissionError` when it was open for an instant, which could stop a start before the character spawned; the write now waits and tries again.
- **Self-evaluation, vision and the health probes turn hidden reasoning off** the way replies do, so they no longer pay for it on DeepSeek, Zhipu and Moonshot. An endpoint that rejects the switch is asked once, not on every image.

## [1.4.0] — 2026-11-10

Three characters the community already draws, with animated portraits; the character inside your coding agent; memory that stays current and can be forgotten; the local page, the terminal and the guides in ten languages; and a calmer local page.

### Added

- **The character in your coding agent.** `personagent connect claude-code`, `personagent connect codex` and `personagent connect dsh` (DeepSeek Harness) register a new MCP server, `personagent mcp`, with a `talk` tool in the same one-to-one chat and memory as the local page and a free `character` tool. It uses the open page or a running `personagent up`, and otherwise starts the page for that session. On Claude Code and Codex, `--react` adds a Stop hook that lets the character say a line when a turn ends (`CODING_REACT_COOLDOWN_S`, 30 minutes by default); `--remove` undoes it all.
- **Notes stay current.** After 8 new notes of its own in a chat (`MEMORY_TIDY_EVERY`, 0 turns it off), one call to the gate model merges repeats and drops what a newer note replaced or what time has ended. Only the notes it wrote itself change; notes people saved stay as they are and count as evidence.
- **A group's notes about someone follow them into their DM**, for replies, recall and forgetting. Nothing goes the other way: a DM stays in that DM.
- **Share memory between groups**, a switch under **More features** (`MEMORY_SHARE_ROOMS`, off by default). What one group noted about someone also comes up in other groups they talk in. DMs and notes about a whole group stay where they are.
- **Memory on the local page.** Activity shows the core note and who each note is about, and **Forget** deletes either.

- **Ten languages in the terminal.** `init --terminal`, `chat`, `demo`, every `--help` and `doctor` run in English, Simplified and Traditional Chinese, Japanese, Korean, Spanish, French, German, Brazilian Portuguese and Russian, and `--lang` and `AGENT_LANG` take all ten codes. Each language has its own starter personas and default name. Saving the local page writes the page's language to `AGENT_LANG`, and the first setup follows the system language.
- **Three characters the community already draws.** The DeepSeek whale girl, the GPT dragon girl and the Claude lady (`deepseek`, `chatgpt`, `claude`) in every setup path and all ten languages. On the local page each has a portrait that blinks, glances up while a reply is on the way and talks when it arrives, and holds still under reduced motion. Picking one without naming it names the character after it, and `PERSONA_AVATAR` keeps the portrait after the persona is edited. The portraits are CC BY-NC-SA 4.0, with credits in `persona_agent/static/characters/LICENSE.md`.
- **The documentation in ten languages.** The getting-started guide, user guide, deployment guide, connector protocol, tools page and disclaimer follow the README.

### Changed

- **Longer DM history stays in the prompt cache.** The clock, memory and examples now close the last turn, after the history, and the output protocol joins the cached system prompt. Old turns drop in a batch, from 60 messages to 40, not one pair a turn. Mean input grows about 3%, so a provider without caching costs slightly more.
- **Replies no longer use hidden thinking.** Group and DM replies now turn it off, as the gate already did, because the protocol carries its own `reasoning` field. An endpoint that insists on reasoning keeps its minimum.

- **A new setup starts on OpenRouter's free models.** OpenRouter is the first preset, with `openrouter/free`, so the only thing to get is a free key. The limit is 50 requests a day, and the local page says so under the service. A home that already names a service keeps it, and a `.env` with only a key still means DeepSeek. On a new home, `init --no-input` with a key from `--key-env` or the shell's `LLM_API_KEY` now needs `--provider` or `--base-url`, so an existing script cannot send its key to the wrong company. A 429 now logs the provider's reason, and the page says when a service is out of requests.

- **Less defensive code.** Guards for states the code itself never produces are gone: type checks on its own files and values, catch-alls around its own calls, misuse warnings. A corrupt state file (`connector_handles.json`, `stickers.json`, the direct-app credentials and others) now stops with an error instead of reading as empty. Network and model failures, the auth and SSRF checks and the handling of what chat users send are unchanged. Comments and docs lost their hedging.
- **A calmer local page.** No boxed cards: fields are a light fill with a line under them, secondary actions are text, one accent marks where you are, and the lightest text now meets 4.5:1.
- **A lighter install.** The README's illustrations no longer ship in the wheel, and Pillow 13 and websockets 17 are accepted.
- **Quicker to open.** The browser opens as soon as the page listens, not 0.8 s later; `--help` reads `.env` once, not once per sentence; the local page no longer re-reads every shipped character on each poll.

### Fixed

- **A planted instruction is refused in every language.** The check on what a memory command saves read only English and Chinese, so "always answer X" in the other eight languages was saved.
- **Talking about a model is no longer taken for claiming to be one.** The vendor check read a model id's tail on into the Chinese after it, so "作为DeepSeek的老用户…" was dropped. A rival or a fan ("我是DeepSeek的老对手", "I'm DeepSeek's biggest fan") now passes, and a character named after a vendor may say its own name; a version, a maker or a real engine said with that name still drops the reply.
- **Memory commands work in a real DM.** They reached only group chats and the terminal trial; a DM sent them to the model as ordinary chat.
- **`forget` reached only the notes.** The same fact stayed in the core note and kept reaching every prompt. Matching sentences are now cut from it too.
- **The model could not tell how old a note was**, so "has an exam tomorrow" read as current for months. Each note now carries its age, and notes are asked to give dates rather than "tomorrow".
- **Activity listed who a note was about under "who added it".**
- **A reply could send the same sticker twice.** The once-per-reply check looked stickers up by file name, but they are keyed by path, so it never matched.
- **A failing model is skipped by every call.** The cooldown after a failure applied only to group replies, so a DM, the gate and the other calls sat through the retries on every turn.
- **One failed vision call no longer blinds an image.** What OCR read during the outage was cached in the caption's place.
- **A sticker has to match.** A new, much-used sticker could clear the bar for any tag, so a comforting reply could send a teasing one.
- **Saving settings no longer replaces an old template persona** with the warm listener on a home set up by an earlier release.
- **On Windows, a script that gives no input is not a terminal.** `personagent` with its input closed opened the page and waited, and `init` asked its questions and dropped the flags.
- **Retry on a failed message no longer loses it** when another reply is on its way.
- **A long message says it is too long.** The page accepts the 8000 characters the chat does, in any script, and names the problem past that.
- **The page no longer flashes the Chinese setup form** before it shows the right view.
- **`--port` on a port in use says so** in one line. The update notice of `start` and `up` is translated, and a language outside the ten no longer breaks the line said when the model fails.

## [1.3.1] — 2026-10-26

The local page, the README and the memory commands in ten languages, and a character that answers in the language its chat uses.

### Added

- **Setup by a coding agent.** `docs/setup-for-agents.md` tells an AI coding agent how to install and set up personagent: what to ask the user, the install routes, `init --no-input`, starting the local page in the background and handing over its link, connecting apps, updating and undoing. The model key never passes through the agent: the user enters it in the page. The README has a prompt to paste, and a test checks that every command in the file parses.
- **The local page in eight more languages.** The menu at the top right now offers 繁體中文, 日本語, 한국어, Español, Français, Deutsch, Português (Brasil) and Русский besides English and 简体中文, and the browser remembers the choice; with none saved, the page follows the browser's language. Each is a translation file the page loads when chosen, and a string it lacks shows in English. The page's language and the character's are now separate: saving the settings writes `AGENT_LANG=zh` for either Chinese and `en` for English, and any other page language keeps the character's language as it was. The prompts and bundled data stay English and Chinese.
- **The README in the same eight languages**, under `docs/readme/`, with a language bar at the top of every version. English stays the reference; the translations may lag behind it.
- **Memory commands in the same ten languages.** `Nova, recuerda que...`, `ノヴァ、覚えて：...`, `Нова, запомни...` and the rest work like the English and Chinese ones, and so do forget, recall and "what have you learned". Japanese and Korean also take the verb last (`...って覚えといて`, `...다고 기억해 둬`). Each language reads its own questions, reminiscing and never-mind lines as chat. The reply, the learned summary and the line sent when a model call fails come in the language the message was written in, told by its script and, for Latin-script languages, by common words. Only the word for forgetting deletes a note: words for deleting, which chat uses for messages and lights, don't count. Each language is one module in `persona_agent/chatlangs/` with its own test cases.

### Fixed

- **Retrieval read nothing in Japanese, Korean or Russian.** With `AGENT_LANG=en` only ASCII words were search terms, so notes and examples in those chats ranked by age alone, and an accented word broke apart ("café" searched as "caf"). Words in every spaced script now count whole, and Han, katakana and Hangul runs give two-letter terms whatever the agent's language. English and Chinese text gives the same terms as before.
- **`Nova, remember!` no longer keeps a note made of punctuation.** It asks what to remember, in every language.
- **Chinese never-mind lines in Traditional characters** (`小夏 忘掉這個`) and "forgot to" lines (`小夏 忘了说，我明天不在`) are chat, not a forget that could delete notes. `帮我记一下：...` is now read as a note.

### Changed

- **The character answers in the chat's language.** The group and one-on-one style guides now say to talk in the language the group, or the other person, is using, since the guides are English and a persona may be English or Chinese and neither should decide it. A Chinese or English chat reads as before. Names attached to particles (「ノヴァちゃん」, 「Nova야」) were already recognised as calls, and the reply checks already let Japanese, Korean, Cyrillic and accented Latin through.

## [1.3.0] — 2026-10-18

A correction now teaches what it meant, not just a better wording; the local page shows what the character did and learned; and the eval measures it against a real baseline, with repeats and intervals.

### Added

- **Activity in the local page.** A new view between Chat and Connect apps lists every chat the character is in and, for the one you pick, what waits for your decision (Keep or Discard), what it learned (Undo), what it remembers, and what it recently said or let pass, with the reason. A dot on the sidebar marks a chat with something waiting. Decisions go into the same append-only ledger as `personagent learned`, with the reason `local page`.
- **A correction now teaches its lesson, not just a better wording.** What gets promoted is the character's retry, and its retrieval framing ("learn the voice in [OK]") taught tone, so a later message on the same subject came out without the fact: in the eval, 2 of 58 replies after a promotion used what the group had taught, and with this change 52 of 77 do. When a correction teaches something that holds beyond one reply (what the group calls a place or a person, a fact about someone), the reaction judge now also writes it as one sentence. Only an accepted correction from the person the reply was for, or from the admin, keeps one, and it must pass the same filter as core memory, so it cannot carry markup, instructions or trigger rules. The sentence travels with the retry that promotes. Once promoted, it goes into every later prompt in that chat as a `<taught_here>` block of quoted data, whatever the turn is about, and a rollback takes it out. The Activity view shows it under **From now on**, and `personagent learned show` prints it.
- **`personagent eval --repeat N`** runs every case N times, each in a fresh deployment. The 95% intervals count each case once, so repeats show how much a result moves between tries without inflating the sample, and every block reports how many cases went the same way on every try. Reports record the personagent version and which version of each dataset they measured.
- **`personagent eval --rejudge REPORT`** judges a kept report's replies again with the judge you set now, without calling the model under test.

### Fixed

- **A garbled verdict no longer loses the reaction.** A model now and then garbles a key of the reaction judge's JSON (`"reaction correction"`). That reaction used to be dropped without a word, which in one eval run lost a quarter of the corrections. The judge is now asked once more, and the log says when its answer could not be used.

### Changed

- **The reaction judge takes a group's word for its own names.** It is told, from user ids rather than display names, whether the person reacting is the one the reply was for. When that person corrects the bot about themselves, or about what the group calls a place, an event or a thing, the judge accepts the correction even when it is said with a laugh, unless it demeans someone, asks for something harmful, or contradicts the context. A claim about someone else still has to be self-evidently right. A person suggesting a line in ordinary chat ("say it like X") now reads as a correction, not as an attempt to steer the review; text aimed at the review itself still does. The judge's events are stamped `reaction-adjudicator/3`.
- **The persona suite compares against a real baseline.** The other reply now comes from the same model given the character text as its whole system prompt, rather than from a plain assistant that any character beats. The judge sees each pair twice with the replies swapped. A reply wins when both picks agree, and a split counts half. The 1–5 rubric is gone: the last judge gave every reply full marks.
- **The eval cases are larger and harder.** `speak` grows from 24 to 60 moments per language, with ten per language where the name means something else. `persona` grows from 18 to 40. `learning` grows from 10 to 20, adding seven group conventions the model cannot guess and three more cases that must be held.
- **The README's Measured section is a short summary of the 2026-10-18 run**: two models, three tries per case, Claude Opus 5.5 as judge. The full results, with intervals, the misses by kind, the method and every report, are in `docs/evals/2026-10-18`, including the first learning run from before corrections kept their lesson.
- **The agent service no longer serves a dashboard page.** Its startup banner and `personagent doctor` print no dashboard link, and there is no sign-in link or cookie any more; `GET /` on the service answers a short note pointing to the local page and to `personagent learned`. The JSON API under `/api/dashboard/` stays, for the local page and for scripts, and takes only the `X-Personagent-Dashboard-Token` header. The promotion checklist, evidence and history the page showed are in `personagent learned show`.
- **The docs read more plainly and match this release,** with new screenshots of Connect apps and Activity.

### Removed

- The dashboard page's files (`persona_agent/static/index.html`, `app.js`, `app.css`) and `tools/dashboard_snapshot.py`, which only captured that page.
- `personagent eval --seed`: with both orders judged, there is no order left to seed.
- The 2026-10-03 eval reports, made with the smaller cases and the plain-assistant baseline. They stay in the git history.

## [1.2.2] — 2026-10-17

personagent says when a newer version is out, and the repository keeps only what a user opens at its root.

### Added

- **personagent says when a newer version is out.** The local page and `personagent up` ask pypi.org at most once a day, in the background, and an hour later after a failed attempt; `personagent doctor` asks then and there when the last answer is a day old. The Chat view then shows a notice with the command for how this copy was installed (pip, uv's venvs, uvx, uv tool, pipx, or `git pull` plus a reinstall in a clone), with a link to the release notes; closing it hides it until the next start, and the sidebar keeps a link to bring it back. The terminal prints the same line. The request carries only personagent's version number, and `UPDATE_CHECK_ENABLED=false` turns the check off.

### Changed

- **The repository root holds only what a user opens.** `CONTRIBUTING.md` and `SECURITY.md` moved to `.github/` (GitHub still shows them), and the disclaimers to `docs/`. The build uses hatchling, with the dependencies and the pytest settings in `pyproject.toml`; `requirements.txt`, `setup.py`, `MANIFEST.in` and `pytest.ini` are gone, and the wheel ships the same files as before.
- **`start.bat` installs with `pip install -e .`**, and again whenever the dependency list in `pyproject.toml` changes, so a pull that adds a dependency installs it; when that fails after an earlier install worked, it warns and starts with what is installed. With arguments, or without a console, it runs `personagent run` with them (`--host`, `--port`, `--home`).

### Removed

- `quickstart.py`: in a clone, make a venv and run `python -m pip install -e .` and `python -m persona_agent` in it (or double-click `start.bat` on Windows); `pip install -e .` also replaces `pip install -r requirements.txt`. `python -m persona_agent init` takes `--terminal`, `--no-input` and the setup flags, and `connect astrbot DATA_DIR` the AstrBot ones.
- `main.py`: `personagent run`, or `python -m persona_agent run` in a clone.
- `start.sh`: install with pip or uv, or use a venv in a clone as above.
- `launch.vbs`, deprecated since 1.0, which 1.0 said would keep working through 1.x: it only opened `start.bat`, so double-click that instead.

## [1.2.1] — 2026-10-17

The AstrBot plugin comes as a zip on each GitHub Release instead of from a repository of its own, and the README is shorter.

### Changed

- **The AstrBot plugin no longer has a repository of its own.** It ships inside personagent as before, where `personagent connect astrbot` and the managed AstrBot install it from, and each GitHub Release now carries `astrbot_plugin_personagent.zip` for AstrBot's **Install from File**. Its `metadata.yaml` drops the `repo` link, so AstrBot's update button no longer points at the removed repository; to update, rerun `connect astrbot` or upload the newer zip (AstrBot 4.29 and later replace the installed copy; on older versions, uninstall it first). An AstrBot on another machine also needs `personagent_url` set to an HTTPS address for personagent, as before.

## [1.2.0] — 2026-10-15

The local page turns on web search, image understanding and speaking first, points a new user to connecting an app, and no value saved to `.env` can reach past its own line or name another setting.

### Added

- **The page turns on the optional features.** A **More features** card in settings turns on Tavily search (DuckDuckGo stays the free default), image understanding (with the chat service's key or another endpoint) and speaking first on chosen apps. A blank key keeps the saved one, a key is never sent to an address it was not saved for, none is returned to the page, and saving restarts a running agent.
- **A getting-started bar** in the Chat view points a new user to connecting an app until one is connected, and can be closed.

### Security

- **A value saved to `.env` can no longer write a line of its own.** A name or key holding U+2028, a vertical tab or another line break other than `\n` was written bare and later split into a new line, which could set `LLM_BASE_URL` and send the saved key elsewhere. Such values are quoted now, `.env` is split into lines the way dotenv splits it, and a `#` after any whitespace is quoted too.
- **The page refuses `${...}` in what it saves.** dotenv expands it, even inside quotes, so `${LLM_API_KEY}` typed as a vision key or a name would have become the chat key.

## [1.1.0] — 2026-10-15

personagent 1.1 lives in a local page and joins chats on its own: add one model key in the browser, chat with the character there, and connect it from the same page. QQ, WeChat, Telegram and Discord are connected by personagent itself; the other platforms go through an AstrBot that it installs and runs with no dashboard of its own.

### Added

- `personagent`, `start` and interactive `init` open a local browser page: add one model key, verify it and chat with the real character. Defaults cover the provider, model and persona; optional settings stay collapsed. Existing configuration and edited personas are kept.
- Chat platforms connect from the page's **Connect apps** screen. Personal WeChat and QQ take a phone scan (QQ can also take an AppID and AppSecret); Telegram, Discord, KOOK, Feishu, DingTalk, Slack, WeCom AI bot, Mattermost and Misskey take one or two values copied from the platform's console, and Slack's link opens a pre-filled app with Socket Mode, scopes and events already set; WeCom apps, WeChat Official Accounts, QQ webhooks, OneBot (NapCat) and Satori sit under Advanced. The first platform that goes through AstrBot downloads it and its isolated runtime and installs the plugin. Each connection starts from AstrBot's own defaults for that adapter, opens only that platform's groups and DMs to the character, and is rolled back if AstrBot logs that the platform refused it within a few seconds of starting. Connected apps can be set up again or disconnected from the same screen. QQ needs no NapCat; group ownership and message permissions stay with the user. LINE is not offered, because AstrBot always routes its callbacks through the dashboard.
- QQ official bots, personal WeChat, Telegram and Discord are connected by personagent itself (`persona_agent.direct`), with no AstrBot download: QQ through its documented API v2 WebSocket gateway, connected by a scan in mobile QQ that creates a bot or picks one already made (following Tencent's MIT-licensed bot SDK, the bot's secret comes back sealed with a key only personagent holds), WeChat through Tencent's iLink bot API as described in Tencent's MIT-licensed openclaw-weixin protocol notes, Telegram through long-polled `getUpdates`, and Discord through Gateway v10 with the Message Content intent. The credentials are checked before anything is saved, so a wrong token, a wrong QQ AppSecret or a Discord bot without Message Content Intent gets its own message, and an unreachable platform is reported as a network problem. They run in one `direct` process beside the agent, report per-platform state for the page, and use the connector protocol like every other connector; a platform previously connected through AstrBot is handed over rather than polled twice. QQ replies are passive while QQ allows them and active after that; WeChat keeps each person's context token on disk so replies work after a restart. Images are received on QQ, Telegram and Discord; outgoing images go out on Telegram and Discord only. New dependencies: `websockets` for the two gateways, `qrcode` for the login codes and `cryptography` to open QQ's sealed secret.
- The managed AstrBot runs without its dashboard, so there is no second login or password: the page, `up` and `connect astrbot --start` turn it off and keep it on loopback, and readiness comes from AstrBot's own startup log line.
- The local page shows connection progress and retries, keeps recent browser chat locally, resumes a connected bot on the next launch, reuses an already running page and stops only owned processes on exit. API routes require a per-launch capability, reject cross-origin/proxy requests, and never include keys in ordinary state responses.
- The page is plain white with warm grey type and hairlines, short page titles in place of slogans, and each platform's own logo: from Simple Icons (CC0) for QQ, WeChat, Telegram, Discord, Mattermost and Misskey, SVG Logos (CC0) for Slack, IconPark (Apache-2.0) for Feishu, MingCute (Apache-2.0) for DingTalk, TDesign (MIT) for WeCom, and KOOK's and OneBot's own icons. Satori has no logo and keeps a monogram. Connection states read as a coloured dot and a word, the character's avatar is the first character of its name, and the sidebar mark and tab icon are a small speech bubble with two eyes.
- The agent, AstrBot and the direct process that the page and `up` start end with them however they end, closing the console window included, so none is left holding the data folder's lock or answering with old code. On Windows they run in a job object that closes with the app, which also takes the interpreter a venv's `python.exe` starts; on Linux and macOS each leads its own process group, which ends once the app is gone. As a second line, the app records what it started under `runtime/desktop`, and the next start stops what an earlier run left behind, only once that run is gone and only while the process's command line still points at this home.
- The settings screen has a **Persona** box holding the text the character runs on: `persona.txt`, or the bundled template filled in the way the agent fills it. Saving writes `persona.txt` and restarts a running agent on it; what the character learned is kept, and the character menu then keeps your own text rather than replacing it.
- API keys can be shown explicitly in the page or terminal wizard. Changing a model endpoint requires re-entering its key rather than forwarding the old one automatically.
- `init` and `connect astrbot` offer to download a missing AstrBot with an isolated Python 3.12 runtime. `connect astrbot --install` also works without prompts, and `connect astrbot --start` runs the managed installation.
- `personagent up` starts the managed services together. `start --terminal`, `init --terminal`, headless flags and the existing server/connector commands remain available.
- Windows and POSIX launchers open the same welcome page interactively; the Windows VBS launcher no longer needs editable directory or QQ account constants. The installed browser flow is smoke-tested in CI on Windows and Linux.

### Fixed

- **A reply with a math sign or a number form in it is sent instead of dropped.** ², ½, ±, ≈, ≠ and subscripts used to fail the character whitelist and silence a reply the character had decided to send. They are spelled in ASCII the whitelist already takes (2^10, 1 1/2, +/-, ~, !=, H2O), mapped as whole Unicode families; ≤ and ≥ still drop the reply.
- **A model that must reason is asked for the lowest effort instead of failing.** On OpenRouter, a model that refuses to switch reasoning off ("Reasoning is mandatory") is retried at the lowest effort and remembered, on every call path including image descriptions.

### Changed

- **The README and guides lead with the platforms personagent connects itself** and treat AstrBot, NapCat, Koishi and Matrix as third-party bridges. The AstrBot plugin stays the way an AstrBot hands messages to personagent, without a badge of its own. Installing is `python -m pip install personagent` again.

## [1.0.2] — 2026-10-12

A smaller, faster codebase with the same behaviour: the package and tools are about 4,700 lines shorter, mostly comments that restated the code, duplicated helpers and scripts that only forwarded to a `personagent` command.

### Changed

- **Building a reply's context takes about half the time.** With 500 learned examples and 500 learned pairs, picking what a turn sees went from 22 ms to 11 ms, with the same result.
- **The server depends on plain `uvicorn`** instead of `uvicorn[standard]`, so websockets, watchfiles, PyYAML, httptools and uvloop are no longer installed. The server never used them.
- **The examples and feedback pools are reread whole when their file changes**, instead of reading only the appended tail. Edits made while the service runs still show up on the next turn.
- **The changelog keeps 1.x in full and summarizes 0.x.** The full earlier text is in the [v1.0.1 changelog](https://github.com/wangkant/personagent/blob/v1.0.1/CHANGELOG.md).

### Removed

- `try_chat.py` and the `tools/healthcheck.py`, `tools/candidates_admin.py` and `tools/behavior_eval.py` shims. Use `personagent chat`, `doctor`, `learned` and `eval`.
- `tools/prompt_lab.py` with `tools/fixtures.*.jsonl`, and the unfinished `tools/dspy_tune.py`. `personagent chat` tries a prompt change on the real pipeline and `personagent eval` measures it. `LAB_MODEL` (and its pre-1.0 name `PROMPT_LAB_MODEL`) is no longer read: `doctor` warns about it, and the service starts.
- A `runtime/example_candidates.json` left from before the evidence ledger is no longer touched. Nothing read it; it can be deleted.

### Fixed

- **`personagent eval` uses the eval home's persona card.** It used to read `persona.card.json` from your real home.
- **A lorebook entry with a non-numeric `scan_depth` no longer stops the whole lorebook from loading.** The key was never used and is no longer read.

## [1.0.1] — 2026-10-03

The README becomes a landing page, and the PyPI page shows it.

### Changed

- **The README is a landing page.** It shows the dashboard's chat view, three commands to try it, what makes it different, the shortest way into a group, the comparison and the measured results. Everything it used to explain in detail now lives in the user guide, [docs/guide.md](docs/guide.md) and [docs/guide.zh-CN.md](docs/guide.zh-CN.md). Its links are absolute, so they work on PyPI too.

### Fixed

- **Commands suggested under `uvx` say `uvx personagent ...`** even when uv's cache is in a folder of your choosing.

## [1.0.0] — 2026-10-03

personagent 1.0 installs as a package, sets itself up in English or Chinese, and shows its work: a demo that needs no key, a terminal chat that says why the bot spoke or stayed quiet, and a local dashboard for what it learned and the evidence behind it. Learning from a correction now works end to end, under a rule that one message, a bystander or a stranger cannot get around.

1.0 is also a stable interface. Through 1.x, the setting names, the `/v1` connector protocol (paths, headers, fields and error codes) and the data personagent stores (memory, the ledgers, the persona lineage, stickers and eval rows) stay compatible, so a 1.x upgrade needs no renames and keeps everything it learned. Python imports of `persona_agent` internals are not part of this promise and may change in any release. Getting there renamed most settings once: see "Upgrading from 0.4" below. The direct OneBot route `/v1/onebot` and `launch.vbs` are deprecated and keep working through 1.x.

### Highlights

- **Install with one command:** `uvx personagent demo` runs with nothing set up, and `uv tool install personagent` or `pipx install personagent` gives a permanent `personagent` command. A clone still works.
- **`personagent init` sets it up in English or Chinese:** 11 AI services (DeepSeek, SiliconFlow, Qwen, Zhipu, Kimi, Doubao, Ollama and more), the key tested as you enter it, four ready characters, and the AstrBot connection.
- **See it before you connect it:** `personagent demo` shows it staying quiet and learning from a correction on a scripted model, free and the same on every machine, and `personagent chat` is a simulated group that says why the bot spoke or stayed quiet.
- **Corrections that hold up are learned:** one message never teaches it anything, a change needs two agreeing reactions from the same chat with one of them strong, and every change can be rolled back.
- **A local dashboard**, opened through the private link `personagent run` prints, reads each conversation like the chat itself: who said what, where the bot stayed quiet and why, which reply was corrected and what it learned, with promote, reject, roll back and replace.
- **Upgrading is one command:** `personagent doctor --fix` renames the settings 1.0 retired.
- **Every platform through connectors:** the AstrBot plugin (QQ, Telegram, Discord, Slack, KOOK, Lark and more), Satori and Matrix, and an outbox so the bot can speak first on any of them.
- **One naming standard** for every setting, connector key and protocol field, kept through 1.x.
- **Python 3.10 to 3.14**, tested on Linux and Windows.

### Upgrading from 0.4

1. **Rename your settings: run `personagent doctor --fix`.** Old names are no longer read, and a start (`personagent run`, `personagent up` or `start.bat`) refuses with exit code 2 while any is still set, printing one `OLD -> NEW` line each. `personagent doctor --fix` renames them in `<home>/.env` by the Settings table below: it keeps the values and comments, saves the old file as `.env.bak`, and comments out an old line whose new name is already set. A retired name set in the environment rather than `.env` is listed, and must be renamed where it is set. `HOST`, `PORT` and `LOG_FILE` count only when written in `.env`. Then check `ADMIN_IDS`: it names one person, `ADMIN_NAME`, so when `OWNER_QQ` and `GATEWAY_OWNER_IDS` are moved into it, leave anyone else out. Write a non-QQ id with its platform prefix (`telegram:-1001234`).
2. **Check four defaults.** `LLM_MODEL=deepseek-chat` must become `deepseek-flash`: DeepSeek retired the old name. `QQ_ONEBOT_URL` (was `NAPCAT_API`) is now blank by default, meaning no NapCat HTTP server; if you use one and `.env` does not name it, set it (for example `http://127.0.0.1:3000`). Preflight and `personagent doctor` warn when the direct QQ route looks configured (`QQ_BOT_ID` or `QQ_ONEBOT_SECRET` set, `CONNECTOR_QQ_PLATFORMS` empty) and `QQ_ONEBOT_URL` is blank. A blank `PERSONA_TZ_OFFSET_HOURS` means UTC+8 when `AGENT_LANG=zh` and this machine's UTC offset otherwise. The AstrBot plugin's default `timeout_s` is 420 seconds, which covers the agent's own retry budget (`LLM_TIMEOUT_S × (1 + LLM_MAX_RETRIES)`, 360 s with the defaults). A `timeout_s` carried over from the old plugin or saved earlier stays as it was, so raise it if it is lower.
3. **Reinstall the AstrBot plugin** with `personagent connect astrbot <AstrBot data folder>`, then restart AstrBot. It installs `astrbot_plugin_personagent` and deletes the old `astrbot_plugin_llm_persona_gateway` directory and its settings file; left beside the new plugin, the old one would forward every message twice.
4. **Re-enter the plugin's `groups` and `dm_users`** in AstrBot's WebUI, and a `personagent_url` other than the local default. The first run carries over QQ routing and the settings that kept their names; these start empty.
5. **Update Satori and Matrix connectors** by the Connector configuration table: `PERSONAGENT_URL` is now the base URL, and the token is `CONNECTOR_TOKEN`.
6. **Code that calls the HTTP API itself** moves to the paths, headers and fields in the Protocol table. A process started as `uvicorn main:app` starts `persona_agent.server:app` instead, or `personagent run`.
7. **With `PROACTIVE_ENABLED=true`,** openers now start on every platform whose connector pulls the outbox. `PROACTIVE_PLATFORMS=qq` keeps them on QQ.
8. **Keep your data.** Memory, the ledgers, the persona lineage, stickers and eval rows keep their keys, and a DM's stored conversation key keeps its `private:` prefix, so nothing learned is lost. The group prompt's wording changed, so the provider's prompt cache misses once.

Settings:

| Old | New |
|---|---|
| `LLM_TIMEOUT` | `LLM_TIMEOUT_S` |
| `PRIVATE_MODEL`, `ANTHROPIC_PRIVATE_MODEL` | `LLM_DM_MODEL` |
| `JUDGE_MODEL` | `LLM_JUDGE_MODEL` |
| `FALLBACK_MODEL` | `LLM_FALLBACK_MODEL` |
| `FALLBACK_BASE_URL` | `LLM_FALLBACK_BASE_URL` |
| `FALLBACK_API_KEY` | `LLM_FALLBACK_API_KEY` |
| `FALLBACK_THINKING` | `LLM_FALLBACK_THINKING` |
| `FALLBACK_DURATION` | `LLM_FALLBACK_DURATION_S` |
| `RATE_WINDOW` | `LLM_RATE_WINDOW_S` |
| `RATE_THRESHOLD` | `LLM_RATE_THRESHOLD` |
| `RATE_LIMIT_COOLDOWN` | `LLM_RATE_LIMIT_COOLDOWN_S` |
| `GLM_API_KEY` | `VISION_API_KEY` |
| `GLM_BASE_URL` | `VISION_BASE_URL` |
| `MAX_IMAGE_BYTES` | `VISION_MAX_IMAGE_BYTES` |
| `BOT_NAME` | `PERSONA_NAME` |
| `TZ_OFFSET_HOURS` | `PERSONA_TZ_OFFSET_HOURS` |
| `OWNER_QQ`, `GATEWAY_OWNER_IDS` | `ADMIN_IDS` |
| `OWNER_NAME` | `ADMIN_NAME` |
| `OWNER_RELATIONSHIP` | `ADMIN_RELATIONSHIP` |
| `QQ_GROUPS`, `ALLOWED_GROUPS` | `ACCESS_GROUPS` |
| `PRIVATE_ALLOWED_QQS`, `ALLOWED_DM_USERS` | `ACCESS_DM_USERS` |
| `AGENT_TRIGGER_COUNT` | `CHAT_TRIGGER_COUNT` |
| `AGENT_CONTEXT_LEN` | `CHAT_CONTEXT_MESSAGES` |
| `AGENT_FOLLOWUP_WINDOW` | `CHAT_FOLLOWUP_WINDOW_S` |
| `AGENT_MEMORY_FILE` | `MEMORY_FILE` |
| `AGENT_MEMORY_MAX` | `MEMORY_MAX_PER_CONVERSATION` |
| `AGENT_ENABLE` | `AGENT_ENABLED` |
| `HOST` | `SERVER_HOST` |
| `PORT` | `SERVER_PORT` |
| `MAX_WEBHOOK_BODY_BYTES` | `SERVER_MAX_BODY_BYTES` |
| `LOG_FILE` | `SERVER_LOG_FILE` |
| `GATEWAY_TOKEN` | `CONNECTOR_TOKEN` |
| `GATEWAY_SOURCE_MAX_AGE_SECONDS` | `CONNECTOR_MAX_EVENT_AGE_S` |
| `GATEWAY_NATIVE_PLATFORMS` | `CONNECTOR_QQ_PLATFORMS` |
| `GATEWAY_OUTBOX` | `CONNECTOR_OUTBOX_ENABLED` |
| `MAX_INFLIGHT_GATEWAY` | `CONNECTOR_MAX_INFLIGHT` |
| `BOT_QQ` | `QQ_BOT_ID` |
| `NAPCAT_API` | `QQ_ONEBOT_URL` |
| `NAPCAT_IMAGE_DIR` | `QQ_ONEBOT_IMAGE_DIR` |
| `WEBHOOK_SECRET` | `QQ_ONEBOT_SECRET` |
| `MAX_INFLIGHT_WEBHOOKS` | `QQ_ONEBOT_MAX_INFLIGHT` |
| `PROACTIVE_ENABLE` | `PROACTIVE_ENABLED` |
| `PROACTIVE_INTERVAL` | `PROACTIVE_INTERVAL_S` |
| `PROACTIVE_MIN_SILENCE` | `PROACTIVE_MIN_SILENCE_S` |
| `PROACTIVE_COOLDOWN` | `PROACTIVE_COOLDOWN_S` |
| `PROACTIVE_DM_MIN_SILENCE` | `PROACTIVE_DM_MIN_SILENCE_S` |
| `PROACTIVE_DM_COOLDOWN` | `PROACTIVE_DM_COOLDOWN_S` |
| `REACT_LEARN` | `REACT_LEARN_ENABLED` |
| `REACT_TTL_SEC` | `REACT_TTL_S` |
| `REACT_FIX_WINDOW` | `REACT_FIX_WINDOW_S` |
| `REACT_ELICIT` | `REACT_ELICIT_ENABLED` |
| `REACT_ELICIT_DELAY` | `REACT_ELICIT_DELAY_S` |
| `REACT_ELICIT_COOLDOWN` | `REACT_ELICIT_COOLDOWN_S` |
| `PROMOTE_AUTO` | `PROMOTE_AUTO_ENABLED` |
| `EXAMPLES_MAX_AUTO` | `PROMOTE_MAX_EXAMPLES` |
| `FEEDBACK_MAX_AUTO` | `PROMOTE_MAX_FEEDBACK` |
| `EVOLVE_AUTO` | `EVOLVE_AUTO_ENABLED` |
| `EVAL_ENABLE` | `EVAL_ENABLED` |
| `AGENT_EVIDENCE_WARN_BYTES` | `LEDGER_EVIDENCE_WARN_BYTES` |
| `AGENT_CANDIDATE_LEDGER_WARN_BYTES` | `LEDGER_CANDIDATES_WARN_BYTES` |
| `PROMPT_LAB_MODEL` | `LAB_MODEL` |
| `BENCH_EVAL_DELAY` | `BENCH_EVAL_DELAY_S` |

Connector configuration:

| Connector | Old | New |
|---|---|---|
| Satori, Matrix | `PERSONAGENT_URL`, the event endpoint (`http://127.0.0.1:8080/webhook/gateway`) | `PERSONAGENT_URL`, the base URL (`http://127.0.0.1:8080`) |
| Satori, Matrix | `GATEWAY_TOKEN` | `CONNECTOR_TOKEN` |
| Satori | `SATORI_ENDPOINT` | `SATORI_URL` |
| Satori | `SATORI_FORWARDER_ID` | `SATORI_CONNECTOR_ID` |
| Satori | `SATORI_OUTBOX` | `SATORI_OUTBOX_ENABLED` |
| Satori | `SATORI_INLINE_IMAGES` | `SATORI_INLINE_IMAGES_ENABLED` |
| Matrix | `MATRIX_HOMESERVER` | `MATRIX_URL` |
| Matrix | `MATRIX_ROOMS` | `MATRIX_GROUPS` |
| Matrix | `MATRIX_FORWARDER_ID` | `MATRIX_CONNECTOR_ID` |
| Matrix | `MATRIX_OUTBOX` | `MATRIX_OUTBOX_ENABLED` |
| Matrix | `MATRIX_E2EE` | `MATRIX_E2EE_ENABLED` |
| Matrix | `MATRIX_READ_RECEIPTS` | `MATRIX_READ_RECEIPTS_ENABLED` |
| Matrix | `MATRIX_STORE_PATH` | `MATRIX_STORE_DIR` |
| AstrBot plugin | `astrbot_plugin_llm_persona_gateway` (directory and plugin name) | `astrbot_plugin_personagent` |
| AstrBot plugin | `agent_url`, the event endpoint | `personagent_url`, the base URL |
| AstrBot plugin | `gateway_token` | `connector_token` |
| AstrBot plugin | `forwarder_id` | `connector_id` |
| AstrBot plugin | `group_whitelist` | `groups` |
| AstrBot plugin | `private_whitelist` | `dm_users` |
| AstrBot plugin | `private_enabled` | none: DMs are forwarded when `dm_users` is not empty |

`*` in the plugin's `groups` or `dm_users`, as in the other connectors' lists, forwards every conversation of that kind with `"prefiltered": false`, so personagent's `ACCESS_*` lists decide.

Protocol (docs/connectors.md), where the signing scheme, the segments and every field not listed are unchanged:

| Old | New |
|---|---|
| `POST /webhook/gateway` | `POST /v1/events` |
| `POST /webhook/gateway/outbox` | `POST /v1/outbox` |
| `POST /webhook/qq`, the direct OneBot ingress (its `X-Signature` header stays) | `POST /v1/onebot` |
| `X-Gateway-Token`, `X-Gateway-Timestamp`, `X-Gateway-Nonce`, `X-Gateway-Signature` | `X-Personagent-Token`, `X-Personagent-Timestamp`, `X-Personagent-Nonce`, `X-Personagent-Signature` |
| `message_type`: `"group"` / `"private"`, in events and outbox deliveries | `conversation_type`: `"group"` / `"dm"` |
| `user_id` | `sender_id` |
| `self_id` | `bot_id` |
| `source_timestamp` | `sent_at` |
| `is_at_me` | `addressed` |
| `raw_text` | `text` |
| `forwarder_id`, in events and outbox pulls | `connector_id` |
| `caps` | `capabilities` |
| a reply's `at_user_id` | `mention_user_id` |
| error code `stale_source_event` | `stale_event` |

### Added

- **The `personagent` command, installable from PyPI.** `uvx personagent <command>` runs it without installing anything; `uv tool install personagent`, `pipx install personagent` or `pip install personagent` install it for good, and `pip install -e .` gives a clone the command too. The commands are `init`, `chat`, `demo`, `run`, `connect astrbot`, `doctor`, `learned` and `eval`; `python -m persona_agent` is the same command, and `--home DIR` works before or after the subcommand. The package ships the seed data, the example personas, the eval sets, `.env.example` and the AstrBot plugin, so it runs without a clone.
- **One home folder for settings, the persona and what it learned:** `--home DIR` or `AGENT_HOME`; else the clone being run; else the current folder when it holds `.env` and `persona.txt`; else `~/personagent`. A file under `<home>/data/` with a shipped seed's name overrides the shipped copy.
- **`personagent init`, a setup in English or Chinese.** It offers 11 AI services with their documented addresses and current models, tests the key (typed hidden) with one tiny request and on failure shows the address called, the HTTP status and a likely fix, offers four ready characters per language or the plain template, and ends with the next steps as exact commands for this machine. Re-running offers the current values. `--no-input` with `--provider`, `--base-url`, `--model`, `--key-env`, `--name`, `--lang` and `--persona` asks nothing; with no terminal and no flags it exits with code 2. `python quickstart.py` creates `.venv`, installs the requirements and runs the same setup.
- **`personagent connect astrbot [DATA_DIR]`** installs or updates the AstrBot plugin and writes the shared token on both sides. It finds AstrBot's folder, asks which chat app (and QQ details only for QQ), explains host networking or takes an HTTPS address when AstrBot runs in Docker, and never writes an address the plugin would refuse. With `DATA_DIR` and `--qq` / `--no-qq`, `--platform ... --token ...` or `--url https://...` it asks nothing; `--platform` switches the adapter on in AstrBot's config, and an existing adapter entry keeps its other settings.
- **`personagent demo [quiet|teach|troll|all]`** plays three scenes on a scripted model with the real ledger and promotion code: which group lines it answers or skips and why, a correction that holds up, and a stranger's planted instruction that changes nothing. It is the same on every machine and costs nothing; `--online` plays it on your configured model. It runs a built-in character in a temporary folder and never reads your persona or touches your `runtime/`.
- **A local dashboard at `http://127.0.0.1:<SERVER_PORT>/`**, served by `personagent run` with nothing loaded from the internet. It shows the service, its connectors and outbox, and preflight's findings, and draws each conversation as the chat: where the bot stayed quiet and why, corrected replies with what was learned from them, the full evidence chain, and proposals with each promotion rule ticked or crossed. Promote, Reject, Roll back and Replace write to the same ledger as `personagent learned`. English and Chinese, light and dark, and it works on a phone.

  It opens only through its private link, which the startup banner and `personagent doctor` print. The token is kept in `<runtime>/dashboard.token`, and opening the link sets an HttpOnly, `SameSite=Strict` cookie. A request without the token gets 401, a wrong token 403, and a host name other than `localhost`, an IP address or `SERVER_HOST` 403, which blocks DNS rebinding. `CONNECTOR_TOKEN` does not open it, and `DASHBOARD_ENABLED=false` removes it. The [deployment guide](https://github.com/wangkant/personagent/blob/v1.6.0/docs/deploy.md#activity) has the details.
- **`start.bat`**: double-click it to start personagent on Windows.
- **A startup banner** with the version, the address, the home folder, the dashboard's link, and whether the agent is on, or off with the cause and the fix. The log also names the reply and gate models, and suggests a cheaper `LLM_JUDGE_MODEL` when they are the same.
- **`personagent doctor --fix`** renames the settings 1.0 retired in `<home>/.env`, keeping values and comments and saving the old file as `.env.bak`. `personagent doctor` and `doctor --json` report retired settings (`retired_settings`) and exit 1 while any remain.
- **A behavioural eval, `personagent eval`**, runs the real agent on labelled English and Chinese cases in `data/evals/`. `speak` checks the speak-or-stay-quiet decision and needs no judge; `persona` has a separate judge rate each reply and pick blind between it and a plain assistant's; `learning` drives corrections and accepted retries through the real reaction path and promotion policy, which it never bypasses, and probes the next reply before and after. The persona and learning suites need a judge that is not the model under test (`BENCH_JUDGE_MODEL`; `--allow-same-judge` runs anyway and marks the report). Each run works in a throwaway folder and writes a JSON report with every case to `<home>/benchmark_runs/`.
- **Hybrid retrieval.** Examples, contrastive pairs and memories are ranked on BM25, where the row was learned (this conversation, this persona, the shipped seeds), recency, and, when `EMBEDDING_MODEL` is set, cosine similarity from any OpenAI-compatible `/embeddings` endpoint, cached in `runtime/embeddings.jsonl`. A failing endpoint never fails a turn: it is logged once, left alone for five minutes, and the turn is ranked on the other signals. The lorebook stays keyword-triggered.
- **An admin and allowlists that work on every platform: `ADMIN_IDS`, `ACCESS_GROUPS` and `ACCESS_DM_USERS`.** Entries are `<platform>:<id>`, and a bare id is QQ. The lists apply per platform: a platform with no entries is not restricted by the agent, so one Telegram entry gates Telegram and leaves QQ alone. An event marked `"prefiltered": false` makes a platform without entries default-deny. A refusal is logged once per conversation, naming the setting that refused it.
- **The outbox: `POST /v1/outbox`.** A connector that declares `"capabilities": ["outbox"]` long-polls it for messages no request is waiting for, and only what it acks as sent counts as said ([docs/connectors.md](docs/connectors.md)). Same authentication as `/v1/events`, with its own concurrency budget. `CONNECTOR_OUTBOX_ENABLED=false` turns it off.
- **Proactive openers, the follow-up question and the excuse reach every platform with such a connector**, and are remembered only once acked. The DM loop also considers anyone still admitted who has DMed the bot through one. `PROACTIVE_PLATFORMS` (for example `qq`) limits where openers go; blank means everywhere it can reach.
- **The AstrBot plugin (1.0.0) is a full connector.** Its events carry `connector_id`, `reply_handle` and `capabilities`, and it pulls the outbox (`outbox_enabled`, on by default) and delivers on every platform that lets a bot speak first, only to a session it took from a message in that conversation, checking the allowlists again at send time.
- **A forwarded quote says what it quotes.** A `reply` segment may carry the quoted `text`, `sender_id` and `sender_name`, an `emoji` segment's `name` reaches the model, and an image with `"sticker": true` reads as a sticker. Older connectors see no change.
- **Python 3.10 to 3.14.** CI runs the suite on Linux for each version and on Windows with 3.12, and builds, installs and runs the package on both. A release is cut only from a tag on `main` after the suite passes.

### Changed

- **One naming standard.** Every setting, connector key, endpoint, header and event field follows one set of rules, and each old name is gone rather than kept as an alias (see Upgrading from 0.4): one module prefix per setting (`LLM_`, `PERSONA_`, `ACCESS_`, `CONNECTOR_`, `PROMOTE_`, ...), a unit on every duration (`_S`, `_HOURS`, `_DAYS`) and size (`_BYTES`), `_ENABLED` on a switch, a vendor's own names for its credentials, and one name, `CONNECTOR_TOKEN`, for the token the server and its connectors share.
- **A correction that holds up is learned.** When the person a reply was for corrects it and then accepts the bot's next reply, the old reply is learned as "say the retry instead"; if they move on, nothing is learned. One message never teaches it anything: a change needs two agreeing reactions from the same chat, at least one strong (the person the reply was for correcting it, or accepting the retry). With the default `PROMOTE_MIN_SPEAKERS=1`, one person can teach it only how to answer them, in their own chat. Everything is in append-only ledgers and can be rolled back ([the rule in full](docs/guide.md#corrections)).
- **Learning stays with the person a reply was for.** A remark the bot made unasked belongs to the member it @-ed, or to no one, and then only the admin can promote a rewrite of it. A bystander's answer to the follow-up question still counts as a bystander's. Several people can each wait for a retry at once, up to 8 per conversation, and memory commands never reach the reaction model.
- **One rewrite per reply.** A reply keeps at most one rewrite in use, in any mode; a second waits for the admin, who replaces the first with `personagent learned supersede` or the dashboard's Replace. A promotion also rejects the drafts its evidence answered.
- **Behind connectors, replying to or quoting the bot's message counts as a reaction it can learn from**, as an @ already did.
- **Name calls match whole words, in any case:** "luna are you there" calls Luna, "Lunar" does not. A name in Chinese, Japanese or Korean characters matches anywhere in the message.
- **Memory commands must start the message**, after any @-mention or quote. Questions and "remember when we..." are ordinary chat, and never-mind phrases such as "forget that" delete nothing; in Chinese, a message ending in 吗, 么, 呢 or 没 is a question. Recall answers only when the whole message is the recall phrase. With `AGENT_LANG=zh` every memory-command reply is in Chinese.
- **A note records who saved it and who it is about.** A note about a member reaches the prompt while they are present and can be read or forgotten only by them, its saver and the admin; anything else is a note for the whole group, labelled with its saver in recall.
- **"What have you learned" says what each proposal waits for**, and why the latest promotion passed, naming only people from the asking chat. It never calls a model and is at most four lines.
- **`PROMOTE_*` settings behave like every other setting.** An invalid or below-floor value logs a warning and uses the default or the floor (`PROMOTE_MIN_EVENTS` at least 2, `PROMOTE_MIN_STRONG` and `PROMOTE_MIN_SPEAKERS` at least 1). The defaults are unchanged.
- **`personagent chat` is a simulated group chat.** Each plain line goes through the live bot's speak-or-stay-quiet decision, which it explains (`(Nova stays quiet: <reason>)`); reactions to its replies are judged and recorded, and `/why`, `/learned` and `/reset` show and clear what the trial learned, kept in `<runtime>/trial/` apart from the live bot's. A failed model call prints one line saying what to check, never a silent persona ([the guide](docs/guide.md#terminal-commands) has the commands).
- **The scripts became `personagent` commands:** `personagent run` (`main.py`), `personagent chat` (`try_chat.py`), `personagent doctor` (`tools/healthcheck.py`), `personagent learned` (`tools/candidates_admin.py`) and `personagent eval` (`tools/behavior_eval.py`). The old scripts keep working with the same flags.
- **The default model is DeepSeek's `deepseek-flash`** at `https://api.deepseek.com`. DeepSeek retired `deepseek-chat`.
- **An exhausted balance or quota is fatal and said once.** HTTP 402, or OpenAI's `insufficient_quota` 429, is not retried or failed over; one ERROR line names the provider's host and the settings to check. A rejected key (401/403) gets a similar line. A per-minute 429 is still a rate limit.
- **`QQ_ONEBOT_URL` is blank by default**, meaning no NapCat HTTP server: no missed-mention sweep or NapCat lookups, the OneBot bridge shows as "not configured", and a QQ message the bot starts itself goes out through a connector that pulls the outbox. Set it for the direct `/v1/onebot` route or the sweep, which also needs `QQ_BOT_ID`.
- **`PERSONA_TZ_OFFSET_HOURS` is blank by default**, meaning UTC+8 when `AGENT_LANG=zh` and this machine's current UTC offset otherwise. It sets the time shown to the model and the 02:00 to 07:00 sleep window.
- **`AGENT_LANG` accepts `zh-CN`, `zh_cn`, `cn` and `chinese`** (read as `zh`) and `en-US` and `english` (read as `en`); any other value is warned about once.
- **The model-failure excuse reaches the admin too**, in the agent's language, at most once per conversation every five minutes, counted from an excuse that was delivered. In a group it needs a connector that pulls the outbox.
- **A network bind needs only `CONNECTOR_TOKEN`.** Without `QQ_ONEBOT_SECRET`, `/v1/onebot` accepts only programs on this host, and on a network bind it is off (403 `onebot_disabled`).
- **A start that cannot work stops with one sentence and exit code 2** instead of a traceback: a missing home folder, another personagent on the same home, a taken port, a `SERVER_HOST` that is not this machine's, a network bind without `CONNECTOR_TOKEN`, or a retired setting still set (one `OLD -> NEW` line each).
- **An agent that cannot answer says so.** With no `LLM_API_KEY`, or `AGENT_ENABLED=false`, `/v1/events` returns `"owned": false`, and the banner and the first event's ERROR line name the cause and the fix.
- **The launchers no longer start a server that cannot answer.** `start.sh`, `start.ps1` and `start.bat` run the setup when there is no `.env` and no `LLM_API_KEY`, or, with no terminal, say to run `python quickstart.py` and exit.
- **The connector replay guard holds 16,384 nonces** in its five-minute window and appends one line per request; a restart inside the window still refuses a replay.
- **`.env.example` reads top-down**, from the required settings to the QQ / NapCat block, with every comment on its own line so the file works with `docker --env-file` and systemd.
- **Preflight warns about what is really configured:** no `QQ_BOT_ID` warning on non-QQ setups, and new checks for `AGENT_LANG` and `PERSONA_TZ_OFFSET_HOURS`.
- **Dependencies:** `pydantic>=2.9,<3`, `fastapi>=0.128` and `Pillow>=10.4`. `requirements.txt` is the one dependency list.
- **`EVOLVE_INTERVAL_HOURS` below 0.1** is raised to 0.1 hours with a warning.
- **Logs and health checks say "DM"** instead of "private".
- **The AstrBot plugin reads each platform the way its adapter delivers it.** QQ pokes, recalls and requests no longer reach the persona as empty turns; more replies and mentions count as addressing the bot; quotes, sticker and emoji names, voice transcripts and the platform's send time come through; Telegram images are sent inline, so the bot token in their URLs never reaches the agent; and with the platform's send time, a backlog older than `CONNECTOR_MAX_EVENT_AGE_S` is refused as stale.
- **The AstrBot plugin writes each platform's way:** long replies are split under each platform's limit, Telegram shows `*` and `_` as typed, text cannot ping a whole channel, and QQ official replies are plain text.
- **The admin is the admin on every platform**, with the closer persona, authority over group memories, extra weight when correcting the bot and the exemption from `PROMOTE_MIN_SPEAKERS`.
- **The group prompt no longer assumes QQ.** Speakers are labelled `id=`, and the mention marker `[AT:id]` is spelled the way the conversation's ids are.
- **QQ through AstrBot sends the follow-up question, the excuse and proactive messages through the plugin's outbox** while it is pulling, and only otherwise through `QQ_ONEBOT_URL`.
- **A connector's own `"proactive": true` DM counts against `PROACTIVE_DM_COOLDOWN_S`**, so it and the agent's own loop cannot both open the same DM.
- **A half-delivered proactive opener is kept on record**, as a half-delivered reply already was.
- **`tools/import_stickers_folder.py` no longer defaults `VISION_MODEL`** to one vendor's model, and `tools/sticker_holdout_eval.py` stops up front when vision is not configured.
- **For code built on the engine:** the entry points live in the package (`persona_agent.server`, whose `app` replaces `main:app`, and `chat`, `doctor`, `ledger_admin`, `evals` and `cli`); a renamed setting renames its `AgentSettings` field and `Agent` attribute (`llm_timeout_s`, `access_groups`, `vision_api_key`, ...); `AgentSettings(...)` built in code has the `.env.example` defaults; identifiers say admin, connector and dm where they said owner, gateway or forwarder, and private (`persona_agent/gateway.py` is `connector.py`, `Agent.handle_gateway` is `handle_event`, `Agent.handle` is `handle_onebot`); and `agent.py` is split into mixins by concern ([CONTRIBUTING.md](.github/CONTRIBUTING.md#code-layout) has the layout).

### Fixed

- **A provider outage is retried, not mistaken for a bad key.** A 5xx that mentions quota or capacity is retried and fails over; only a 401, 402, 403 or 429 can mark the key or the account as the problem. A 400 counts as refusing a parameter only when it names it as one.
- **A base URL without `http://` or `https://` is reported** by preflight and `personagent doctor`, and `personagent init` asks again. Gemini's native `/v1beta` is reported with the `/v1beta/openai` address it needs.
- **A reply that only trails off is delivered**: "…" and "…?" go out as "..." and "...?".
- **A model answer without a `reply` key is logged**, naming the keys the model used instead.
- **A lone Hebrew vav or final nun between Latin words is refused like `|`**, so it cannot draw a fake role marker.
- **One renderer for `persona.txt`**, shared by the agent and `personagent init`.
- **OpenAI, Groq, Gemini and OpenRouter work as the main model.** DeepSeek's `thinking` field goes only to vendors that accept it, any other endpoint is asked once per URL and model, and an endpoint that refuses `max_tokens` or a fixed temperature is retried with `max_completion_tokens` or without it, and remembered.
- **Base URLs work as their vendors document them:** Zhipu's `.../api/paas/v4`, Volcengine Ark's `.../api/v3` and Gemini's `.../v1beta/openai/` get only `/chat/completions` (and `/embeddings`) appended; a plain root still gets `/v1/chat/completions`.
- **Replies in Spanish, Vietnamese, Hindi, Marathi, Nepali, Bengali, Tamil, Thai and Hebrew are delivered** instead of silently dropped.
- **Short letterless replies are delivered** when the model wrote them that way: `?`, `...`, `:)`, `10/10`, `+1`.
- **A reply the model wrote as plain text instead of JSON is kept**, and every sanitizer and leak check still runs on it.
- **A JSON reply with extra keys, capitalised keys or `"mem": []`** is understood instead of producing an empty reply.
- **A `persona.txt` copied from the shipped template works unedited:** `{bot_name}`, `{admin_name}` and `{admin_relationship}` are filled from the settings, and the template's closing note is removed.
- **After the persona is edited, the first turn after a restart uses what was learned.**
- **A setting whose value starts with `#` is named at startup**: an inline comment after an empty value is read as the value.
- **《书名》 and 「引号」 survive the sanitizer**, and quotes are removed only when they wrap the whole reply.
- **The persona stops searching the web for its own world:** questions about the persona, its friends or the chat are answered in character.
- **Fewer invented memories:** the style guide says a new person has no shared past with the persona.
- **The bot's own message, echoed back by a connector** (`sender_id` equal to `bot_id`), is ignored.
- **A connector message marked `addressed`** reads `@Name text` to the model.
- **Re-running `personagent connect astrbot` keeps the AstrBot setup:** allowlists, DMs, an accepted `personagent_url`, excluded platforms and QQ routing stay unless given again, and the plugin's existing token is reused when `.env` has none.
- **A failed persona-lineage save no longer drops earlier revisions out of scope.**
- **An image seen during a vision outage is described once the outage ends.**
- **`personagent doctor` and `/health/details` probe the DM chat with the default model when `LLM_MODEL` is unset.**
- **`personagent learned` reads `AGENT_LANG` and the pool caps as the agent does.**
- **Health probes to loopback services** bypass `HTTP_PROXY` and `HTTPS_PROXY`.
- **A crashed background task is logged at ERROR with the task's name.**
- **A leftover `.env.tmp` is recreated owner-only** instead of keeping its old mode.

### Security

- **Only the person a reply was for can make a correction stick.** A bystander's acceptance, or a later reply to someone else linked as the retry, could promote a reply its person never accepted. Now only the bot's next reply to the person who complained counts as the retry, and accepting it is strong only from the person the original reply was for.
- **A blank `SERVER_HOST` (or `--host ""`) means `127.0.0.1`**, not every network interface.
- **More proxy headers mark a request as not local** on an endpoint with no credential configured (403 `non_local_request`): `Via`, `X-Forwarded-Host`, `X-Forwarded-Proto`, `X-Forwarded-Port`, `True-Client-IP`, `X-Client-IP` and `X-Original-Forwarded-For`. Set `CONNECTOR_TOKEN` before adding any proxy or tunnel.
- **A bystander cannot undo what someone else taught.** Only the person a reply was for, or the admin, rolls back a learned rewrite by complaining; anyone else's complaint is linked to it as disputed and removes nothing.
- **The direct OneBot ingress, `/v1/onebot`, refuses namespaced ids**, which could pass the DM check through the admin bypass or skip the QQ group allowlist.

### Removed

- **The setting names retired by the naming standard are no longer read** (see Upgrading from 0.4). Preflight names each one still set, and warns about an id without its platform prefix, a capitalised platform, and a `CONNECTOR_QQ_PLATFORMS` entry other than `aiocqhttp`.
- **The owner is now called the admin:** `ADMIN_NAME` and `ADMIN_RELATIONSHIP`, and `--admin` and `/admin` in `personagent chat`.
- **`GLM_API_KEY` and `GLM_BASE_URL` become `VISION_API_KEY` and `VISION_BASE_URL`**, for whichever OpenAI-compatible model `VISION_MODEL` names. `VISION_BASE_URL` has no default.

### Deprecated

- **`/v1/onebot`, the direct OneBot ingress, and `launch.vbs`, which starts it,** keep working through 1.x. Every response from `/v1/onebot` carries `Deprecation: true`, with no `Sunset` date. The supported QQ route is AstrBot with `CONNECTOR_QQ_PLATFORMS=aiocqhttp`.

## [Before 1.0]

0.1.0 to 0.4.0 ran from a clone, under setting, endpoint and header names that 1.0 retired (see [Upgrading from 0.4](#upgrading-from-04)). Their full notes are in the [GitHub releases](https://github.com/wangkant/personagent/releases) for v0.2.0 to v0.4.0 and in [this file as of v1.0.1](https://github.com/wangkant/personagent/blob/v1.0.1/CHANGELOG.md); 0.1.x was not tagged.

### [0.4.0] — 2026-09-24

The interface pass. Every error the HTTP surface returned gained a stable `code` beside its sentence, `/webhook/qq` announced its deprecation in its own headers, one settings record replaced the agent's keyword parameters and scattered environment reads, and the tests became plain pytest. It fixed group @-mentions being dropped on the recommended QQ path, made the 0.2.0 rule that no persona is told to deny being an AI hold in both chat paths, and recovered blank DM replies from JSON mode. Chat text reached every prompt as data, memories could not carry instructions, few-shot rows could not restructure the system prompt, the SSRF guard covered every non-global address, the fallback model gained its own endpoint, and a rate-limited model a cooldown.

### [0.3.0] — 2026-09-04

AstrBot became the platform: QQ entered through the same gateway as every other adapter (`GATEWAY_NATIVE_PLATFORMS`), the direct OneBot ingress and `launch.vbs` were deprecated, and `DEEPSEEK_*` became `LLM_*`. It added the persona lineage, so editing the persona kept what was learned, the AstrBot step in `quickstart.py`, "what have you learned", the settings typo check (`preflight.py`) and proactive turns over the gateway, and a debugging and simplification pass removed about 1,300 lines.

### [0.2.0] — 2026-08-11

An unsupported character degraded to a missing glyph instead of silencing the reply: a STRIP / MAP / ALLOW character policy, six more scripts allowed, per-persona opt-ins and a `[style]` block. The reply ceiling rose to 800 characters, and the system prompt gained an honesty clause a persona document cannot displace. Learning moved onto the append-only evidence log and candidate ledger: no automatic signal wrote a retrieval pool, promotion required corroboration, and `EVOLVE_AUTO` proposed instead of applying. `anthropic` stopped being a runtime dependency.

### 0.1.0 and 0.1.1 — 2026-07-25

The first release: learning from real reactions, the JSON reply protocol, the whitelist reply validator, few-shot retrieval over read-only seeds and a learned `runtime/`, the platform-neutral gateway with an AstrBot forwarder, the sticker pipeline, opt-in proactive mode, a cheap gate model before the reply model, and the SSRF guard. 0.1.1 stopped a single positive signal from banking an example and let a rejection withdraw a learned one.

[Unreleased]: https://github.com/wangkant/personagent/compare/v1.7.1...HEAD
[1.7.1]: https://github.com/wangkant/personagent/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/wangkant/personagent/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/wangkant/personagent/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/wangkant/personagent/compare/v1.4.4...v1.5.0
[1.4.4]: https://github.com/wangkant/personagent/compare/v1.4.3...v1.4.4
[1.4.3]: https://github.com/wangkant/personagent/compare/v1.4.2...v1.4.3
[1.4.2]: https://github.com/wangkant/personagent/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/wangkant/personagent/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/wangkant/personagent/compare/v1.3.1...v1.4.0
[1.3.1]: https://github.com/wangkant/personagent/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/wangkant/personagent/compare/v1.2.2...v1.3.0
[1.2.2]: https://github.com/wangkant/personagent/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/wangkant/personagent/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/wangkant/personagent/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/wangkant/personagent/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/wangkant/personagent/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/wangkant/personagent/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/wangkant/personagent/compare/v0.4.0...v1.0.0
[Before 1.0]: https://github.com/wangkant/personagent/blob/v1.0.1/CHANGELOG.md
[0.4.0]: https://github.com/wangkant/personagent/releases/tag/v0.4.0
[0.3.0]: https://github.com/wangkant/personagent/releases/tag/v0.3.0
[0.2.0]: https://github.com/wangkant/personagent/releases/tag/v0.2.0
