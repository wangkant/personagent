# Deploying personagent

English · [简体中文](deploy.zh-CN.md) · [繁體中文](deploy.zh-TW.md) · [日本語](deploy.ja.md) · [한국어](deploy.ko.md) · [Español](deploy.es.md) · [Français](deploy.fr.md) · [Deutsch](deploy.de.md) · [Português (Brasil)](deploy.pt-BR.md) · [Русский](deploy.ru.md)

The [quick start](start.md) and the [user guide](guide.md) take you to a
first chat. They cover installing, the
[home folder](guide.md#install-and-the-home-folder), setup on the local page
and connecting a platform. This guide covers what a live deployment needs,
and what to check when the bot goes quiet.

## The shortest config that works

The local page (`personagent`, or `personagent init --terminal` for the
terminal wizard) checks the key with one small request, then writes `.env` in
the home folder. Chatting needs a key, and `.env.example` starts you on
OpenRouter's free models:

```
LLM_API_KEY=...
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=openrouter/free
```

Keep those two lines: a `.env` that sets only the key uses the code's own
defaults, DeepSeek's `https://api.deepseek.com` and `deepseek-flash`, not
OpenRouter. You can point them at any OpenAI-compatible endpoint,
hosted or local (Ollama, llama.cpp). Paste the API address the way the
provider documents it, either a root or a version base such as `.../v1` or
`.../api/paas/v4`. Until you write a `persona.txt`, the bundled
`data/persona.example.<lang>.txt` stands in. Until `PERSONA_NAME` is set
(setup sets it), the character is called "bot".

The page also writes `PERSONA_NAME`, `AGENT_LANG` and a `CONNECTOR_TOKEN`.
Platforms connected from the page need nothing more in `.env`. Their
credentials go to `<home>/platforms/`: `direct.json` holds the platforms
personagent connects itself, and the managed AstrBot keeps the rest in its
own config. Optional additions:

```
ADMIN_IDS=telegram:12345             # the admin's accounts, <platform>:<id>
# QQ through NapCat (OneBot) only
QQ_BOT_ID=...                        # the bot account's number
CONNECTOR_QQ_PLATFORMS=aiocqhttp
```

Keys stay on this machine. The model provider you choose sees the
conversations. Everything else in `.env.example` has a working default.
`SERVER_HOST` and `SERVER_PORT` are `127.0.0.1:8080`, `QQ_ONEBOT_URL` is
blank (no NapCat HTTP server), and an empty `ACCESS_GROUPS` leaves every group
to the connector.

## Running it

`personagent` opens the local page. While the page is open, it runs the
agent, the process that holds the directly connected platforms, and the
managed AstrBot when one is installed. Running `personagent` again reuses an
open page. `personagent up` starts the same processes without a browser.

Either way, those processes end with it, however it ends. Anything an earlier crashed run
left behind is stopped at the next start. Each process writes its log to
`<home>/runtime/desktop/` (`agent.log`, `direct.log`, `astrbot.log`).

The local page, `personagent up` and `personagent chat` ask pypi.org at most
once a day whether a newer personagent is out. When one is, the Chat view and
the terminal show the command that updates this copy. The request carries only
the version number, and `UPDATE_CHECK_ENABLED=false` turns the check off.

`personagent run` starts the agent alone, as
[Run the service](guide.md#run-the-service) describes. Use it when your own
connectors (an AstrBot you run, Satori, Matrix) talk to it.
`personagent doctor` checks the settings and probes every upstream service.

**Settings renamed in 1.0.** While any setting name that 1.0 retired is still
set, a start refuses with exit code 2 and lists each one as `OLD -> NEW`.
`personagent doctor --fix` renames them in `<home>/.env`. It keeps the values
and comments, saves the old file as `.env.bak`, and comments out an old line
whose new name is already set. A retired name set in the environment rather
than in `.env` must be renamed where it is set. `personagent doctor` exits 1
while any remain, and `--json` lists them under `retired_settings`. `HOST`,
`PORT` and `LOG_FILE` count only when they are written in `.env`.

### Activity

[Activity](guide.md#activity) is a view in the local page. It needs no extra
install, loads nothing from the internet and never shows keys or tokens. It
reads the JSON API of the agent service that the local page started. With
`personagent run` alone, read the service's log and use `personagent learned`
and `personagent memory` instead. `DASHBOARD_ENABLED=false` turns the API
off. The view then says so, and `personagent doctor` prints
`activity: off (...)`.

The API lives under `/api/dashboard/` on the agent service:

- `GET conversations` and `GET conversation?id=<chat id>` read the chats the
  service knows and one chat in detail. Each chat in `conversations` carries
  `learned`, `observing` (the number of items under observation) and
  `latest` (when something last came into use). `conversation` returns
  `learned` and `observing` lists. An item under observation carries
  `standing` (its stage, what it still lacks, the character's reason and the
  date it will be set aside); an item in use carries `by` (`reactions`,
  `character` or `person`) and `why`. It also returns what the
  chat remembers: `memories`, `core_note` and `core_at`, `thread`,
  `episodes`, `removed` and `memory_status`.
- `POST candidates/<id>/promote`, `replace`, `reject`, `rollback` and
  `restore` are a person's optional actions on what it has learned. Each goes
  into the same ledger as `personagent learned`, with the actor `dashboard`.
  `restore` brings back what the character or the time limit set aside, and
  what the character or a rule took out of use; what a person undid or set
  aside, and what a content rule discarded, stays as it is. `promote` does
  not bring back an item that was rolled back.
- `POST memory/forget` with the body
  `{"conv": "<chat id>", "kind": "note", "id": "<id>"}` forgets one item and
  answers with the `tid` that `POST memory/restore` (`{"tid": "<tid>"}`)
  takes to bring it back. `kind` is `note`, `episode`, `thread` or `core`.
  The earlier body `{"conv": "<chat id>", "note": "<note id>"}` still works,
  and without `note` it forgets the chat's core note.
- `POST memory/forget_chat` with `{"conv": "<chat id>"}` forgets everything
  that chat remembers. It cannot be undone.
- `GET memory/list?conv=<chat id>` lists what each chat remembers and what
  can still be restored; `personagent memory` reads it while the service
  runs.
- `GET memory/evidence?conv=<chat id>&kind=note|episode&id=<id>` returns the
  lines of the chat record that one fact or event rests on (`lines`, each
  with `seq`, `t`, `name`, `self` and `text`), how many lines it cites
  (`refs`) and whether the record is on (`on`). In `conversation` and
  `memory/list`, each fact also carries `refs` and `checked` (when a review
  last found that it holds; `0` for never), each event `refs`, and each chat
  `log` (`on`, `days`, `lines` and `first_at`).

Every call needs the header `X-Personagent-Dashboard-Token` with the token in
`dashboard.token` in the runtime folder (`<home>/runtime/` unless
`AGENT_RUNTIME_DIR` moves it). Only the owner can read the file, and the
service creates it when it starts. A call without the header gets 401
(`dashboard_token`), and a wrong token gets 403 (`wrong_token`).
`CONNECTOR_TOKEN` and `X-Personagent-Token` do not open it. They are for
connectors and `/health/details` only.

- Writes also need `X-Personagent-Dashboard: 1` and
  `Content-Type: application/json`. When the request sends an `Origin`, it
  must be the service's own.
- Cross-site browser requests are refused.
- Responses replace every credential with `***`. URLs in the startup
  checks also have their user name, password and query masked.
- Scripts on the same computer may call the API the same way the local page
  does.

The service serves no page. `GET /` answers a short note that points to the
local page and to `personagent learned`, which is also what an old `?token=`
link opens now. The local page binds to 127.0.0.1 only. On a server with no
local page, `personagent learned` shows what the character learned, what it
is observing and why, and lets you put an item in use, set it aside, undo
it, or bring back what the character or the time limit set aside and what
the character or a rule took out of use.
`personagent memory` lists what it remembers and forgets or restores an
item.

## On a server, a NAS or in Docker

personagent runs well on a machine without a display. Three things make that
work: the page answers other devices behind a password, `personagent service
install` keeps it running after a reboot, and an image runs it all in Docker.

### A server from zero

1. Install personagent on the server ([Install and the home folder](guide.md#install-and-the-home-folder);
   the one-line installers work over SSH).
2. Set a page password. It is typed twice and not shown, and only its hash is
   saved in `.env`:

   ```
   personagent page password
   ```

   On a server with no one at the keyboard, `personagent page password --random`
   makes one and prints it once.
3. Let other devices reach the page. Add to `<home>/.env`:

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Start it: `personagent up`. It prints the link for this computer and the
   address for other devices, port 8090 unless `PAGE_PORT` says otherwise.
   Open that address on a phone or another computer, sign in, paste the model
   key and connect the platforms. A platform's QR code shows on the page. The
   character starts as soon as the key is saved.
5. Keep it running: `personagent service install`.

### The page from another device

| Setting | Means |
|---|---|
| `PAGE_HOST` | Where the page listens. Blank or `127.0.0.1`: this computer only, through the link with its token, as before. `0.0.0.0` or `::`: other devices too. A specific address of this computer also works; the page then listens on `127.0.0.1` as well, for the link. |
| `PAGE_PORT` | The page's port. Blank: a free one on loopback, 8090 beyond it. |
| `PAGE_PASSWORD` | What other devices sign in with: 12 characters or more, 5 of them different. `personagent page password` saves its hash; a plain value from the environment (Docker) works too. |
| `PAGE_ALLOWED_HOSTS` | Host names the page answers to, such as `nas.local` or a Tailscale name. Addresses typed as numbers and this computer's own name always work. |

As for every setting, the environment wins over `.env`. Once any of
`PAGE_HOST`, `PAGE_PORT` or `PAGE_PASSWORD` is set, `personagent up` serves
the page as well; `personagent up --page` does so without them.
`personagent start --no-browser` keeps its meaning: it prints the link and
opens nothing, and while `up` serves the page it prints that page's link.

**Refusals.** Beyond loopback the page will not start without a password, or
with a weak one; it says which setting and how to fix it, and
`personagent doctor` and the page's App view show the same. `doctor` has a
row for the page: where it listens and whether a password guards it.

**Signing in.** A device that is not this computer gets a sign-in page. The
right password gives it a session cookie (HttpOnly, SameSite=Strict, Secure
behind HTTPS) that lasts 7 days, until **Sign out** at the foot of the sidebar,
until the password changes, or until personagent restarts. Each wrong
password waits a second; five from one address within 15 minutes shut that
address out for 15 minutes. The password is compared in constant time and is
never logged or shown. The page's API accepts a session only with the page's
own header and refuses requests from another site (`Origin`,
`Sec-Fetch-Site`) and to a host name that is not allowed, so a web page
cannot use the session or reach the page under a name of its own.

**On this computer nothing changes.** A browser here that opens the link with
the token is let in without a password. A request through a proxy counts as
another device, even from this computer.

**What another device cannot do.** Opening a folder, the desktop icon, start
at sign-in, the app window's buttons, Quit and updating from the page act on
the computer personagent runs on, so the page hides them there and the API
refuses them. Backups, restores and resets work, and their files stay on that
computer.

### Reaching the page safely

The page speaks plain HTTP. On a network you do not control, the password
and the session can be read in transit, so use one of these:

- **An SSH tunnel.** Leave `PAGE_HOST` blank, set `PAGE_PORT=8090` and run
  `personagent up`. From your own computer:

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  then open the link `personagent up` printed (with `#token=`), or run
  `personagent start --no-browser` on the server to print it again. No
  password is needed: to the page, the tunnel is this computer.
- **Tailscale or ZeroTier.** Both encrypt the traffic between your devices.
  Set `PAGE_HOST=0.0.0.0` (or the server's Tailscale address) and the page
  password, and add the server's Tailscale name to `PAGE_ALLOWED_HOSTS` if
  you use it.
- **A reverse proxy with HTTPS** (Caddy, nginx, a NAS's own). Keep
  `PAGE_HOST=127.0.0.1`, set the page password and list the public name in
  `PAGE_ALLOWED_HOSTS`. A request through the proxy then gets the sign-in
  page, while the link on the server itself still works. With Caddy:

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  With nginx, pass the host and the scheme on:

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  Every caller then comes from the proxy's address, so five wrong passwords
  from anyone pause sign-in for everyone for 15 minutes.

personagent does not terminate TLS or open tunnels itself.

### Keep it running: `personagent service`

```
personagent service install     # write the service and start it
personagent service status
personagent service restart     # after an update
personagent service remove
```

Add `--dry-run` to print the file and the commands without running them.
The service runs `personagent up` for this home with this installation's own
Python, starts it again after a failure, and writes its output to
`<home>/runtime/desktop/service.log`, readable by your user only. It is not
installed while `up` could not stay up: before the setup is finished (unless
the page is set up for another device), with a page that lacks a password,
or under uvx, whose copy is temporary.

On Linux and macOS the service keeps the `PATH` of the terminal you ran
`install` in, so tools started with `uvx` or `npx` are found. If you install
such a program in a new folder later, run `personagent service install` again.

- **Linux:** a systemd user unit, `~/.config/systemd/user/personagent.service`
  (another home gets a suffix), enabled with `systemctl --user enable --now`.
  A user's services stop when the user logs out and start only at login,
  unless lingering is on: `install` runs `loginctl enable-linger`, and when
  that is not allowed it prints the `sudo` command to run. With lingering, the
  service starts at boot. Exit code 2 (setup not finished, a page without a
  password, another personagent on this home) is not restarted. There is no
  system-wide variant: the user unit runs as you, which is the safer choice.
- **macOS:** a LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`,
  loaded with `launchctl bootstrap gui/<uid>`. It runs while you are logged
  in, so on a Mac that serves others turn on automatic login.
- **Windows:** the app's own start at sign-in (the same switch as on the
  App view): personagent opens behind its notification-area icon when you
  sign in. It is not restarted after a failure; `restart` is not available.

### Docker

```
docker compose up -d
docker compose logs personagent      # the page password the first start made
```

`compose.yaml` in the repository runs `ghcr.io/wangkant/personagent` with
the page on port 8090 and the home in the volume `personagent-data`
(mounted at `/data`). Without Compose:

```
docker run -d --name personagent --init --restart unless-stopped \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

First run: open `http://<server>:8090/`, sign in with the password from the
log, paste a model key and connect the platforms; QR codes show on the page.
The image runs `personagent up` as an unprivileged user with
`PAGE_HOST=0.0.0.0` and `PAGE_PORT=8090`. Give `PAGE_PASSWORD` in the
environment to choose your own password; without one, the first start
makes one, saves only its hash in `/data/.env` and prints it once. Any other
setting can be given in the environment too. `docker exec -it personagent
personagent page password` changes the password, and `docker exec
personagent personagent doctor` checks the setup. Map the port as
`127.0.0.1:8090:8090` to keep the page to an SSH tunnel or a proxy on the
same host. A bind mount must be writable by user 1000.

Docker Desktop on Windows and macOS passes every connection to a published
port into the container from one gateway address, so the page sees all
devices as one: five wrong passwords from any device pause sign-in for every
device for 15 minutes. On Linux each device keeps its own address. With
Docker Desktop, keep the port off networks you do not trust: publish it as
`127.0.0.1:8090:8090` and use an SSH tunnel, or reach it through Tailscale.

What a container does not have:

- **The app window, the notification-area icon and the desktop icon.** There
  is no display; the page does all of it.
- **Updating from the page.** The image is updated by pulling a new one:
  `docker compose pull && docker compose up -d`. The update notice says so.
- **The managed AstrBot** works: it needs glibc (the image is Debian), a
  writable home (`/data`) and outbound access to PyPI and GitHub, or their
  mirrors (`PERSONAGENT_MIRROR`). It is downloaded into the volume, several
  hundred megabytes.
- **Your time zone.** A container's clock is UTC. Set
  `PERSONA_TZ_OFFSET_HOURS` (your hours ahead of UTC, such as `8` or `-5`) in
  `compose.yaml` or with `-e`, or the character tells the hour and keeps its
  quiet hours at night by UTC.

The image's health check asks the page's `/health`. Images are published for
amd64 and arm64 with each release, tagged with the version and `latest`.

## What the host must provide

1. **A writable home.** Startup takes a lock at
   `<home>/.personagent.instance.lock`, outside `runtime/`. A read-only home
   fails to start.
2. **One process per home.** A second `personagent run` on the same home
   exits with one sentence saying so.
3. **A free port.** A taken or forbidden port also exits with one sentence.
   Pick another with `--port` or `SERVER_PORT`.

`AGENT_RUNTIME_DIR` must resolve beneath the home, or startup fails. A
relative `PERSONA_FILE` or `PERSONA_CARD_FILE` resolves under the home too,
so a persona kept elsewhere needs an absolute path.

A damaged `memory.json`, `core_memory.json` or `episodes.json` stops the
start with exit code 2 and one sentence that names the file and its `.bak`
copy to put in its place. The damaged file is left untouched.

## Connecting platforms

Add platforms under **Connect apps** on the local page. personagent checks
the credentials against the platform before it saves anything. If the
platform refuses them, the page shows the refusal and keeps nothing.

On a server without a display, connect the platforms personagent connects
itself from a terminal with `personagent connect <platform>`, for example
`personagent connect telegram`. The command performs the same steps and checks
as the page and saves the values in the same form. QQ and WeChat print their
QR code in the terminal, and Twitch prints a link and a code. With
`--no-input` and every value given as an option, it asks nothing and exits
with code 2 when a required value is missing. `personagent up` then starts
personagent with its connected platforms. The user guide describes
[the command and its options](guide.md#connect-a-platform-in-the-terminal).

**Connected by personagent itself.** QQ, personal WeChat, Telegram,
Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat run in one "direct"
process, with no AstrBot and no NapCat. A platform that cannot be loaded is
skipped, and the others still start. The table covers the first four; the
user guide lists [what the other six need and their limits](guide.md#platforms-personagent-connects-itself).

| Platform | What you do | Limits |
|---|---|---|
| QQ (official bot) | Scan a QR code with mobile QQ, which creates a bot or picks one you made. Pasting the AppID and AppSecret is the fallback. | Until the bot is certified, QQ lets it join only groups you own. In a group it receives only messages that @ it, unless the group owner turns on receiving all messages on the bot's profile in that group; until then it cannot join in unprompted. |
| Personal WeChat | Scan with WeChat (Tencent's iLink bot API). | One-to-one chats only. WeChat gives such bots no group messages. |
| Telegram | Paste the token from @BotFather. | |
| Discord | Paste the bot token, with Message Content Intent on. | |

**Through the managed AstrBot.** Every other platform goes through an AstrBot
that personagent downloads, together with its own Python 3.12 runtime, and
runs headless. It has no dashboard and needs no second login. KOOK,
Feishu/Lark (long connection), DingTalk (Stream mode), Slack (Socket Mode,
and the guide link pre-fills the app), WeCom AI bot (long connection),
Mattermost and Misskey ask for one or two values. The Advanced group needs a
public address or other software: WeCom app, WeChat Official Account, QQ
webhook, OneBot v11 (NapCat) and Satori. LINE is not offered.

On both paths, a platform connected from the page or with `personagent
connect <platform>` asks for approval of new chats: the character answers the
admin and the people and groups the admin approved, and anyone else gets one
fixed message with a short code and waits under **Connect apps** or in
`personagent access` (see [Keeping it in check](#keeping-it-in-check)). A home
set up before this version, or a platform switched to **Answer new chats
without approval**, answers every group and DM the platform delivers to the
bot. To limit it, use **Reply only in these groups** on the
page. The page saves it as
`ACCESS_GROUPS`, and `ACCESS_DM_USERS` does the same for private messages;
once either lists an entry for a platform, that platform is restricted to its
entries (see [personagent's own allowlists](#through-an-astrbot-you-already-run)). Ids
arrive as `<platform>:<id>`, for example `qq_official:<openid>`,
`weixin_oc:<id>`, `telegram:<id>` and `discord:<id>`. The official QQ bot
sees openids, not QQ numbers. Connecting a platform directly removes an
AstrBot connection for the same platform.

## Keeping it in check

Everything below is done on the local page. The settings are under
**Character & settings** → **Advanced settings** and apply when you click
**Save advanced settings**. Each control's setting in `.env` is named in brackets; a change
made in `.env` itself takes effect after personagent restarts.

- **Approve new chats.** On a platform listed in
  `ACCESS_APPROVAL_PLATFORMS` (every platform connected from this version
  on), a chat in neither list below gets no reply from the model. A private
  message receives one fixed line with a six-character code, at most once a
  day; an unapproved group hears at most one line a day, and only when
  someone addresses the character. The request waits on **Connect apps**
  with **Approve**, **Decline** and, for a private message, **This is me**,
  which makes the account an admin once you type the code your own chat
  received. On a server, `personagent access` lists the requests and
  `personagent access approve CODE` (or `decline`, `admin`) decides one.
  Approved and declined chats are kept in `approvals.json` in the runtime
  folder, which the running service reads at once; they are added to
  `ADMIN_IDS`, `ACCESS_DM_USERS` and `ACCESS_GROUPS` whether those come from
  `.env` or the environment, and never change them. A declined chat stays
  unanswered whatever the policy. Requests expire after three days; at most
  twenty direct messages and ten groups wait per platform. A platform asks
  only when it is connected for the first time with no decision recorded and
  no chats yet. `personagent access policy <platform> open` (or
  **Answer new chats without approval** on the page) turns approval off for
  a platform.
- **Make yourself the admin.** Send the character one private message, then
  under **Replies, admin and access** click **Choose from recent chats** and click
  **This is me** (`ADMIN_IDS`) next to your account. This is the way on the official QQ
  bot, which sees an openid instead of your QQ number.
- **Reply only in some groups.** In the same list, tick **Reply in this
  group** for each group to keep, or enter the ids under **Reply only in
  these groups** (`ACCESS_GROUPS`). Once one group of a platform is listed, the character no
  longer replies in that platform's other groups. A group that reaches the
  official QQ bot connected by QR code has an id of the form
  `qq_official:<id>`, which QQ itself does not show: mention the bot once in
  that group, then pick the group with **Choose from recent chats**.
- **Pause all replies.** Turn off **Reply to messages** (`AGENT_ENABLED`), the first setting
  under **Replies, admin and access**. The character stays connected and
  replies to nothing until you turn it back on. Saving asks first.
- **Pause some groups only.** Tick **Stay silent here** next to a group in
  the same list, or enter its id under **Stay silent in these groups** (`ACCESS_PAUSED_GROUPS`). The
  character replies to nothing there, not even when addressed, and a
  platform's own bot stays quiet too; it keeps replying everywhere else.
  Messages in a paused group are neither kept nor learned from. Remove the
  group to resume.
- **Reply only when addressed.** Turn on **In groups, reply only when
  addressed** (`CHAT_ONLY_WHEN_CALLED`) under **Speaking and reply style**. In groups the character
  then answers only when someone uses its name, mentions it or replies to
  its message, and never joins in or starts a conversation by itself.
  Private chats are not affected.
- **Let only you teach it.** Turn on **Learn only from the admin's
  corrections** (`REACT_LEARN_ADMIN_ONLY`) under **Learning**. Reactions from anyone not under **Your
  accounts** are still recorded, but nothing they suggest is put into use.
  List your accounts first; with none listed, only corrections made under
  **Chat** on this page teach it.
- **Undo something it learned.** In **Activity**, pick the chat and click
  **Undo** next to the item, or run `personagent learned rollback <id>`.
- **Remove it from a group.** Remove the bot in the platform itself.
  Disconnecting it under **Connect apps** only ends personagent's
  connection; the bot stays a member of its groups.
- **When it is removed or restricted.** A group that removed the bot simply
  sends it nothing more, and there is nothing to reconnect. When the platform
  bans the bot or takes it offline, the connection of a platform personagent
  connects itself stops, and **Connect apps** shows the reason.

## Through an AstrBot you already run

AstrBot, NapCat (OneBot), Koishi (through the
[Satori connector](../integrations/satori/README.md)) and Matrix (through the
[Matrix connector](../integrations/matrix/README.md) and mautrix bridges) are
third-party bridges that personagent works with. None of them is needed for
the platforms personagent connects itself.

AstrBot hands messages to personagent through a plugin in
`integrations/astrbot/astrbot_plugin_personagent/`. The plugin posts each
message to `POST /v1/events` and relays the replies in the response. It also
pulls personagent's outbox (`outbox_enabled`, on by default), so the persona
can speak first wherever the platform lets a bot do that. The plugin README
has the table. The managed AstrBot gets the plugin automatically. For your
own AstrBot, start it once so it creates its data folder (the one holding
`cmd_config.json`, `plugins/` and `config/`), then run:

```
personagent connect astrbot                       # asks, and finds AstrBot's folder itself
personagent connect astrbot <AstrBot data dir>    # asks nothing
```

The command copies the plugin into `<data dir>/plugins/` and writes one
`CONNECTOR_TOKEN` to both `.env` and the plugin config. It sets
`personagent_url` to `http://127.0.0.1:<SERVER_PORT>` unless the plugin
already has a URL it accepts (a loopback URL, tunnels included, or HTTPS).

For an AstrBot on another machine, download `astrbot_plugin_personagent.zip`
from the [latest release](https://github.com/wangkant/personagent/releases/latest)
and upload it under **Install from File** on AstrBot's plugin page. Set its
`connector_token` to the `CONNECTOR_TOKEN` in personagent's `.env`, and set
`personagent_url` to an HTTPS address for personagent (see
[Exposing the endpoints](#exposing-the-endpoints)).

After upgrading personagent, rerun `connect astrbot` or upload the new zip.
AstrBot 4.29 and later replace the installed copy. On older versions,
uninstall it first and leave **Also delete plugin configuration file**
unticked.

Options for `connect astrbot`:

- `--qq` takes `aiocqhttp` out of `excluded_platforms`, and `--no-qq` puts it
  back. With neither, QQ routing stays as it is. `CONNECTOR_QQ_PLATFORMS`
  follows whatever the plugin ends up doing.
- `--platform qq_official|telegram|discord|slack|kook|lark --token <token>`
  also switches that adapter on in AstrBot's own config. Slack also takes
  `--app-token`, and Lark and QQ take `--app-id` and `--app-secret`. An
  adapter entry that already exists keeps its other settings (proxy, base
  URL, polling) and gets only the new credentials.
- `--url https://...` sets an HTTPS address for the plugin to post to.
- `--install` downloads a managed AstrBot instead, and `--start` starts it.

The first run leaves the allowlists empty. A rerun keeps them, along with any
other excluded platforms.

The plugin denies by default. Fill in `groups`, and `dm_users` for DMs, in
AstrBot's WebUI, or answer the questions `connect` asks. DMs are forwarded
once `dm_users` is not empty. The
[plugin README](../integrations/astrbot/astrbot_plugin_personagent/README.md)
lists every key. The managed AstrBot opens each platform you connect with
`<platform>:*`. After the plugin is installed, restart AstrBot or reload
plugins in its WebUI. On the personagent side:

- `CONNECTOR_TOKEN` authenticates each request. The request carries the
  `X-Personagent-Token` header plus an HMAC-SHA256, keyed with the token, over
  `timestamp.nonce.body`, and a replay guard rejects reused nonces. A captured
  request cannot be replayed or altered. The token is also the signing key,
  so keep it out of logs and rotate it if it leaks. It is optional on one
  host and required across hosts.
- `ADMIN_IDS` lists the admin's accounts as `<platform>:<id>`
  (`telegram:12345`, `discord:4242`). A bare id or `qq:<id>` is a QQ number.
  `ADMIN_NAME` sets the admin's name. Every account listed belongs to one
  person, who gets the closer persona in groups and DMs, may manage what the
  bot remembers about a group, and may teach it alone. Through AstrBot, the
  platform is the adapter name AstrBot shows, and `/sid` in a chat shows an
  id.
- `ACCESS_GROUPS` and `ACCESS_DM_USERS` let personagent gate a platform
  itself, in the same `<platform>:<id>` form. Each platform is gated
  separately. A platform with no entries is left to the connector, and a
  single entry restricts that platform to its entries. A turn personagent
  refuses goes back unclaimed, so AstrBot's own model may answer it.
- `ACCESS_APPROVAL_PLATFORMS` names the platforms (AstrBot's adapter names
  here) where the two lists apply even while they have no entries for the
  platform. A chat in neither is held for the admin's approval and claimed,
  so AstrBot's own model stays quiet too; the plugin's `groups` and
  `dm_users` still decide first what reaches personagent.

For AstrBot in Docker or on another host, see
[the user guide](guide.md#bridges-you-run-yourself).

### QQ through NapCat (OneBot)

This path uses a personal QQ account instead of an official bot. You need a
second QQ account in the target groups, not your own (see
[DISCLAIMER.md](DISCLAIMER.md)). It logs in, usually by QR code and in a
session that survives restarts, to a OneBot v11 implementation connected to
AstrBot's `aiocqhttp` adapter. [NapCat](https://github.com/NapNeko/NapCatQQ)
is tested and attaches to the QQ NT desktop client. LLOneBot and Lagrange
are other OneBot v11 implementations. Add that account to each group
yourself: until it is a member, no message from the group reaches the
character.

On the managed AstrBot, add **Advanced > OneBot v11 (NapCat)** on the local
page and point NapCat at `ws://127.0.0.1:6199/ws`. The
[Chinese guide](deploy.zh-CN.md) walks through it step by step. With your own
AstrBot, remove `aiocqhttp` from the plugin's `excluded_platforms`, set
`CONNECTOR_QQ_PLATFORMS=aiocqhttp` (`--qq` does both), and set `QQ_BOT_ID`
(`personagent connect astrbot` asks for it).

**`CONNECTOR_QQ_PLATFORMS` is required here.** Without it, QQ ids arrive
namespaced (`aiocqhttp:123456`) and every conversation looks new. Memory,
history and learned examples are keyed by the bare id, and the ledgers derive
row ids from the conversation id, so the split cannot be repaired afterwards.

Bare ids carry QQ authority, so the QQ entries of `ADMIN_IDS`,
`ACCESS_GROUPS` and `ACCESS_DM_USERS` apply on top of the plugin's
allowlists. A QQ DM must be in `dm_users` *and* come from the admin or an
`ACCESS_DM_USERS` entry. When `ACCESS_GROUPS` lists QQ groups, a QQ group
must be in both. List a platform in `CONNECTOR_QQ_PLATFORMS` only if you
trust its connector with that authority.

**NapCat's HTTP server** (`QQ_ONEBOT_URL`, blank by default) is optional on
this path. personagent also sends messages on its own initiative:

- proactive messages (`PROACTIVE_ENABLED`, off by default);
- the question asked two minutes after a rejection (`REACT_ELICIT_ENABLED`);
- the excuse sent in a group when the model call fails.

These go back through the plugin's outbox while the plugin is pulling it.
When it is not, they go to `QQ_ONEBOT_URL` if the URL is set. Only the sweep
for @-mentions missed while offline needs the server, together with
`QQ_BOT_ID`. The sweep runs at startup and then every 30 minutes. It covers
the QQ groups in `ACCESS_GROUPS` plus any group with traffic since the last
restart, and replays @-mentions under an hour old. With the URL blank,
`personagent doctor` shows the OneBot bridge as "not configured".

**Lost on every connector path** (direct, AstrBot or another connector), with
no setting to bring it back:

- the OCR fallback for images that no vision model described;
- quote lookup through NapCat. Quotes resolve from personagent's own index of
  recent messages, and from the quoted text a connector sends with the quote.

New stickers are collected on every path, as on QQ: from pictures posted in
groups that arrive inline or marked as stickers. A photo that a connector
sends only as a link is not collected.

## More than one platform

Several connectors can run side by side against one personagent, because
each names its platform (`telegram:-1001234`, `matrix:!room:example.org`).
The direct process, AstrBot, Satori and Matrix can all run at once. Do not
bring one chat in through two connectors, or every message arrives twice.
Namespaced ids never collide with a bare QQ number.

Messages nobody asked for reach a platform through a connector that pulls
personagent's outbox. These are proactive openers, the question asked after a
rejection, and the excuse when the model call fails in a group. A DM's excuse
goes back in the response to the request that brought the message.

The direct process and the three connectors here all pull the outbox, on
platforms where a bot may send first. QQ rate-limits an official bot's
unprompted messages, and a person can switch them off. A connector of your
own sends `connector_id`, `reply_handle` and `"capabilities": ["outbox"]`
with its events and long-polls `/v1/outbox` (see
[the connector protocol](connectors.md)). Without such a connector,
personagent speaks only inside the request that brought a message. The
proactive loops skip those conversations, and the question and the excuse
are not sent.

The local page also pulls the outbox, for its own chat only. An event from a
program that does not pull the outbox, such as a coding assistant speaking
in a chat, does not take that chat away from a connector that pulls it (see
[the connector protocol](connectors.md#outbox-post-v1outbox)).

`PROACTIVE_PLATFORMS` limits where the proactive loop may speak first.
`PROACTIVE_PLATFORMS=qq_official` keeps it on the official QQ bot, and `qq`
on QQ through NapCat. `CONNECTOR_OUTBOX_ENABLED=false` turns the outbox off
altogether.

To speak first in a DM without the outbox, your own scheduler (an AstrBot
plugin task, a cron entry) can post a DM event marked `"proactive": true`.
See [Speaking first without the outbox](connectors.md#speaking-first-without-the-outbox).

## Exposing the endpoints

Keep `SERVER_HOST=127.0.0.1` when the connector and personagent share a
machine. A container counts as the same machine only with the host's network
namespace or host networking. The agent started by the local page or
`personagent up` always binds to `127.0.0.1`; the page itself follows
`PAGE_HOST` ([The page from another device](#the-page-from-another-device)). Otherwise:

1. Set `SERVER_HOST=0.0.0.0` (or `--host 0.0.0.0`) and `CONNECTOR_TOKEN`.
   Startup refuses a network bind without the token. It does not require
   `QQ_ONEBOT_SECRET`, but without it the deprecated `/v1/onebot` is off on a
   network bind. Every request to it gets 403 `onebot_disabled`, and the log
   says why once.
2. Put an HTTPS reverse proxy or a private tunnel in front. Every connector
   here posts only to loopback, or to HTTPS with a token set. The AstrBot
   plugin logs anything else as `refusing unsafe personagent_url`, and the
   Satori and Matrix connectors refuse to start.
3. Keep the body byte-for-byte intact, because the signature covers it, and
   keep the clocks within five minutes of each other.

With a credential blank, its endpoint serves only local programs that call
`http://127.0.0.1` or `http://localhost` directly. A request gets 403
`non_local_request` if it has any of the following:

- an `Origin` header;
- a `Sec-Fetch-Site` other than `none`;
- a `Host` other than `localhost`, `127.0.0.1` or `::1`;
- a proxy header: `X-Forwarded-For`, `Forwarded`, `X-Real-IP`,
  `CF-Connecting-IP`, `Via`, `X-Forwarded-Host`, `X-Forwarded-Proto`,
  `X-Forwarded-Port`, `True-Client-IP`, `X-Client-IP` or
  `X-Original-Forwarded-For`.

A proxy on the same host that adds none of these still looks local. Set
`CONNECTOR_TOKEN` (and `QQ_ONEBOT_SECRET` if you use `/v1/onebot`) before you
add any proxy or tunnel, even on one host.

## Health endpoints

- `GET /health` is free and open, and calls nothing.
- `GET /health/details` probes the upstream services (cached for 60 s). With
  `CONNECTOR_TOKEN` blank, it answers local requests only. With a token set,
  it answers **only** requests carrying a matching `X-Personagent-Token`
  header, even from loopback. It returns 503 when a critical probe fails or
  cannot run. The critical probes are the chat models, and the OneBot bridge
  when QQ uses the direct OneBot ingress (`QQ_BOT_ID` and `QQ_ONEBOT_URL` set,
  `CONNECTOR_QQ_PLATFORMS` not set).
- `personagent doctor [--json]` runs the same probes plus the settings check,
  and exits non-zero in the same case. When the last update check is a day
  old, it also asks pypi.org for the newest version
  (`UPDATE_CHECK_ENABLED=false` skips that).

## Costs

- **Probes spend credit.** `personagent doctor` and `/health/details` send one
  tiny chat completion for each job they check, not one for each model:
  private replies, group replies, the web search decision and the reaction
  judge (while `REACT_LEARN_ENABLED` is on) send one each, even when they
  share a model. With the default settings that is four requests to
  `LLM_MODEL` on every run. On a free model they count toward the daily
  limit, which is 50 requests on OpenRouter's free models, and the model-use
  tally below does not include them. Learning decisions (while
  `PROMOTE_JUDGE_ENABLED` and `PROMOTE_AUTO_ENABLED` are on) and the review
  of its own replies (while `EVOLVE_AUTO_ENABLED` is on) send one more each
  only when no reply, reaction or learning check before them has asked the
  same model. Self-review (while `EVAL_ENABLED` is on) and vision, when it is
  set up, send one each. A run also sends one embedding if `EMBEDDING_MODEL`
  is set, and one Tavily search if `TAVILY_API_KEY` is set. `/health` and the
  settings and ledger checks are free.
- **Model use is counted.** Every model request is tallied per model and per
  day from the usage the provider reports, with the cost where the provider
  reports it. `personagent doctor` prints today and the last 7 days, and the
  App view of the local page shows the same. The tally file is written in the
  background, at most every 5 seconds and once more at shutdown. A request is
  one model call, and one message usually leads to several; the App view also
  splits today's requests by purpose. A forced stop, such as quitting the app on
  Windows, can lose the counts of the last 5 seconds.
- **Learning and memory.** The character's own learning decisions cost one
  call each on `PROMOTE_JUDGE_MODEL`, at most `PROMOTE_JUDGE_BATCH` every
  `PROMOTE_JUDGE_INTERVAL_S`. Memory consolidation costs one call per stretch
  of a chat on `LLM_JUDGE_MODEL`, at most 16 per chat and
  `MEMORY_CALLS_PER_DAY` (40) for all chats together each day.
  `PROMOTE_JUDGE_ENABLED=false` and `MEMORY_CALLS_PER_DAY=0` turn them off.
- **The scripts in `tools/`** differ. Some are free and some call a model.
  The table in [tools.md](tools.md) says which.
- **`personagent eval`** calls the model for every case, except in the
  `memory` suite, which runs offline with scripted answers. The persona and
  learning suites also need a second model as judge (`BENCH_JUDGE_MODEL`).
- **Memory.** Past 256 namespaced (non-QQ) conversations, the least recently
  active idle one is dropped from memory and loses its pending reactions.
  Its unconsolidated messages are consolidated first, and its recent
  messages stay in `runtime/recent.json` for 72 hours unless
  `MEMORY_KEEP_RECENT=false`. Facts, events, core notes and ledgers stay. A
  conversation in the middle of a request is never evicted. Long-term
  memories are loaded from disk at startup and are not bounded by this cap.
- **Disk.** The evidence log and candidate ledger in `runtime/` are
  append-only and never truncated. `personagent doctor` flags either one past
  50 MB (`LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES`). The
  memory files stay small: `recent.json` keeps chats active in the last 72
  hours, and `memory_trash.jsonl` keeps removed items for at most 30 days.
  Before the first change of each day, `memory.json`, `core_memory.json` and
  `episodes.json` are copied to a file of the same name ending in `.bak`,
  and the first start of this version keeps the old memory file as
  `memory.json.pre-v2`. After **Forget this chat** or a forget asked for in
  chat, the `.bak` copies are written again from the current files and
  `memory.json.pre-v2` loses what was forgotten, so no copy of the memory
  files keeps it; a backup made earlier still does, and so does the page's
  own chat (`runtime/desktop/browser-chat.json`) until **New chat** or
  **Forget this page's chats**, except what a forget asked for in that chat
  removed from it. Back up `runtime/`, because it holds
  everything the bot has learned and remembers.
- **Chat record.** Each chat's record in `runtime/log/` keeps its lines for
  `MEMORY_LOG_DAYS` (30) days and at most 5,000 lines, and is pruned once a
  day. It has no `.bak` copy, is never put in a backup, and every kind of
  forgetting reaches it. A backup does hold `recent.json` and
  `pending_reactions.json`, which keep recent chat text. Reviewing facts against it rides on consolidation
  calls, and a quiet chat gets at most one review-only call a day, inside
  `MEMORY_CALLS_PER_DAY`.

## When the bot goes quiet

The causes are listed with the most common first. When the local page runs
the agent, [Activity](guide.md#activity) shows whether messages arrive
and why it stayed quiet. On a server, read the service log, and use
`personagent learned` for what it has learned.

If no chat platform is connected and you use only the local page or
`personagent chat`, start with [Troubleshooting](guide.md#troubleshooting) in
the user guide instead.

1. **Nothing reaches it.** On the local page, check that the platform is
   listed as connected, and read `runtime/desktop/direct.log` or
   `astrbot.log`. The QQ official bot must be in the group, and QQ decides
   which group messages it receives. A personal WeChat bot never receives
   groups. In an AstrBot you run, fill in the plugin's `groups` (and
   `dm_users` for DMs), and for NapCat take `aiocqhttp` out of
   `excluded_platforms`. The Satori and Matrix connectors have their own
   allowlists in their `.env`. See their READMEs. In this case the chat
   never appears in Activity.
2. **The agent is off.** The `agent:` line of the `personagent run` banner
   reads `OFF:`, followed by the reason and the fix. With no `LLM_API_KEY`,
   add a key on the local page (or set `LLM_API_KEY`) and restart. With
   `AGENT_ENABLED=false`, set it to `true` in `<home>/.env` and restart. Until
   then every event gets `owned: false`, and the first one logs a single
   ERROR line with the same advice.
3. **AstrBot's own model answers instead.** The plugin fell back because the
   request failed, personagent turned the message away (item 5), or the
   agent is off (item 2). AstrBot's log shows `refusing unsafe
   personagent_url`, `agent refused the request (403): <message>` (or another
   status, see the table below), or `timed out waiting for the agent`.
   `timeout_s` must cover the debounce and the turn's model calls, and also
   the turn that was thinking when the message arrived. A turn's model calls
   share 1.5 × `LLM_TIMEOUT_S`, in a group and in a DM alike, so keep
   3 × `LLM_TIMEOUT_S` under it. Its default (420) covers the agent's
   default (3 × 120 = 360 s). Raise it when you raise `LLM_TIMEOUT_S`.
4. **It was not called.** In a group it answers its name (`PERSONA_NAME`) or
   an @. Otherwise it waits for enough conversation (`CHAT_TRIGGER_COUNT`, 30
   messages by default) and may still pass. From 02:00 to 07:00 in its time
   zone, it mostly stays out of chats it was not called into. The time zone
   is `PERSONA_TZ_OFFSET_HOURS`. Left blank, it is UTC+8 when `AGENT_LANG` is
   `zh` or `zh-TW` and this machine's offset otherwise. A group message that
   arrives more than 10 minutes after it was sent, within two minutes of its
   platform's first message since the start, is a backlog: it is kept as
   context and not answered, and the service log says so. Activity shows the reason for each
   recent turn. To watch the same decision offline, run
   `personagent chat --trigger 4`.
5. **personagent's allowlists.** `ACCESS_GROUPS` and `ACCESS_DM_USERS` apply
   on every path, and a bare-id QQ DM also needs the admin or an entry. A
   message they turn away goes back unclaimed, so through AstrBot its own
   model may answer it. personagent logs each refused conversation once, at
   INFO, with the setting that refused it. On a platform listed in
   `ACCESS_APPROVAL_PLATFORMS`, a chat in neither list waits for approval
   instead: `personagent access` lists it, and the log says "waiting for the
   admin's approval".
6. **The model call fails.** A rejected key (401 or 403) or an empty balance
   (402 or an exhausted quota) logs one ERROR line naming the provider host
   and the setting to fix. Run `personagent doctor`. It sends a few tiny
   requests (see [Costs](#costs)) and shows each status, which also catches a
   wrong `LLM_BASE_URL` or `LLM_MODEL`. When the main model times out or the
   connection drops and `LLM_FALLBACK_MODEL` names a different model, the
   call moves to the fallback at once, so the turn is still answered within
   its time budget. An error that a provider sends inside a normal response,
   such as OpenRouter's upstream failures, is handled like the matching HTTP
   error. While the model is down, the persona sends a short in-character
   excuse when it is called, at most once per conversation every five
   minutes; Activity shows the turn as "the model did not answer".
7. **A misspelled setting.** The startup log and `personagent doctor` list every key that
   `.env.example` does not know, and any value that starts with `#`.
8. **A BOM on `.env`.** The first setting's name carries the BOM and never
   reaches the process. Startup
   and `personagent doctor` report it. Re-save the file as UTF-8 without a
   BOM.
9. **`QQ_BOT_ID` unset or wrong with NapCat.** Through AstrBot, @-mentions
   still work, but the missed-mention sweep matches on it. On the direct
   OneBot ingress an @-mention is never recognised. The bot starts cleanly,
   logs nothing, and never answers one. `personagent doctor` warns when
   `QQ_BOT_ID` is empty and other QQ settings are set. The official QQ bot
   does not use it.
10. **It answers, but has forgotten what it learned.** Either NapCat QQ is
    arriving without `CONNECTOR_QQ_PLATFORMS=aiocqhttp`, or `PERSONA_NAME` or
    `PERSONA_VERSION` changed, which starts a new character. The log warns
    when the old character's promoted material is refused as a whole. Editing
    `persona.txt`, including in the page's Persona box, does not start a new
    character. Its revisions under one `PERSONA_VERSION` share a learning
    scope (`runtime/persona_lineage.json`). To fold in rows learned under a
    persona hash the lineage does not list, run
    `personagent learned lineage adopt <hash>`, then
    `personagent learned rebuild`. The hash is in the candidate's scope in
    `personagent learned show <id>`. Moving `AGENT_LANG` between Chinese and any
    other language also switches to the other learned files in `runtime/`.

If none of these is the cause,
[open an issue](https://github.com/wangkant/personagent/issues/new/choose):
"Bug report" when something does not work, "Question" when you are not sure
it is a bug. Include the output of `personagent doctor`, and check it for
keys and account ids before you paste it.

Errors from `/v1/events` are listed below. The AstrBot plugin logs the
message, and `code` is the stable field a client can branch on.

| Status | `code` | Message in AstrBot's log | Cause |
|---|---|---|---|
| 403 | `unauthenticated` | authentication required | no `CONNECTOR_TOKEN`, and the caller is not on this machine |
| 403 | `non_local_request` | no credential is configured; only local requests accepted | no `CONNECTOR_TOKEN`, and the request came through a browser, a proxy or another host name |
| 403 | `invalid_envelope` | invalid request envelope: … | missing or wrong token, headers or signature, clocks over 5 min apart, a reused nonce, or a full replay guard (`connector replay guard full` in the agent's log) |
| 403 | `stale_event` | stale or invalid sent_at | `sent_at` differs from now by more than `CONNECTOR_MAX_EVENT_AGE_S` (24 h), including future or millisecond timestamps |
| 400 | `invalid_schema` | invalid event schema: … | a required field is missing: `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at`, and `conversation_id` for groups |
| 400 | `client_disconnected` | client disconnected | the caller hung up while sending |
| 408 | `body_timeout` | request body not received in time | the body took more than 30 s to arrive |
| 413 | `body_too_large` | request body too large | over `SERVER_MAX_BODY_BYTES` (8 MB), usually an inline image |
| 429 | `capacity_exceeded` | webhook capacity exceeded | over `CONNECTOR_MAX_INFLIGHT` turns in flight; retry after 3 s |

## Legacy: the direct OneBot ingress

NapCat's webhook can still post events to `POST /v1/onebot`, and personagent
replies through `QQ_ONEBOT_URL`. This route is deprecated and stays through
1.x. Use the official QQ bot connection instead, or NapCat through AstrBot
with `CONNECTOR_QQ_PLATFORMS=aiocqhttp`. The route warns once at first use
and marks every response `Deprecation: true`.

To move to NapCat through AstrBot, add OneBot v11 (NapCat) on the local page,
or run `personagent connect astrbot <AstrBot data dir> --qq` for your own
AstrBot and fill in the allowlists. Point NapCat's WebSocket client at it,
and turn off NapCat's HTTP client (keep its HTTP server). Memory and learning
carry over, because `CONNECTOR_QQ_PLATFORMS` keeps the ids.

If you still run the legacy route:

- Set up both directions as
  [NapCat's documentation](https://napneko.github.io/) describes. You need an **HTTP server** at
  `QQ_ONEBOT_URL` for sending, and an **HTTP client** posting to
  `http://127.0.0.1:8080/v1/onebot` (`SERVER_HOST`, `SERVER_PORT`).
  `QQ_ONEBOT_URL` is blank by default, so write it in `.env`. Without it the
  bot receives but never replies. Preflight and `personagent doctor` warn
  when this route looks configured (`QQ_BOT_ID` or `QQ_ONEBOT_SECRET` set,
  `CONNECTOR_QQ_PLATFORMS` empty) and `QQ_ONEBOT_URL` is blank.
- If NapCat is on another machine, set `QQ_ONEBOT_SECRET` to the HTTP
  client's `secret`. Otherwise anyone who can reach the port can forge
  events. Bodies must then carry `x-signature: sha1=<hex>` (403
  `bad_signature`), and events timestamped more than five minutes off get
  403 `stale_event`. Without the secret, the route answers only programs on
  this host, and on a network bind it is off (403 `onebot_disabled`).
- With AstrBot on the same account, keep `aiocqhttp` in
  `excluded_platforms`, or every message arrives twice.

Check sending with `curl http://127.0.0.1:3000/get_login_info`. Check
receiving by watching personagent's log while you message the bot in a group.
