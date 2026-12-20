# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately, not in a public issue.

Use GitHub's private vulnerability reporting. Open the
[Security tab of wangkant/personagent](https://github.com/wangkant/personagent/security),
choose "Report a vulnerability", and describe what you found. Include the
version (`personagent --version`, or `uvx personagent --version` if you run
it with uvx and did not install it), how you installed it, which connector
you use, and the smallest set of steps that reproduces the problem. Do not
include real API keys, tokens or chat logs.

Expect a reply within about a week.
A confirmed problem is fixed in a patch release and credited in the
advisory and the CHANGELOG, unless you prefer not to be named. Please allow
reasonable time for the fix to ship before you publish details.

## Supported versions

| Version | Supported |
|---|---|
| 1.x (the latest release) | yes |
| 0.x | no |

## What is in scope

The surfaces below carry the security-relevant behaviour. A way around any
of them is a vulnerability.

- **The connector token and signatures.** `POST /v1/events` and
  `POST /v1/outbox` require `CONNECTOR_TOKEN` as a bearer header and an
  HMAC-SHA256 over `timestamp.nonce.body`. The server refuses timestamps
  more than five minutes from its clock, and events whose `sent_at` is
  older than `CONNECTOR_MAX_EVENT_AGE_S`.
- **The replay guard.** Each nonce is accepted once. The guard persists to
  disk, so a replay is still refused after a restart inside the window.
- **Local-only endpoints.** With no credential set, the endpoints answer
  only programs on the same machine. The server refuses a request that
  carries `Origin`, a `Sec-Fetch-Site` other than `none`, a foreign `Host`,
  or a proxy header. The proxy headers include `X-Forwarded-For`,
  `Forwarded`, `Via`, `X-Real-IP` and the others listed in
  [docs/deploy.md](../docs/deploy.md#exposing-the-endpoints). This keeps
  web pages and tunnels from reaching the endpoints. A blank `SERVER_HOST`
  means `127.0.0.1`. A network bind (`SERVER_HOST=0.0.0.0`) will not start
  without `CONNECTOR_TOKEN`. On such a bind the deprecated `/v1/onebot`
  route is off (403 `onebot_disabled`) unless `QQ_ONEBOT_SECRET` is set.
- **The SSRF guard.** Every fetch of a link, share card or image goes
  through one guard. It allows public addresses only, checks every address
  a name resolves to, and checks redirects at each hop.
- **The local page.** `personagent start` serves it on 127.0.0.1 unless
  `PAGE_HOST` says otherwise. From this computer, its API requires the
  token in the link the command opens, which is new on each run, and
  refuses an `Origin` other than the page's own. A request that names a
  host other than `localhost`, `127.0.0.1` or `::1`, or that carries a
  forwarding header, does not count as from this computer: it is refused,
  or, once a page password is set, has to sign in as another device does.
  The page sends a strict content security policy.
- **The page from another device.** `PAGE_HOST`, `PAGE_PORT`,
  `PAGE_PASSWORD` and `PAGE_ALLOWED_HOSTS` let the page listen beyond the
  computer; see
  [The page from another device](../docs/deploy.md#the-page-from-another-device).
  It will not start there without a password of at least 12 characters, 5
  of them different. Until it gives the password, a caller that is not
  this computer gets the sign-in page in place of the page, and no `/api/`
  call is answered. The page's own scripts, styles, text and shipped
  portraits hold no data and are served without it, as is `/health`, which
  says only that the page answers. The session cookie is HttpOnly
  and SameSite=Strict, lasts 7 days, and ends when the password changes or
  personagent restarts. The API accepts a session only with the page's own
  header, refuses requests from another site (`Origin`, `Sec-Fetch-Site`),
  and answers only to an address typed as numbers, this computer's own
  name or a name in `PAGE_ALLOWED_HOSTS`. Each wrong password waits a
  second, five from one address within 15 minutes shut that address out
  for 15 minutes, and two passwords are checked at a time.
  `personagent page password` saves only a hash. What acts on the computer
  itself is refused to another device: opening a folder, the desktop icon,
  start at sign-in, the app window, quitting, updating, saving a character
  card to a folder, connecting a coding assistant or an AstrBot folder, and
  adding an MCP server that is a program or sits at a local address.
- **Approval of new chats.** On a platform listed in
  `ACCESS_APPROVAL_PLATFORMS`, a direct message from someone who is neither
  an admin nor listed, and a group that is not listed, get no model request
  until the admin approves the chat. A declined chat stays unanswered.
  Making an account the admin from the page needs the code that was sent to
  that account's own chat. Getting a model request, an approval or admin
  rights without the admin's decision is in scope.
- **Tools from MCP servers.** A tool is offered only for a message from
  someone allowed to cause its use: the admin only, which is how every tool
  starts, or anyone the character answers. A server program starts without
  personagent's own settings and without any environment variable named
  like a key, token, secret or password. The `env` and `headers` values in
  `mcp.json` are secrets, never logged and never returned to the page.
- **The OpenAI-compatible API.** `GET /v1/models` and
  `POST /v1/chat/completions` are off unless `CHAT_API_ENABLED` is on.
  With `CHAT_API_KEY` set, every call needs it as a bearer header. With it
  blank, only programs on the same machine may call, judged as the
  local-only endpoints above are, and a network bind will not start.
- **The Activity API.** The agent service serves no page. `GET /` answers
  a plain-text note, and the JSON API under `/api/dashboard/` feeds the
  local page's Activity view. Every call needs the
  `X-Personagent-Dashboard-Token` header with the token stored owner-only
  in `<runtime>/dashboard.token`, which the service creates when it starts.
  No link, query string or cookie carries the token. `CONNECTOR_TOKEN` does
  not open the API. A request that a browser marks as cross-site or
  same-site is refused. Changes need a POST with `X-Personagent-Dashboard:
  1`, `Content-Type: application/json` and, when an `Origin` is sent, the
  service's own origin. Responses carry a strict content security policy,
  never include a value whose name ends in `_KEY`, `_TOKEN`, `_SECRET` or
  `PASSWORD`, and mask credentials in the URLs of the startup checks. The
  local page reads the token file on the same machine and calls the API
  from its own process, so the token never reaches the browser.
  `DASHBOARD_ENABLED=false` removes the API.
- **Secrets in the home folder.** API keys, tokens and the page password
  live in `.env`; `personagent page password` stores the password as a
  hash. The credentials of the platforms personagent connects itself live
  in `platforms/direct.json`, and the secrets of MCP servers in `mcp.json`.
  The files are made owner-only where the operating system allows it.
  Anything that leaks them to a log, a response, a connector or another
  user is a vulnerability.
- **The AstrBot plugin**, which passes AstrBot's messages to personagent.
  It refuses plain `http://` to anything but loopback, and delivers outbox
  messages only to conversations it has seen itself.
- **What it learns.** Planting an instruction or a memory in the bot from a
  chat without the corroboration the learning rules require is in scope.
  So is making a change that the ledger cannot undo.

## What is not

- A model saying something wrong or rude.
- Account restrictions that a chat platform applies because of a
  connector. See [DISCLAIMER.md](../docs/DISCLAIMER.md).
- Anything that requires control of the machine or of `.env`, or a
  connector that already holds the token.
- Denial of service by a connector that holds the token.
- Flaws in a chat platform's API, in third-party bridges such as AstrBot,
  NapCat, Koishi or mautrix, in an MCP server you added, in a model
  provider or in another dependency. Report those upstream.

## Running it safely

Read [Exposing the endpoints](../docs/deploy.md#exposing-the-endpoints)
before you make the service reachable from another machine, and
[Reaching the page safely](../docs/deploy.md#reaching-the-page-safely)
before you open the page to another device: the page speaks plain HTTP, so
the password needs a tunnel or HTTPS in front on a network you do not
control. The guide's [privacy section](../docs/guide.md#privacy-and-consent)
says what to keep private.

personagent asks PyPI whether a newer release exists at most once a day.
The request carries only the version number. Set
`UPDATE_CHECK_ENABLED=false` in `.env` to turn the check off.
