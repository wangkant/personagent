# Deploying personagent

English | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | [Español](deploy.es.md) | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

This page is for running personagent without a window: on a server, on a NAS or in Docker. It also lists every setting. The [guide](guide.md) covers the installation and daily use.

## Ways to start

| Command | What runs |
|---|---|
| `personagent` | The page, in the app window or a browser, with the character and the connected platforms, until it is closed |
| `personagent start --no-browser` | The same without opening anything; it prints the link of the page |
| `personagent up` | The character and the connected platforms without the page. It serves the page too when `PAGE_HOST`, `PAGE_PORT` or `PAGE_PASSWORD` is set, or with `--page` |
| `personagent run` | The character alone. [Connectors](connectors.md) that you run yourself work with this and with `up` |
| `personagent doctor` | A check of the settings, the page, the model and the other services |

- **personagent folder.** Everything is kept in one folder, `~/personagent` by default and `/data` in Docker: settings (`.env`), the character, `platforms/` (logins) and `runtime/` (memory and logs). `--home DIR` or `AGENT_HOME` selects another one; give each character its own. The folder must be writable, and only one personagent can use it at a time.
- **Logs.** `runtime/desktop/` in the personagent folder holds `agent.log`, `direct.log` (platforms personagent connects itself), `astrbot.log` (the others) and `service.log`.
- **Settings.** The page and the terminal commands write `.env`; a change made by hand applies after a restart. The environment takes precedence for the `PAGE_` settings and for `personagent run`. A character started by the page, by `personagent up` or in Docker takes every setting that `.env` contains from there, also a blank one. What else is kept is listed under [Files in the personagent folder](#files-in-the-personagent-folder).

## On a server, a NAS or in Docker

### A server from zero

1. [Install personagent](guide.md#install-and-first-run). The one-line installers work over SSH. Then open a new terminal or sign in again.
2. Set the password of the page. It is typed twice, not shown, and saved as a hash:

   ```
   personagent page password
   ```

   `personagent page password --random` generates one and prints it once.
3. Let other devices reach the page. Add to `.env` in the personagent folder:

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Run `personagent up`. It prints the address for other devices, on port 8090 unless `PAGE_PORT` is set.
5. Open that address on another device, sign in, choose a character, connect the model and then the platforms. QR codes appear on the page.
6. Stop it with Ctrl+C and run `personagent service install`. It starts at once and after every reboot; see [Keep it running](#keep-it-running).

A platform can also be connected in the terminal, for example `personagent connect telegram`; QQ and WeChat then print their QR code there. `personagent connect` without a name lists the platforms. If personagent is already running, restart it afterwards, for a service with `personagent service restart`. Without a browser, `personagent init --terminal` asks for the model and the character. For a script:

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

`personagent init --help` and `personagent connect --help` list the values.

### The page from another device

| Setting | Meaning |
|---|---|
| `PAGE_HOST` | Where the page listens. Blank: this computer only. `0.0.0.0` or `::`: every network. One address of this computer: that network and this computer |
| `PAGE_PORT` | Blank: a free port for this computer only, 8090 for other devices |
| `PAGE_PASSWORD` | At least 12 characters, 5 of them different. `personagent page password` saves only a hash |
| `PAGE_ALLOWED_HOSTS` | Host names the page answers to, such as `nas.local`, separated by commas. Numeric addresses and this computer's own name always work |

- On the computer itself, **Settings > Access > Other devices** does the same without the file: it asks for a password, opens the page to other devices at once, shows the address and lists the devices that are signed in.
- Without a sufficient password the page does not start for other devices, and `personagent doctor` reports it.
- A sign-in lasts 7 days, or until **Sign out**, a new password or a restart. After five wrong passwords within 15 minutes, an address is refused for 15 minutes.
- On the computer itself, the link with its token opens the page without a password.
- What acts on the computer personagent runs on, such as opening folders, the desktop icon, starting with Windows, quitting and updating, is not available from another device. Backup, restore and **Delete everything** are; the files stay on that computer. A restore keeps the access and the password set there, not those in the backup.

### Reaching the page safely

The page uses plain HTTP, so on a network you do not control the password can be read in transit. Use one of these:

- **SSH tunnel.** Leave `PAGE_HOST` blank, set `PAGE_PORT=8090` and run `personagent up`. On your own computer:

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  Then open the link that `personagent up` printed; `personagent start --no-browser` prints it again. No password is needed.
- **Tailscale, ZeroTier or another VPN.** Set `PAGE_HOST=0.0.0.0` and the password. Add the server's name in that network to `PAGE_ALLOWED_HOSTS`.
- **Reverse proxy with HTTPS.** Set `PAGE_HOST=127.0.0.1`, `PAGE_PORT=8090` and the password, and list the public name in `PAGE_ALLOWED_HOSTS`. Caddy:

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx must pass on the host and the scheme:

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  With the proxy on the same computer, wrong passwords are counted for each visitor. With personagent in Docker or the proxy on another computer, all visitors count as one address and are refused together.

### Keep it running

```
personagent service install     # also starts it; --dry-run only prints the steps
personagent service status
personagent service restart
personagent service remove
```

On Linux and macOS the service runs `personagent up` for the current personagent folder. Finish the setup or set the page password first, and quit personagent. To open the page while the service runs, set `PAGE_PORT=8090` in `.env`; `personagent` then opens it.

| System | What is installed |
|---|---|
| Linux | A systemd user unit, `~/.config/systemd/user/personagent.service`. It restarts after a failure. To run without a login it needs lingering; when `install` is not allowed to turn that on, it prints the `sudo` command |
| macOS | A LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`. It runs while you are logged in |
| Windows | personagent starts when you sign in. With **Run in the background** on in **Settings > General**, only its icon in the notification area appears; otherwise the window opens. `restart` is not available |

On Linux and macOS the service keeps the `PATH` of the terminal in which it was installed. A copy started with `uvx` is temporary and cannot be a service.

### Docker

With [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml) from the repository:

```
docker compose up -d
docker compose logs personagent      # shows the generated page password
```

Without Compose:

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

Open `http://<server>:8090/` and sign in with the password from the log. The image exists for amd64 and arm64, runs as user 1000 and keeps the personagent folder in `/data`; a bind mount must be writable by that user.

- **Password.** The first start generates one and prints it once. To choose your own, set `PAGE_PASSWORD` in the environment, or run `docker compose exec personagent personagent page password`; without Compose, `docker exec -it personagent personagent page password`.
- **Time zone.** A container runs on UTC. Set the character's time zone in **Settings > Replies**; its clock and its quiet hours follow it.
- **Other settings** are in `/data/.env`. For example, `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` changes one, and `docker compose restart` applies it.
- **Networks.** Docker Desktop shows the page a single address for all devices, so wrong passwords count for all of them together. On a network you do not trust, publish the port as `127.0.0.1:8090:8090` and use an SSH tunnel or a proxy on the same computer.
- **Platforms through AstrBot** work as well. AstrBot is downloaded into the volume and takes several hundred megabytes.
- **A connector of your own** shares the container's network: `network_mode: "service:personagent"` in Compose, or `--network container:personagent`. It sends to `http://127.0.0.1:8080` with the `CONNECTOR_TOKEN` in `/data/.env`.

## Updates

personagent asks pypi.org at most once a day whether a newer version exists; `UPDATE_CHECK_ENABLED=false` turns this off. When there is one, the page and the terminal show the command for your installation:

| Installed with | Command |
|---|---|
| The one-line installer or `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| A clone | `git pull`, then `python -m pip install -e .` |
| Docker with Compose | `docker compose pull && docker compose up -d` |
| Docker without Compose | `docker pull ghcr.io/wangkant/personagent`, `docker stop personagent && docker rm personagent`, then `docker run` as before; the volume stays |

Save a backup in **Settings > Data** first; in Docker, `docker compose cp personagent:/data/backups .` copies it out. Stop personagent before the update and start it afterwards; for a service on Linux or macOS, run `personagent service restart` after the update.

## Chat platforms

The page lists all platforms under **Chat apps > All apps**, with the steps for each. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat are connected by personagent itself. The others go through AstrBot, a third-party program that personagent downloads and runs. Most need neither a public address nor another program; the exceptions are [below](#platforms-that-need-a-public-address-or-other-software).

### Who gets an answer

A platform connected on the page or with `personagent connect` asks for approval: a new person receives a short code, a new group a line that it is not approved yet, and the request waits for you. Decide it at the top of **Chats** or in the terminal:

```
personagent access                       # waiting requests with their codes, and decided chats
personagent access approve CODE          # or: decline CODE
personagent access admin CODE            # this is my own account
personagent access undo ID               # forget an approval or a decline
personagent access policy telegram open  # answer without approval; approve asks again
```

A request expires after 3 days. The **Allow list** in **Settings > Access** names groups and people that need no approval; where approval is off, only those listed for the platform are answered. Your own accounts stand under your name in **People**. **Mute this group**, in the **More** menu of a group under **Chats**, stops it in one group, and **Pause**, in the **More** menu at the top right, stops it everywhere.

### Which account the bot uses

| Connection | What it logs in as | What to observe |
|---|---|---|
| QQ, WeChat, Telegram, Discord, Zulip, VK, Stoat and most platforms through AstrBot | A bot of the platform, through the interface made for bots | The platform's developer terms and limits |
| Matrix, Twitch, IRC | An ordinary account that you create for the bot | The rules of the server and the channel. Libera.Chat, for example, requires the permission of a channel's operators for an AI bot |
| OneBot v11 (NapCat, LLBot, Lagrange); WhatsApp, Signal and others through mautrix bridges | A personal account driven by an unofficial client | The platform can restrict or ban the account. Use a secondary account, never your main one |

Tell the people in a chat that they are talking to an AI. The guide describes [what leaves the computer](guide.md#privacy-and-consent).

### Platforms that need a public address or other software

The first three receive messages on a callback port, which can be changed when connecting and must be reachable from the internet, usually through a reverse proxy with HTTPS.

| Platform | What you need | Default port or address |
|---|---|---|
| WeCom app | Corp ID, Secret, callback token, EncodingAESKey. Private chats only | 6195 |
| WeChat Official Account | AppID, AppSecret, Token, EncodingAESKey. Private chats only | 6194 |
| QQ (webhook) | AppID, AppSecret. Most bots should use the QR code under QQ instead, which needs no public address | 6196 |
| OneBot v11 | A program such as NapCat with a secondary QQ account; see [below](#qq-through-napcat-onebot) | `ws://127.0.0.1:6199/ws` |
| Satori | A Satori server, such as Koishi | `http://localhost:5140/satori/v1` |

In Docker, publish the callback port as well, for example `-p 6195:6195`.

### Through an AstrBot you already run

If you already run AstrBot, personagent can answer through it. On the same computer:

```
personagent connect astrbot                 # asks for the folder, the groups and the people
personagent connect astrbot <data folder>   # asks nothing
```

This installs the plugin and writes the same `CONNECTOR_TOKEN` on both sides. Restart AstrBot, start personagent, and list the chats to forward in the plugin's `groups` and `dm_users`; while both are empty, nothing is forwarded. Run the command again after each update of personagent.

For AstrBot on another computer or in a container, install `astrbot_plugin_personagent.zip` from the [latest release](https://github.com/wangkant/personagent/releases/latest) in AstrBot. Set its `personagent_url` to an HTTPS address of personagent and its `connector_token` to `CONNECTOR_TOKEN`; plain HTTP works only within one computer. See [Exposing the endpoints](#exposing-the-endpoints). In a container on the same computer, host networking works too, as the plugin's README describes.

The [plugin's README](../integrations/astrbot/astrbot_plugin_personagent/README.md) lists all options. Koishi and other Satori servers can also use the [Satori connector](../integrations/satori/README.md). Encrypted Matrix rooms and mautrix bridges need the [Matrix connector](../integrations/matrix/README.md).

### QQ through NapCat (OneBot)

The official QQ bot, connected by QR code, needs nothing in this section. NapCat signs in to a secondary personal QQ account instead; the risk is described [above](#which-account-the-bot-uses).

NapCat was discontinued in November 2026 and can no longer be downloaded, so the steps are for a copy you already have. [LLBot](https://luckylillia.com/guide/install_astrbot) and Lagrange speak the same protocol, OneBot v11; personagent has not been tested with them.

1. Sign in to NapCat with the secondary account. Add that account to the groups yourself.
2. Under **Chat apps**, connect **OneBot v11** and keep port 6199.
3. In NapCat's web interface, add a WebSocket client with the URL `ws://127.0.0.1:6199/ws` and enable it.
4. Enter the account's number as `QQ_BOT_ID` in `.env` and restart personagent.

With your own AstrBot, run `personagent connect astrbot <data folder> --qq` instead of step 2. Both ways set `CONNECTOR_QQ_PLATFORMS=aiocqhttp`, which stores QQ numbers without a prefix. Keep that setting: memory is filed by these IDs, and without it every chat starts anew.

`QQ_ONEBOT_URL`, the address of NapCat's HTTP server, is optional. With it, personagent also answers mentions of the last hour that it missed while it was offline.

NapCat posting directly to `/v1/onebot` is deprecated and stays available through 1.x. It needs `QQ_BOT_ID` and `QQ_ONEBOT_URL`, and `QQ_ONEBOT_SECRET` when NapCat runs on another computer. Do not use it together with AstrBot for the same account, or every message arrives twice.

## More than one platform

All platforms share one character. Each chat keeps its own memory; what you tell the character in private is shared between the accounts listed as yours. Do not bring the same chat in through two connections, or every message is answered twice.

The character can write first where the platform lets a bot do so. `PROACTIVE_PLATFORMS=qq_official`, for example, limits this to the official QQ bot. QQ allows only a few such messages, and users can turn them off.

## Exposing the endpoints

`personagent up` keeps the character's own endpoints on this computer. Only a connector on another computer needs them:

1. Make sure that `CONNECTOR_TOKEN` in `.env` is set. The page and `personagent up` create one; for `personagent run`, enter a long random value.
2. Place an HTTPS reverse proxy on the same computer and forward to `127.0.0.1:8080`; `personagent up` can keep running. Only for a proxy on another computer, set `SERVER_HOST=0.0.0.0` and start with `personagent run`, because `up` ignores `SERVER_HOST`. The connectors send only to their own computer, or to HTTPS with the token.
3. Pass the body on unchanged, because it is signed, and keep both clocks within five minutes of each other.

Set the token before adding any proxy, even on a single computer: a proxy can make a request from outside look local.

| Endpoint | Purpose |
|---|---|
| `POST /v1/events`, `POST /v1/outbox` | Messages in, and messages the character sends on its own out; see the [connector protocol](connectors.md) |
| `GET /health` | Whether the service runs; open to anyone and free |
| `GET /health/details` | Also asks the model and the other services, at most once a minute, with a few small requests. Send the token as `X-Personagent-Token`. Status 503 when the model does not answer |

<a id="tuning-settings"></a>

## Settings

Every setting, with its default. Names ending in `_S` are in seconds. The first setup fills in what is needed; the rest can stay as it is. [`.env.example`](../.env.example) explains the common ones in more detail.

| Setting | Default | Meaning |
|---|---|---|
| **Model** | | |
| `LLM_API_KEY` | | Key of the model service |
| `LLM_BASE_URL` | `https://api.deepseek.com` | Address of any OpenAI-compatible service, also a local one. The setup writes the service you choose |
| `LLM_MODEL` | `deepseek-flash` | Model name at that service |
| `LLM_DM_MODEL` | `LLM_MODEL` | Another model for private chats |
| `LLM_JUDGE_MODEL` | backup model, else `LLM_MODEL` | Low-cost model for quick decisions and for tidying memory |
| `LLM_FALLBACK_MODEL` | | Backup model for when the main one is busy or fails |
| `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY` | main model's | Service and key of the backup model |
| `LLM_FALLBACK_THINKING` | `false` | Sends DeepSeek's `thinking` field to the backup service without testing first |
| `LLM_FALLBACK_DURATION_S` | `180` | How long the backup stands in, and how long a failed model is skipped |
| `LLM_RATE_THRESHOLD`, `LLM_RATE_WINDOW_S` | `30`, `120` | After this many requests within this time, replies nobody asked for use the backup model |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | How long a model is skipped after status 429 |
| `LLM_TIMEOUT_S` | `120` | Time limit of one request; one turn may take 1.5 times as long |
| `LLM_MAX_RETRIES` | `2` | Retries after a temporary error |
| **Character** | | |
| `PERSONA_NAME` | | The name; the character answers to it |
| `PERSONA_FILE` | `persona.txt` | The persona, in the personagent folder |
| `PERSONA_CARD_FILE` | `persona.card.json` | The reply style, in the personagent folder |
| `PERSONA_AVATAR` | | Picture on the page: the key of a ready character, such as `deepseek`, or `own` for your own picture in the personagent folder (`avatar.png`, `.jpg` or `.webp`) |
| `PERSONA_VERSION` | | A new label sets aside what was learned from corrections; the old label brings it back |
| `PERSONA_TZ_OFFSET_HOURS` | this computer's; `8` for Chinese | Hours ahead of UTC, from `-12` to `14` |
| `AGENT_LANG` | `en` | `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR` or `ru` |
| **Access** | | IDs are written `platform:id`, separated by commas |
| `ADMIN_IDS` | | Your own accounts |
| `ADMIN_NAME`, `ADMIN_RELATIONSHIP` | | What the character calls you, and your relationship to it |
| `ACCESS_APPROVAL_PLATFORMS` | | Platforms where new chats wait for approval |
| `ACCESS_GROUPS`, `ACCESS_DM_USERS` | | Groups and people it answers; an entry limits its platform to the entries |
| `ACCESS_PAUSED_GROUPS` | | Groups that are muted |
| `AGENT_ENABLED` | `true` | `false` answers nothing |
| **Conversation** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | In groups, replies only when addressed |
| `CHAT_TRIGGER_COUNT` | `30` | Messages in a group before it considers joining in |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | How long after a reply it follows the conversation |
| `CHAT_CONTEXT_MESSAGES` | `120` | Recent messages kept per chat; a reply reads at most 60 |
| `PROACTIVE_ENABLED` | `false`; the setup writes `me` | Writes first: `false` (never), `me` (only to you, in private) or `true` (also in approved chats) |
| `PROACTIVE_PLATFORMS` | all | Platforms where it may write first |
| `PROACTIVE_INTERVAL_S` | `1500` | How often it considers this |
| `PROACTIVE_MIN_SILENCE_S`, `PROACTIVE_DM_MIN_SILENCE_S` | `2700`, `14400` | Silence required first, in a group and in private |
| `PROACTIVE_COOLDOWN_S`, `PROACTIVE_DM_COOLDOWN_S` | `10800`, `86400` | Least time between two such messages, in a group and in private |
| `PROACTIVE_PROB`, `PROACTIVE_DM_PROB` | `0.25`, `0.2` | Chance at each check, in a group and in private |
| **Memory** | | |
| `MEMORY_SHARE_ROOMS` | `false` | Uses what one group knows about a person in other groups |
| `MEMORY_CALLS_PER_DAY` | `40` | Model requests a day for tidying memory; `0` turns it off |
| `MEMORY_KEEP_RECENT` | `true` | Keeps recent messages for 72 hours across restarts |
| `MEMORY_LOG_DAYS` | `30` | Days the chat record is kept; `0` keeps none and deletes it |
| `MEMORY_MAX_PER_CONVERSATION`, `MEMORY_EPISODES_MAX` | `50`, `120` | Facts and events kept per chat |
| `MEMORY_PROMPT_CHARS` | `2400` | Characters of memory in one reply |
| `MEMORY_TIDY_EVERY` | `8` | New notes that start a tidying; `0` turns tidying off |
| `MEMORY_FILE` | `memory.json` | File for facts, in `AGENT_RUNTIME_DIR` |
| **Search and images** | | |
| `TAVILY_API_KEY` | | Searches with Tavily; blank uses DuckDuckGo and other search engines |
| `VISION_MODEL`, `VISION_BASE_URL`, `VISION_API_KEY` | | Picture model, its service and its key; blank: pictures are not read |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | Largest image |
| `EMBEDDING_MODEL` | | Finds memories by meaning as well as by words |
| `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` | main model's | Service and key of the embedding model |
| **Learning from corrections** | | |
| `REACT_LEARN_ENABLED` | `true` | Reads reactions to its replies |
| `REACT_LEARN_ADMIN_ONLY` | `false` | Learns only from you |
| `REACT_ELICIT_ENABLED` | `true` | Asks once what was wrong after a rejection that got no reply |
| `REACT_ELICIT_DELAY_S`, `REACT_ELICIT_COOLDOWN_S` | `120`, `3600` | Wait before asking, and between two questions |
| `REACT_TTL_S`, `REACT_MAX_PENDING` | `900`, `4` | How long a reply waits for a reaction, and how many replies wait at once |
| `REACT_FIX_WINDOW_S` | `600` | How long after a correction the next reply counts as the improved one |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | Model that reads reactions |
| `PROMOTE_AUTO_ENABLED` | `true` | `false`: nothing newly learned is used |
| `PROMOTE_MIN_EVENTS`, `PROMOTE_MIN_STRONG`, `PROMOTE_MIN_SPEAKERS` | `2`, `1`, `1` | Agreeing reactions required, clear ones among them, and different people. The defaults are also the lowest values |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | Adds up only reactions from the same chat |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`, `PROMOTE_OBSERVE_MAX_DAYS` | `30`, `30` | Days until a reaction stops counting, and until an open case is dropped; `0` is never |
| `PROMOTE_JUDGE_ENABLED` | `true` | The character decides cases that reactions leave open |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | Model for these decisions |
| `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH` | `900`, `5` | How often it decides, and how many cases at once |
| `PROMOTE_MAX_EXAMPLES`, `PROMOTE_MAX_FEEDBACK` | `500`, `500` | Learned replies and corrections in use; `0` is no limit |
| **Page and service** | | |
| `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD`, `PAGE_ALLOWED_HOSTS` | | See [The page from another device](#the-page-from-another-device) |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `8080` | Where the character's endpoints listen; `SERVER_HOST` applies to `personagent run` only |
| `SERVER_MAX_BODY_BYTES` | `8000000` | Largest request |
| `SERVER_LOG_FILE` | | Also writes the log to this file; it can contain conversations |
| `UPDATE_CHECK_ENABLED` | `true` | Looks for updates once a day |
| `PERSONAGENT_MIRROR` | `auto` | Mirrors in mainland China for the AstrBot download: `auto`, `cn` or `off` |
| `AGENT_HOME` | `~/personagent` | The personagent folder; in a clone, the clone itself |
| `AGENT_RUNTIME_DIR` | `runtime` | Folder for memory and logs, inside the personagent folder |
| `DASHBOARD_ENABLED` | `true` | With `false`, the page cannot change the memory while the character runs |
| **Connectors** | | |
| `CONNECTOR_TOKEN` | generated | Secret shared with the connectors |
| `CONNECTOR_QQ_PLATFORMS` | | Connector platforms whose IDs are QQ numbers, such as `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | Sends what the character says on its own through the connector |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | Older messages are refused |
| `CONNECTOR_MAX_INFLIGHT` | `64` | Messages handled at once |
| **QQ through NapCat** | | |
| `QQ_BOT_ID` | | The bot account's QQ number |
| `QQ_ONEBOT_URL` | | Address of NapCat's HTTP server |
| `QQ_ONEBOT_IMAGE_DIR` | | NapCat's image folder, when it passes file paths |
| `QQ_ONEBOT_SECRET` | | Secret of the deprecated `/v1/onebot` |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | Requests to `/v1/onebot` handled at once |
| **Maintenance** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | Size at which the learning files give a warning |
| `BENCH_JUDGE_MODEL`, `BENCH_JUDGE_BASE_URL`, `BENCH_JUDGE_API_KEY` | | Judge for [`tools/behavior_eval.py`](connectors.md#scripts-in-tools) |

<a id="files-in-the-home"></a>

## Files in the personagent folder

| File or folder | Holds | Private |
|---|---|---|
| `.env` | Settings and keys in plain text | Keys |
| `persona.txt`, `persona.card.json` | The persona and the reply style | |
| `data/` | Your own background notes, word filters and example dialogues | |
| `platforms/` | Logins of the platforms, and the AstrBot that personagent runs | Logins |
| `runtime/` | Memory, recent messages, what was learned from corrections, approvals; the chat record in `log/`, logs in `desktop/` | Conversations |
| `stickers/` | Pictures collected from chats | Pictures |
| `backups/` | Backups, not encrypted | Keys, logins, conversations |

These files can be written by hand and apply after a restart:

- **`persona.card.json`** holds nicknames that call the character, and two rules for its replies: `{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`.
- **`data/lorebook.<lang>.json`, `data/output_filter.<lang>.json` and `data/examples.<lang>.jsonl`** are the background notes, the word filters and the example dialogues. `<lang>` is `zh` for Chinese and `en` for every other language. Only filters are shipped, and a file of your own replaces them. A filter's `pattern` is a Python regular expression; the action `replace` exchanges the match, `reject` drops the whole reply. One example of each, in this order:

  ```json
  {"entries": [{"keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```
- **A `[style]` block in `persona.txt`** changes how the character behaves in private chats:

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  The first value is the default: `length` (`short`, `medium`, `long`), `vent`, when someone vents (`hold`, `ask`, `solve`), `recs`, when someone asks for a recommendation (`ask_back`, `offer`), `good_news` (`cheer`, `deadpan`), `particles`, filler words (`capped`, `free`, `none`), and `fatigue`, when it has had enough (`stock`, `own`).

<a id="costs"></a>

## Costs and backup

- **Model requests.** One message usually takes one or two requests; quick decisions, learning and memory use the model too. **Settings > Model** and `personagent doctor` show the requests of today and of the last 7 days. How well the character talks depends mainly on the model.
- **Checks.** `personagent doctor` and `/health/details` send a few small requests. On a free model they count toward its daily limit, which is 50 at OpenRouter.
- **Spending less.** Set a low-cost `LLM_JUDGE_MODEL`, turn on `CHAT_ONLY_WHEN_CALLED` or lower `MEMORY_CALLS_PER_DAY`.
- **Backup.** Stop personagent and copy the personagent folder, or save a backup in **Settings > Data**. A backup made on the page contains keys, logins and the latest messages of each chat, but not the full chat record (`runtime/log/`) or the logs.

## When the bot goes quiet

Run `personagent doctor` first; it names most causes and their remedy. Then check, in this order:

| Symptom | Cause and remedy |
|---|---|
| Nothing arrives | The platform is not connected: see **Chat apps**, `direct.log` or `astrbot.log`. WeChat never delivers groups. A QQ bot receives only the group messages that mention it, unless the group's owner allows all |
| A new chat gets a code, or a line that it is not approved yet | It waits for approval, at the top of **Chats** or in `personagent access` |
| `personagent run` or the log shows `OFF:` | The key is missing (`LLM_API_KEY`), or replies are turned off (`AGENT_ENABLED`) |
| No chat gets a reply, and the page shows **Paused** | Select **Start** |
| The log says that the model refused the key or that the balance is used up | Correct the key or the balance at the model service. `LLM_FALLBACK_MODEL` covers short failures |
| It answers in private but not in a group | The line in the group under **Chats** gives the reason. Usually it was not addressed, the group is not in `ACCESS_GROUPS`, or it is muted (`ACCESS_PAUSED_GROUPS`) |
| It rarely joins in at night | From 02:00 to 07:00 on its clock it mostly speaks only when addressed. Check `PERSONA_TZ_OFFSET_HOURS` |
| Messages sent during a restart get no reply | Group messages older than 10 minutes are read, not answered |
| AstrBot's own model answers | The plugin did not reach personagent; AstrBot's log states why. `403`: the tokens differ or the clocks are more than five minutes apart. `refusing unsafe personagent_url`: use the address of the same computer, or HTTPS. `timed out`: raise `timeout_s` above three times `LLM_TIMEOUT_S`, because a message may first wait for the one before it |
| Mentions through NapCat are not noticed | `QQ_BOT_ID` is missing or wrong |
| What it learned is gone | Another persona was chosen or `PERSONA_VERSION` changed, or `CONNECTOR_QQ_PLATFORMS` is missing for NapCat |
| personagent does not start | It prints the reason: a taken port, a damaged memory file and the copy to restore, a second personagent on the same folder, or setting names from before 1.0, which `personagent doctor --fix` renames |

If none of these applies, [open an issue](https://github.com/wangkant/personagent/issues/new/choose) with the output of `personagent doctor`. Remove keys and account IDs first.
