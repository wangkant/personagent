# Contributing

Thanks for taking a look. Bug reports, questions and suggestions are all
welcome, and none of them needs a clone or any code. Most of the work in
this project is in the prompt and the learning design, so when the bot said
the wrong thing, a report that quotes its reply is the most useful one you
can make.

- To report, ask or suggest, read
  [Reporting a problem, asking or suggesting](#reporting-a-problem-asking-or-suggesting).
- To change something yourself, read
  [A small first contribution](#a-small-first-contribution), then
  [Getting set up](#getting-set-up).

## Reporting a problem, asking or suggesting

Open an issue with one of
[the four forms](https://github.com/wangkant/personagent/issues/new/choose).
[SUPPORT.md](SUPPORT.md) says what to check first and which form is for
what. What makes each one useful:

- **Bug report**, when something does not work: the output of
  `personagent doctor`, or the result of the check in **Settings** >
  **General** on the page, and the steps that led there.
- **Persona report**, when the bot said the wrong thing: its reply, copied
  exactly, the lines before it, and what a person would have said.
- **Feature request**, for something it does not do yet: the situation you
  were in, more than the solution. One request per issue.
- **Question**, for anything else: what you are trying to do and what you
  tried or read.

[Privacy](#privacy) says what never to paste. A vulnerability is reported
privately, as [SECURITY.md](SECURITY.md) describes. The
[code of conduct](CODE_OF_CONDUCT.md) applies everywhere in the project.

### Reporting a persona bug

Use the "Persona report" issue form. It asks for three things:

1. The last few context lines, with names and IDs redacted.
2. What the bot replied.
3. What a real person would have said instead.

The form also asks for the persona excerpt and the model, because both
change what a reply looks like. The fix is usually a sentence in
`persona_agent/prompts.py` that holds for every character, or one in the
persona itself.

## A small first contribution

These changes need no knowledge of the learning layer and are quick to
review:

- **A wording fix in a translation.** The pages are under `docs/`. The
  page's sentences are in `persona_agent/static/welcome/i18n/`, one
  file for each of the ten languages. The sentences the program prints are
  in `persona_agent/locales/<code>.json` and
  `persona_agent/locales/terminal/<code>.json`; their English and Simplified
  Chinese stand next to each other in the code that prints them, apart from
  `persona_agent/locales/terminal/zh.json`. The `langs.py` row under
  [Code layout](#code-layout) says what each of the terminal files holds.
  `python tools/locale_gaps.py` lists what a language in
  `persona_agent/locales/` still lacks.
- **A correction to the docs.** Change the fact in the English page and in
  every translation of it. [Documentation](#documentation) says where each
  one is.

For anything that changes behaviour, open an issue first, so the approach is
agreed before you write it. A pull request from a fork runs the same CI as
any other, and CI needs no secrets or API keys. The first run of a
first-time contributor waits until the maintainer approves it, so checks
that show as waiting for approval on a first pull request are expected.
The pull request template lists what to run and tick.

## Getting set up

```bash
git clone https://github.com/wangkant/personagent.git
cd personagent
python -m venv .venv
. .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python -m persona_agent           # opens the page
python -m persona_agent chat
```

`python -m persona_agent init --terminal` asks the setup questions in the
terminal instead of opening the page. In a clone, the personagent folder is the
clone itself. `.env`, `persona.txt`, `runtime/` and `platforms/` sit next to
`persona_agent/` and are gitignored. On Windows you can double-click
`start.bat` instead. It creates `.venv`, installs the package and starts it.

`personagent chat` is a simulated group chat. It runs the persona, the reply
triggers, the speak-or-stay-quiet gate, example retrieval, generation, the
check for unusual characters, the output filters, memory commands and learning from
reactions, in the same order as a live turn. It skips the allow lists, the
debounce and real delivery, and turns off vision. It is the fastest way to
reproduce a persona bug. Type `/why` to see why it spoke or stayed quiet.

## Running the tests

With the venv active, run the checks CI runs:

```bash
python -m pytest -q
ruff check . --select F401,F811,F821,F841
python -m compileall -q persona_agent tools tests integrations
```

The suite takes about a minute and needs no network or API key, because the
tests stub the model and the transport. Run these before you open a PR.

The ruff line catches dead and undefined names.

CI (`.github/workflows/ci.yml`) runs on every pull request to `main` and
every push to it. It runs the suite on Python 3.10 to 3.14 on Linux and on
3.12 on Windows. Its `package` job, on Linux and Windows, builds the wheel
and the sdist, runs `twine check --strict`, installs each into a clean venv
outside the checkout, and runs `tools/package_smoke.py` and
`tools/welcome_smoke.py` against the installed command. Its `docker` job
builds the image and runs `tools/docker_smoke.py` against it. Its
`installer` job runs `install.sh` on Linux and macOS and `install.ps1` on
Windows, with the checkout standing in for the PyPI release. CI compiles
`.`. Locally, name the directories instead so compileall skips `.venv`.

A second workflow, `Window` (`.github/workflows/window.yml`), opens the app
window on Linux, macOS and Windows with `tools/window_smoke.py`. It runs on
a push to `main` that touches the page, the window or the services, and not
on pull requests.

One file, or one test, for a fast loop:

```bash
python -m pytest tests/test_outbox.py
python -m pytest tests/test_outbox.py -k long_poll
```

### The package smoke tests

`tools/package_smoke.py` checks, offline, that an installed `personagent`
command works with no checkout around it. In a throwaway folder it runs
`--version`, `init --no-input`, `chat` against a stand-in model, `run` with
`GET /health`, and `doctor --json`. `tools/welcome_smoke.py` opens the
installed page, saves a key, chats and exits, using only localhost.
Run both after you change packaging, the CLI, the page or the files a
wheel ships. Pass the version in `pyproject.toml` to `--version`:

```bash
python -m pip install build
python -m build
python -m venv /tmp/smoke-env
/tmp/smoke-env/bin/python -m pip install dist/*.whl     # Windows: Scripts\python.exe
python tools/package_smoke.py --personagent /tmp/smoke-env/bin/personagent --version X.Y.Z
python tools/welcome_smoke.py --personagent /tmp/smoke-env/bin/personagent
```

`--skip init` leaves that step out of the package smoke test. The other
steps (`version`, `chat`, `run`, `doctor`) can be skipped the same way, and
the flag can be repeated.

### Writing a test

- A test is a module-level `test_*` function in `tests/test_*.py`. pytest
  finds it, so there is nothing to register.
- The pytest settings in `pyproject.toml` put the repo root and `tools/` on
  the import path, so tests import `persona_agent` and the CLI tools the way
  a deployment does.
- `tests/conftest.py` provides the `tmp` fixture, a scratch directory per
  test. It also runs each `async def` test on its own event loop, and skips
  the 5 s bare-call debounce unless a test is marked `bare_call_wait`.
  pytest is the only test dependency.
- `tests/helpers.py` has `check(name, cond, detail)`, which asserts and
  names the property that failed. Use it or a plain `assert`.
- `isolated_agent(tmp, **settings)` in `tests/helpers.py` builds a real
  `Agent`. A suite's own `make_agent()` passes only what differs, such as
  the persona name, admins, a NapCat URL or stubs.

**Tests must never write the repo's real state files.** Everything mutable
lives under `runtime/`, and a relative state-file setting such as
`MEMORY_FILE=memory.json` resolves there. `isolated_agent()`
redirects every state file into `tmp`. With `seeds=True` it also ignores
the example files of the checkout's own `data/`.

The evidence log, the candidate ledger, both promoted views and the persona
lineage all live next to `examples_file` (`Agent.learning_dir`), so
redirecting the example pool moves the whole learning layer. Put any new
learned state in that directory, not under `ROOT`.

## The learning path: evidence, candidates, promotion

These terms have exactly these meanings in code, tests and docs. Keep them
distinct in a PR.

- **Evidence**: an append-only record of something that happened in a
  conversation. A reaction is evidence. It carries no authority.
- **Candidate**: a versioned, proposed behaviour change produced by
  adjudicating evidence. Inert until promoted.
- **Promotion**: granting a candidate authority to affect future behaviour.
- **Rollback / supersession**: removing that authority later, without
  erasing history.

The design enforces two rules.

1. **Nothing in the automatic path writes a retrieval pool.** It records
   evidence, proposes a candidate, and asks `promotion.decide`. If your
   change appends to `examples_file` or `feedback_file` from the agent, it
   is in the wrong layer.
2. **A single automatic signal must never permanently change behaviour.**
   Promotion needs at least two distinct compatible events, at least one of
   them strong. `PROMOTE_MIN_EVENTS` and `PROMOTE_MIN_STRONG` can raise those
   floors but not lower them. A new signal source belongs in
   `evidence.classify_strength`, with a written reason for its class. "The
   admin said so" is not a substitute for being the person the reply was
   aimed at.

Both logs are append-only. To correct a mistake, append a lifecycle event.
Never edit a row.

## Code layout

`Agent` (`agent.py`) builds the runtime state. It is composed from mixins,
one per concern, and calls the pure modules below by name. Deciding whether
to speak, building the prompt and retrieving what goes into it are separate
modules, so each can be read, tested and replaced on its own.

The entry points:

| Entry | What it is |
|---|---|
| `personagent` (`persona_agent/cli.py`) | The command. `COMMANDS` in `cli.py` is the list of subcommands, with the module each one runs, and `personagent --help` prints it. With no subcommand it runs `start` when a person is at the terminal, and prints the help otherwise. Each subcommand imports its module only when it runs, so `--home` is in the environment first. Also `python -m persona_agent` |
| `persona_agent/welcome.py`, `static/welcome/` | The page `personagent start` opens, on 127.0.0.1 unless `PAGE_HOST` says otherwise: Chats, People, Character, Chat apps and Settings, with its JSON API. It consists of plain ES modules and needs no build step: `index.html` is the frame, `js/app.js` starts it, `js/views/` has one module per view, `css/` one style sheet per view beside `base.css` and `frame.css`, `i18n/<code>.json` holds the texts, and `signin.html` is the password page. It reads the agent service's `/api/dashboard/` with the token in `<runtime>/dashboard.token`, or the files of the home while the character is stopped. A second `start` reuses an open page. `static/figures/` holds the characters as the page and an exported character card show them, one folder with their poses each, and has its own `LICENSE.md`; `static/characters/` keeps only the licence of the portraits of 1.4.0 to 1.6.0. The images at the top of `static/` are illustrations the READMEs of earlier releases still link to; the wheel leaves them and `static/characters/` out |
| `persona_agent/pagechat.py` | The page's own chat with the character: what was said in it, the pictures, and the way to the character and back |
| `persona_agent/panels/` | The page's API by subject, one module each: chats, people, memory, settings, approvals, character cards and others. `settings.py` saves every setting of the page in one request, all of it or nothing. A module adds its routes with `mount(app, workspace, body)` |
| `persona_agent/window.py` | The page in a window of its own, drawn by pywebview: WebView2 on Windows, and what the `app` extra finds on macOS and Linux. Without it, `start` falls back to the browser |
| `persona_agent/pageaccess.py` | The page from another device: where it listens (`PAGE_HOST`, `PAGE_PORT`), the password that guards it there, the sessions of the callers that signed in, and `personagent page password` |
| `persona_agent/connections.py` | The catalog of platforms the page can connect, and which go direct or through the managed AstrBot |
| `persona_agent/direct/` | The ten platforms personagent connects itself, one module each: QQ official bots, personal WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat. They run in one process (`python -m persona_agent.direct`), with credentials in `platforms/direct.json`, and `base.py` holds what they share. `persona_agent/direct_setup.py` is the sign-in, the check with the platform and the saving that the page and `personagent connect <platform>` share |
| `persona_agent/astrbot_install.py` | The managed AstrBot for every other platform: downloaded into the personagent folder on its own Python 3.12, run headless with no dashboard |
| `persona_agent/services.py` | The processes the page or `up` starts (agent, direct, managed AstrBot): they end with it, and what a crashed run left is stopped at the next start |
| `persona_agent/service.py`, `shortcut.py` | `service` keeps `personagent up` running after a reboot: a systemd user unit on Linux, a LaunchAgent on macOS, the app's own start at sign-in on Windows. `shortcut` puts the icon on the desktop and in the Start menu, on Windows only |
| `persona_agent/home.py` | Where a deployment lives (`AGENT_HOME`, the checkout, the working folder, `~/personagent`) and where shipped files are found. Stdlib only |
| `persona_agent/server.py` | The FastAPI service: `/v1/events`, `/v1/outbox`, `/health`, the deprecated `/v1/onebot`, startup checks. `personagent run` starts it |
| `persona_agent/setup_wizard.py` | `init --terminal` and `connect`: the terminal questions in the language of the install, the key test, the handshake with an AstrBot you already run. `openrouter_signin.py` is the sign-in with OpenRouter that hands back a key |
| `persona_agent/character.py`, `charcard.py`, `drafting.py` | `character`: a Tavern character card (V1, V2 or V3, as PNG, JSON or CHARX) read into a personagent folder or written out of it, and a persona drafted from a sentence or two by one model request. Card text is untrusted: sizes are bounded, and nothing a card names is fetched or run |
| `persona_agent/approvals.py` | `access`: new chats waiting for the admin's approval on the platforms in `ACCESS_APPROVAL_PLATFORMS`, and the approved and declined ones, in `<runtime>/approvals.json` |
| `persona_agent/coding.py` | What 1.6 and earlier wrote into coding agents: `mcp` answers with no tools, `hook` says nothing and removes itself, and `connect <name> --remove` takes both out |
| `persona_agent/chat.py` | The simulated group chat |
| `persona_agent/dashboard.py` | The agent service's API for the page, under `/api/dashboard/`, its token, and the plain-text note at `/`. `decision_log.py` keeps the recent speak decisions, which `personagent chat` shows |
| `persona_agent/doctor.py`, `ledger_admin.py`, `memory_admin.py` | `doctor`, `learned` and `memory` |
| `persona_agent/updates.py` | The update notice: asks PyPI for a newer release at most once a day, sending only the version number. `UPDATE_CHECK_ENABLED=false` turns it off. `update_helper.py` runs the update after personagent has quit and opens it again. `mirrors.py` has the mirrors the installers use where PyPI or GitHub cannot be reached |
| `start.bat`, `start.ps1` | Windows from a source ZIP or a clone: make `.venv`, install, then start |

The rest of the package:

| Module | Owns |
|---|---|
| `persona_agent/agent.py` | `Agent`: construction, runtime state, the ledgers and views it holds, shutdown |
| `persona_agent/turns.py` | Intake: dedup, admission, debounce and the group turn from message to send |
| `persona_agent/decision.py` | Whether to speak: a group turn's mode (`choose_group_mode`), pacing skips (`pacing_skip`), the cheap gate model (`_gate`), the turn's model work (`_think`), and the shared reply finalizer (`_final_reply`) |
| `persona_agent/prompt.py` | What the model reads: `_build_group_prompt`, `_build_dm_prompt` and their context blocks |
| `persona_agent/retrieval.py` | What past material a turn sees: examples, memories, background notes, and the embeddings fetched for them ahead of the prompt |
| `persona_agent/ranking.py` | The retrieval score: BM25, embedding similarity, scope and recency, with their weights (pure logic) |
| `persona_agent/embeddings.py` | The optional `/embeddings` call and its cache, in memory and in `runtime/embeddings.jsonl` |
| `persona_agent/dm.py` | The one-on-one turn |
| `persona_agent/messages.py` | Reading a message: its text, quotes, buffer lines, @-mentions |
| `persona_agent/addressing.py` | Whether a message names the persona: the one rule the group turn, the missed-mention sweep and the memory commands share |
| `persona_agent/llm.py` | Model calls: clients, endpoints, retries, fallback, probes, model routing |
| `persona_agent/usage.py` | What the model calls use, per model and day, from each answer's `usage`: the file the page and `doctor` read |
| `persona_agent/search.py` | Web search when a turn needs it |
| `persona_agent/proactive.py` | Speaking first: the proactive loops |
| `persona_agent/memory.py` | Memory commands, automatic memories, the note on how a chat gets on, what the character said about itself |
| `persona_agent/consolidate.py` | Consolidation: one batched judge-model call that moves a stretch of a chat leaving its window into long-term memory, as the running summary, dated events and facts. Each operation of the answer is checked on its own and fails closed |
| `persona_agent/memstore.py`, `memstate.py`, `memtrash.py` | The durable memory files (ids, strict loading, the daily copy, the one-time migration of `memory.json`), the bookkeeping in `runtime/memory_state.json`, and what memory removed and can still restore, in `runtime/memory_trash.jsonl`. No model call in any of them |
| `persona_agent/episodes.py`, `chatlog.py`, `recent.py` | Per chat: its events and running summary (`runtime/episodes.json`), the append-only log of the lines it took in and sent (`runtime/log/`), and the recent lines kept across a restart (`runtime/recent.json`) |
| `persona_agent/bonds.py` | What the character has said about itself (`runtime/self.json`), how long it has known each person (`runtime/people.json`), and when a plan or promise is due |
| `persona_agent/people.py` | Who is the same person across chats. Only the operator is linked: every admin account and every page chat |
| `persona_agent/timewords.py` | Time words in the ten chat languages, such as "last week", read into a time range without a model call |
| `persona_agent/views.py` | Seed and learned data kept fresh from disk: pools, promoted views, filters, background notes |
| `persona_agent/settings.py` | `AgentSettings`: everything the agent is configured with, built once and passed in |
| `persona_agent/config_env.py` | The one way to read a setting from the environment (`env_int`, `env_bool`, `env_str`, ...) |
| `persona_agent/langs.py`, `locales/` | The ten languages personagent speaks to the person running it. English and Chinese sit next to the code that prints them. `locales/<code>.json` holds the other eight for the setup wizard and the terminal chat, and `locales/terminal/<code>.json` holds every language but English for `--help`, `doctor` and the refusals of a start. Both are keyed by the English sentence. `tools/locale_gaps.py` lists what a language still lacks, and `tests/test_locales.py` fails on a gap |
| `persona_agent/chatlangs/` | The languages people chat in, one module each: how a memory command in that language is read, and the fixed lines the agent says without the model |
| `persona_agent/prompts.py` | How the character talks: one page for every chat, the answer format, the gate's question, and the `[style]` block parser |
| `persona_agent/textproc.py` | Pure text: tokenising, sanitising, the whitelist validator, splitting, the prompt's data frames |
| `persona_agent/idnumbers.py` | National ID, card and bank account numbers, which are never put in memory |
| `persona_agent/ingestion.py` | Links, share cards, images, OCR, vision, SSRF guard |
| `persona_agent/transport.py` | Throttling, chunking, typing simulation, sends, connector conversation LRU |
| `persona_agent/learning.py` | Reaction adjudication: the glue that records evidence and proposes candidates |
| `persona_agent/evidence.py` | The append-only evidence log: schema, strength classification, idempotent appends (pure logic) |
| `persona_agent/candidates.py` | Versioned candidates, the append-only lifecycle ledger, the materialized retrieval views (pure logic) |
| `persona_agent/promotion.py` | The promotion policy: thresholds, scope compatibility, conflicts. `EvidenceIndex` and `retract_example` |
| `persona_agent/adoption.py` | The character's own judgement on what it learned, for the holds no further reaction can clear: adopt, discard or keep observing (pure logic) |
| `persona_agent/reactions.py` | Reaction attribution and adjudicator prompts (pure logic) |
| `persona_agent/endpoints.py` | Which OpenAI-compatible endpoint serves a model name (the fallback may have its own), and base-URL spelling |
| `persona_agent/connector.py` | Translating a `/v1/events` event to the internal shape, and the reply sink ([docs/connectors.md](../docs/connectors.md) has the schema) |
| `persona_agent/outbox.py` | Messages no request is waiting for: each connector conversation's reply handle, and the queue a connector pulls from `/v1/outbox` |
| `persona_agent/channels.py` | The one place conversation, memory and learning keys are derived from an event |
| `persona_agent/access.py` | Who the admin is and who is admitted, per platform: `ADMIN_IDS`, `ACCESS_GROUPS` and `ACCESS_DM_USERS` (pure logic) |
| `persona_agent/lineage.py` | Which persona-document hashes count as one character, so a persona edit doesn't orphan what was learned |
| `persona_agent/stickers.py` | Sticker library: ingestion, dedup, tagging, persona-fit gate, selection |
| `persona_agent/storage.py` | File locks, atomic replace, locked JSONL appends and rotation |
| `persona_agent/paths.py` | Deployment root (`AGENT_HOME`), runtime-dir isolation, seed lookup, JSONL reading |
| `persona_agent/health.py`, `preflight.py` | Dependency probes; startup config check (missing or misspelled keys) |
| `tools/` | Offline scripts that are not part of the package; [docs/connectors.md](../docs/connectors.md#scripts-in-tools) lists them |

New behaviour goes in the module that owns the concern. If a change needs
state from two mixins, it probably belongs in `agent.py`.

A module stays out of the mixin chain when it needs no agent state.
`textproc.py` is an example. It is called by name
(`TextProcessing._sanitize_reply(...)`), so a reply-safety gate can be
tested without constructing an `Agent`.

To add a setting, add it to `AgentSettings` in `settings.py` and read it
with the `config_env` helpers. Settings of the HTTP layer, such as
`SERVER_HOST`, are read in `server.py`. Then add its name to `SETTINGS` in
`preflight.py`: preflight reports any other `.env` key as a misspelling, and
`tests/test_http.py` fails if a setting the code reads is missing there.
Document a setting a person decides on in `.env.example`, and one for tuning
in the table of [docs/deploy.md](../docs/deploy.md#settings) and its
translations.

## Style

- Write code, comments, logs and commit messages in English. Chinese is for
  user-facing chat copy and prompt text only.
- Comments explain a constraint the code cannot show, such as why a lock is
  released before a send or why a guard fails closed. Don't narrate the next
  line.
- A change to `prompts.py` changes the persona's behaviour, so treat prompt
  text as behaviour and describe the failure you observed in the PR.
- Keep AI-assistant tooling files out of the repo, such as `CLAUDE.md`,
  `.cursor*` and agent scratch directories. The repo holds project files
  only.

## Documentation

The English page is the source of truth. These pages exist in ten
languages (English, 简体中文, 繁體中文, 日本語, 한국어, Español, Français,
Deutsch, Português (Brasil) and Русский): `README`, `docs/guide`,
`docs/deploy`, `docs/connectors`, and the READMEs of the AstrBot plugin, of
the Satori and Matrix connectors and of the connector SDK. A translation
sits next to its page as `<page>.<code>.md`. The README's are
`README.zh-CN.md` at the root and the other eight in `docs/readme/`. A
translation is written in natural language for its readers rather than
translated line by line. When you change a fact in the English page, change
it in every translation.

`docs/start`, `docs/tools`, `docs/DISCLAIMER` and `docs/setup-for-agents.md`
only say where their contents are now. Released versions link to them and to
the anchors written as `<a id>` in the guides, so keep both.

Write the names of the page's views and buttons as the page does; they are
in `persona_agent/static/welcome/i18n/<code>.json`. Images in a README use
absolute `raw.githubusercontent.com` URLs so they render on PyPI. A picture
of the page keeps its file name when it is replaced, because the READMEs of
released versions show it too.

## Releasing

A release is a tag. Only the maintainer cuts one.

1. Put the version in `pyproject.toml`, `persona_agent/__init__.py`
   (`__version__`) and the plugin's `metadata.yaml`. A test fails if the
   three differ.
2. In `CHANGELOG.md`, rename `## [Unreleased]` to `## [X.Y.Z] — YYYY-MM-DD`
   (an em dash) and put a new, empty `## [Unreleased]` above it. In the link
   list at the end, add
   `[X.Y.Z]: https://github.com/wangkant/personagent/compare/vA.B.C...vX.Y.Z`
   under the `[Unreleased]` line and point that line at `vX.Y.Z...HEAD`. The
   section under the version becomes the release notes.
3. Merge to `main` and wait for CI to pass.
4. Tag `main` and push the tag:

   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

The `Release` workflow (`.github/workflows/release.yml`) then runs five
jobs. Nothing runs after `build` unless it passes, and nothing after `pypi`
unless the upload succeeds:

1. **build** refuses a tag whose commit is not on `main`, then runs the test
   suite. Next, `tools/release_notes.py` fails the release if the tag is not
   `v` plus the version in `pyproject.toml`, or if `CHANGELOG.md` has no
   non-empty `## [X.Y.Z]` section. The job then builds the sdist and the
   wheel, runs `twine check --strict`, and smoke-tests the wheel with
   `tools/package_smoke.py` before anything is published.
2. **pypi** publishes that build to PyPI by trusted publishing, through the
   GitHub environment named `pypi`. No token is stored.
3. **image** builds the container image of the tagged source for amd64 and
   for arm64, runs `tools/docker_smoke.py` against each, and pushes both to
   `ghcr.io/wangkant/personagent`.
4. **image-tags** joins the two under the version and under `latest`.
5. **github-release** creates the GitHub Release for the tag, attaches the
   sdist and the wheel, and uses the changelog section as the release notes.
   It also attaches `astrbot_plugin_personagent.zip`, the plugin folder
   packed by `git archive`, for AstrBot's Install from File. The plugin has
   no repository of its own.

A manual run of the workflow from a branch only builds the files and
uploads them as workflow artifacts. Run it from a tag to release. PyPI needs
a trusted publisher for this repository, set up once on pypi.org: owner
`wangkant`, repository `personagent`, workflow `release.yml`, environment
`pypi`.

## Privacy

Never attach real group chat logs, QQ numbers, platform credentials or API
keys to an issue. `.env`, `persona.txt`, `runtime/`, `platforms/`,
`eval.jsonl`, `memory.json` and the sticker library are gitignored for this
reason. Check `git status` before you commit.

The evidence log quotes real reactions verbatim, so it lives under
`runtime/` with the rest. It stores only the structured verdict and a
one-sentence reason, never a model's chain of thought. Don't add a field
that would change that.
