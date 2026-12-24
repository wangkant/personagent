"""What the page and ``personagent memory`` read and change in the running service.

The page's own server (persona_agent/welcome.py) calls ``/api/dashboard/...``
server to server: which chats are being answered, what is remembered of whom,
and forgetting, correcting and restoring it. A person can also roll back or
restore a learned item, which goes through the candidate ledger the way
``personagent learned`` does, rebuilds the retrieval views, and records the
actor ``dashboard``.

Every request needs the header ``X-Personagent-Dashboard-Token`` with the
secret in ``<runtime>/dashboard.token``, which the service creates when it
starts. A state-changing call is a POST that also carries
``X-Personagent-Dashboard: 1``, ``Content-Type: application/json`` and, when
an Origin is sent, the service's own origin. ``GET /`` only says how to
open the local page.
"""
from __future__ import annotations

import contextlib
import functools
import json
import logging
import os
import re
import secrets
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response

from . import (access, candidates, channels, chatlog, embeddings, evidence,
               langs, learning as learning_rules, lineage, people, promotion)
from .config_env import env_bool, env_int
from .paths import ROOT, resolve_runtime_lang_file, runtime_dir
from .settings import content_lang
from .storage import atomic_write_text

logger = logging.getLogger("bot")

WRITE_HEADER = "x-personagent-dashboard"
TOKEN_HEADER = "x-personagent-dashboard-token"
TOKEN_FILE = "dashboard.token"
ACTOR = "dashboard"
_MAX_BODY = 4096

_DATA_CSP = "default-src 'none'; frame-ancestors 'none'"

# Every setting with one of these endings holds a credential (LLM_API_KEY,
# CONNECTOR_TOKEN, QQ_ONEBOT_SECRET, ...): its value never leaves the process.
_SECRET_SUFFIXES = ("_KEY", "_TOKEN", "_SECRET", "PASSWORD")

# "restore" brings back what the character set aside (candidates.restorable).
_VERBS = ("rollback", "restore")

# Who made a decision, as the page names it, read from the ledger's own reasons.
_EXPIRED = re.compile(re.escape(learning_rules.REASON_EXPIRED)
                      .replace(re.escape("{days}"), r"(\d+(?:\.\d+)?)"))
_RULES = {learning_rules.REASON_POLICY: "policy", learning_rules.REASON_LESSON: "lesson",
          learning_rules.REASON_BLOCKED: "blocked", learning_rules.REASON_CONFIRMED: "confirmed"}
_AUTOMATIC = frozenset({candidates.ACTOR_AUTO, candidates.ACTOR_CHARACTER})

router = APIRouter()
_token = ""


def install(app: FastAPI, *, enabled: bool | None = None) -> bool:
    """Add the dashboard's routes to `app` unless DASHBOARD_ENABLED is off."""
    if enabled is None:
        enabled = env_bool("DASHBOARD_ENABLED", True)
    if enabled:
        app.include_router(router)
    # Newer FastAPI nests included routers, so app.routes cannot answer this.
    app.state.dashboard = bool(enabled)
    return bool(enabled)


def _server():
    # Imported late: server.py includes this router while it is being built.
    from . import server
    return server


# ---------------------------------------------------------------- access ----

def _harden(response: Response) -> Response:
    headers = response.headers
    headers["Content-Security-Policy"] = _DATA_CSP
    headers["X-Content-Type-Options"] = "nosniff"
    headers["Referrer-Policy"] = "no-referrer"
    headers["X-Frame-Options"] = "DENY"
    headers["Cross-Origin-Resource-Policy"] = "same-origin"
    headers["Cross-Origin-Opener-Policy"] = "same-origin"
    headers["Cache-Control"] = "no-store"
    return response


def _refused(status: int, code: str, message: str) -> Response:
    return _harden(_server()._error(status, code, message))


def token_path() -> Path:
    return runtime_dir() / TOKEN_FILE


def _usable(text: str) -> bool:
    return 32 <= len(text) <= 256 and all(
        c.isascii() and (c.isalnum() or c in "-_") for c in text)


def _write_token(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                     | getattr(os, "O_BINARY", 0), 0o600)
    except FileExistsError:
        atomic_write_text(path, text + "\n")  # present but unusable
        return
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text + "\n")


def load_token(*, create: bool = False) -> str:
    """The dashboard's secret; '' while none exists and `create` is off."""
    global _token
    if _token:
        return _token
    try:
        path = token_path()
        text = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError, ValueError):
        text = ""
    if not _usable(text):
        if not create:
            return ""
        try:
            _write_token(path, secrets.token_urlsafe(32))
            text = path.read_text(encoding="utf-8").strip()
        except OSError as exc:
            logger.warning("[dashboard] cannot create its token file: %s", exc)
            return ""
    _token = text
    return text


@functools.lru_cache(maxsize=None)
def _cli() -> str:
    """How this install spells `personagent`, for the commands it names."""
    from .setup_wizard import Launcher
    return Launcher(python=sys.executable, home=ROOT).shown("")[-1].strip()


def _same_origin(origin: str, request: Request) -> bool:
    parts = urlsplit(origin.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return False
    # A reverse proxy may rewrite Host; the caller still names the public one.
    hosts = {request.headers.get(name, "").strip().lower()
             for name in ("host", "x-forwarded-host")}
    return parts.netloc.lower() in hosts - {""}


def _problem(request: Request, *, write: bool = False) -> tuple[int, str, str] | None:
    """(status, code, message) for a request the dashboard must not answer."""
    expected = load_token()
    supplied = request.headers.get(TOKEN_HEADER)
    if supplied is None:
        return 401, "dashboard_token", "send X-Personagent-Dashboard-Token"
    if not expected or not _server()._ct_equal(supplied, expected):
        return 403, "wrong_token", "wrong dashboard token"
    site = request.headers.get("sec-fetch-site", "").strip().lower()
    if site in ("cross-site", "same-site"):
        return 403, "cross_site", "cross-site request refused"
    if write:
        if request.headers.get(WRITE_HEADER, "").strip() != "1":
            return (403, "missing_header",
                    "state-changing calls need X-Personagent-Dashboard: 1")
        origin = request.headers.get("origin")
        if origin is not None and not _same_origin(origin, request):
            return 403, "foreign_origin", "cross-origin request refused"
        ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if ctype != "application/json":
            return 415, "unsupported_media_type", "send application/json"
    return None


def _check(request: Request, *, write: bool = False) -> Response | None:
    """The refusal for a request the dashboard must not answer, else None."""
    problem = _problem(request, write=write)
    return None if problem is None else _refused(*problem)


# --------------------------------------------------------------- secrets ----

def _secret_values(agent) -> list[str]:
    values: set[str] = set()
    for name, value in os.environ.items():
        upper = name.upper()
        if upper.endswith(_SECRET_SUFFIXES):
            values.add(str(value or "").strip())
    srv = _server()
    values.update((srv.CONNECTOR_TOKEN, srv.QQ_ONEBOT_SECRET, _token))
    if agent is not None:
        for attr in ("api_key", "llm_fallback_api_key", "vision_api_key",
                     "embedding_api_key", "tavily_key"):
            values.add(str(getattr(agent, attr, "") or "").strip())
    # Short values would mask ordinary words; real keys are long.
    return sorted((v for v in values if len(v) >= 8), key=len, reverse=True)


def _scrub(obj, secrets: list[str]):
    if isinstance(obj, str):
        for secret in secrets:
            if secret in obj:
                obj = obj.replace(secret, "***")
        return obj
    if isinstance(obj, dict):
        return {k: _scrub(v, secrets) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_scrub(v, secrets) for v in obj]
    return obj


def _json(payload, agent, status: int = 200) -> Response:
    return _harden(JSONResponse(_scrub(payload, _secret_values(agent)),
                                status_code=status))


# ---------------------------------------------------------------- helpers ---

def _clip(text, limit: int = 300) -> str:
    value = " ".join(str(text or "").split())
    return value if len(value) <= limit else value[:limit - 1] + "…"


def _epoch(ts) -> float:
    if isinstance(ts, (int, float)):
        return float(ts)
    return promotion.epoch(ts)


def _lang(agent) -> str:
    if agent is not None:
        return str(agent.agent_lang or "en")
    return content_lang(os.getenv("AGENT_LANG", "en"))


def _routing_key(learning_key: str) -> str:
    """The inverse of channels.learning_key."""
    if learning_key.startswith(channels.DM_LEARNING_PREFIX):
        return channels.DM_ROUTING_PREFIX + learning_key[len(channels.DM_LEARNING_PREFIX):]
    return learning_key


class _Learning:
    """The ledger, evidence log and policy the running agent uses, or the
    files `personagent learned` would open when no agent is running."""

    def __init__(self, agent) -> None:
        self.agent = agent
        self.lang = _lang(agent)
        if agent is not None:
            self.ledger = agent.candidate_ledger
            self.log = agent.evidence_log
            self.policy = agent.promotion_policy
            lineage_file = agent.learning_dir / lineage.FILE_NAME
        else:
            self.ledger = candidates.CandidateLedger(
                resolve_runtime_lang_file("candidate_ledger", "jsonl", self.lang))
            self.log = evidence.EvidenceLog(
                resolve_runtime_lang_file("evidence", "jsonl", self.lang))
            self.policy = promotion.Policy.from_env()
            lineage_file = Path(self.log.path).parent / lineage.FILE_NAME
        # Read, never extended: scope comparisons need every known revision.
        self.lineage = lineage.PersonaLineage(lineage_file)
        for version, hashes in self.lineage.versions().items():
            evidence.register_persona_lineage(version, hashes)

    def rebuild(self) -> bool:
        if self.agent is not None:
            return self.agent._rebuild_promoted_views() != (-1, -1)
        try:
            candidates.rebuild_views(
                self.ledger,
                resolve_runtime_lang_file("promoted.examples", "jsonl", self.lang),
                resolve_runtime_lang_file("promoted.feedback", "jsonl", self.lang),
                max_examples=env_int("PROMOTE_MAX_EXAMPLES", 500, minimum=0),
                max_pairs=env_int("PROMOTE_MAX_FEEDBACK", 500, minimum=0))
        except OSError:
            return False
        return True


def decided_by(entry: dict | None) -> dict:
    """Who made one history step and why: the reactions, the character, a
    rule, the time limit or a person."""
    entry = entry or {}
    actor, reason = str(entry.get("actor") or ""), str(entry.get("reason") or "")
    expired = _EXPIRED.fullmatch(reason)
    expiry = getattr(candidates, "JUDGE_EXPIRY", None)
    if actor in _AUTOMATIC and (expired or (expiry and entry.get("judge") == expiry)):
        return {"by": "time", "why": "", "days": expired.group(1) if expired else ""}
    if reason in _RULES and actor in _AUTOMATIC:
        return {"by": "rule", "why": _RULES[reason]}
    if actor == candidates.ACTOR_CHARACTER:
        return {"by": "character", "why": _clip(reason, 200)}
    if actor == candidates.ACTOR_AUTO:
        return {"by": "reactions", "why": ""}
    return {"by": "person", "why": ""}


# ---------------------------------------------------------------- learned ---

def _allowed_actions(state: str, cand: dict | None = None) -> list[str]:
    """What a person may do to a candidate: undo one in use, bring back what
    the character set aside."""
    if state == candidates.STATE_PROMOTED:
        return ["rollback"]
    return ["restore"] if candidates.restorable(cand) else []


# ------------------------------------------------------------------ memory --

MEMORY_KINDS = ("note", "episode", "thread", "core", "self")
#: The page's own chat, whichever thread of it is open.
PAGE_ID = "page"
_FORGET_BY = ("page", "terminal")
REMOVED_LIMIT = 50


def _note_view(where: str, item: dict) -> dict:
    """One remembered fact: who it is about, who said it, when it was first
    noted and last drawn on, the log lines it rests on and when the review last
    found it holds."""
    text = str(item.get("text") or "")
    by = item.get("saved_by_name") or ("auto" if item.get("auto") else "")
    return {"text": _clip(text, 500), "time": _epoch(item.get("time")), "by": by,
            "about": item.get("user_name") or "", "person": str(item.get("user_id") or ""),
            "conv": where,
            # The old text key still names a note that has no id yet.
            "id": str(item.get("id") or embeddings.text_key(text)),
            "born": _epoch(item.get("born") or item.get("time")),
            "used": _epoch(item.get("used")),
            "said_by_name": str(item.get("said_by_name") or ""),
            "refs": chatlog.refs_of(item), "checked": _epoch(item.get("checked"))}


def _episode_view(row: dict) -> dict:
    return {"id": str(row.get("id") or ""), "text": _clip(row.get("text"), 300),
            "t0": _epoch(row.get("t0")), "t1": _epoch(row.get("t1") or row.get("t0")),
            "names": [str(n) for n in row.get("names") or [] if n][:8], "refs": chatlog.refs_of(row)}


def _thread_view(row: dict | None) -> dict | None:
    if not row or not row.get("text"):
        return None
    return {"id": str(row.get("id") or ""), "text": _clip(row.get("text"), 500),
            "from_t": _epoch(row.get("from_t")), "to_t": _epoch(row.get("to_t"))}


def _removed_view(row: dict) -> dict:
    return {"tid": str(row.get("tid") or ""), "kind": str(row.get("kind") or ""),
            "why": str(row.get("why") or ""), "by": str(row.get("by") or ""),
            "at": _epoch(row.get("at")), "text": _clip(row.get("text"), 500),
            "until": _epoch(row.get("until"))}


def _log_status(agent, conv: str) -> dict:
    """The chat's log as it stands with the lines the window still holds written to it."""
    agent._log_chat(conv)
    return agent.chat_log.status(conv)


def _said_view(row: dict) -> dict:
    return {"id": row["id"], "text": row["text"], "born": _epoch(row.get("born")),
            "due": str(row.get("due") or ""), "everywhere": bool(row.get("all"))}


def _self_view(agent, conv: str) -> list[dict]:
    """What the character said about itself in this chat, newest first."""
    return [_said_view(row) for row in reversed(agent.self_book.own()) if row.get("conv") == conv]


def memory_listing(agent, conv: str = "") -> dict:
    """Every chat's memory, or one chat's, and what can be brought back: what
    `personagent memory` prints."""
    store = agent.episode_store
    keys = [conv] if conv else sorted(
        set(agent.memories) | set(agent.core_memory) | set(store.convs())
        | {str(row.get("conv")) for row in agent.self_book.own()})
    chats = []
    for key in keys:
        core = agent.core_memory.get(key, "")
        events = sorted(store.episodes(key), key=lambda e: _epoch(e.get("t0")))
        entry = {"conv": key,
                 "core": {"text": core, "at": float(agent.memory_state.core_at(key) or 0.0)}
                 if core else None,
                 "thread": _thread_view(store.thread(key)),
                 "facts": [_note_view(key, item)
                           for item in agent.memories.get(key, [])],
                 "events": [_episode_view(e) for e in events],
                 "self": _self_view(agent, key),
                 "log": _log_status(agent, key)}
        if any(entry[k] for k in ("core", "thread", "facts", "events", "self")):
            chats.append(entry)
    return {"chats": chats,
            "removed": [dict(_removed_view(r), conv=str(r.get("conv") or ""))
                        for r in agent._removed_items(conv or None)]}


def _memory_count(agent, conv: str) -> int:
    store = agent.episode_store
    return (len(agent.memories.get(conv, [])) + len(store.episodes(conv))
            + bool(store.thread(conv)) + bool(agent.core_memory.get(conv))
            + len(_self_view(agent, conv)))


def memory_overview(agent) -> dict:
    """Everything remembered by whom it is about: the operator, the other
    people, the character itself."""
    operator, book = agent._operator_ids(), agent.people_book
    found: dict[str, dict] = {}
    met_in: dict[str, dict[str, float]] = {}

    def person(uid: str) -> dict:
        # The operator is one person under all its accounts, with an empty id.
        key = "" if uid in operator or people.is_page_id(uid) else uid
        return found.setdefault(key, {"id": key, "name": "", "accounts": [], "last": 0.0,
                                      "notes": [], "bonds": []})

    def there(row: dict, conv: str, at: float) -> None:
        # The page's threads are one chat to whoever reads this.
        chat = PAGE_ID if channels.platform_of(conv) == access.PAGE_PLATFORM else conv
        seen = met_in.setdefault(row["id"], {})
        seen[chat] = max(seen.get(chat, 0.0), at)

    def named(row: dict, name, at: float) -> None:
        if name and not people.is_page_id(name) and (at > row["last"] or not row["name"]):
            row["name"] = str(name)
        row["last"] = max(row["last"], at)

    person("")
    for conv, members in book.data.items():
        for uid, met in members.items():
            row = person(uid)
            there(row, conv, _epoch(met.get("last")))
            if uid not in row["accounts"]:
                row["accounts"].append(uid)
            if not people.is_page_id(uid):
                named(row, met.get("name"), _epoch(met.get("last")))
    for conv, items in agent.memories.items():
        reader = channels.dm_user(conv)
        for item in reversed(items):
            uid = str(item.get("user_id") or reader)
            if uid:
                row = person(uid)
                row["notes"].append(_note_view(conv, item))
                if reader:
                    there(person(reader), conv, 0.0)
                if not people.is_page_id(uid):
                    named(row, item.get("user_name"), 0.0)
    for conv, text in agent.core_memory.items():
        reader = channels.dm_user(conv)
        if reader and text:
            person(reader)["bonds"].append({"conv": conv, "text": _clip(text, 600), "at": float(
                agent.memory_state.core_at(conv) or 0.0)})
            there(person(reader), conv, 0.0)
    for key, row in found.items():
        known = book.known(operator | set(row["accounts"]) if not key else [key]) or {
            # Known since the oldest note, until they write again and the book has them.
            "first": min((note["born"] for note in row["notes"] if note["born"]), default=0.0)}
        row.update(first=_epoch(known.get("first")), last=_epoch(known.get("last")) or row["last"],
                   days=int(known.get("days") or 0),
                   platforms=sorted({channels.platform_of(uid) for uid in row["accounts"] or [key] if uid}),
                   chats=sorted(met_in.get(key, {}), key=lambda chat: -met_in[key][chat]))
        del row["accounts"]
        row["notes"].sort(key=lambda note: -note["born"])
    you = found.pop("")
    return {"you": you, "people": sorted(found.values(), key=lambda row: -row["last"]),
            "said": [dict(row, conv=str(raw.get("conv") or "")) for raw in reversed(agent.self_book.own())
                     for row in [_said_view(raw)]],
            "removed": [dict(_removed_view(row), conv=str(row.get("conv") or ""), person=_removed_of(operator, row))
                        for row in agent._removed_items()][:REMOVED_LIMIT]}


def _person_id(operator: frozenset[str], uid: str) -> str:
    """A person's id as the page has it: empty for the operator under any account."""
    return "" if uid in operator or people.is_page_id(uid) else uid


def _removed_of(operator: frozenset[str], row: dict) -> str | None:
    """Whom a removed item is about; None for the character itself or a group."""
    of = "" if row.get("kind") == "self" else str(
        (row.get("item") or {}).get("user_id") or channels.dm_user(str(row.get("conv") or "")))
    return _person_id(operator, of) if of else None


def page_threads(agent, lines: bool = True) -> list[str]:
    """Every thread of the page's own chat, the ones New chat replaced too: those that remember something,
    and with `lines` those that only hold words, in the window, the log or a reply awaiting a reaction."""
    known = {*agent.memories, *agent.core_memory, *agent.episode_store.data, *agent.people_book.data,
             *(str(row.get("conv")) for row in agent.self_book.rows)}
    if lines:
        known.update(agent._recent.convs, map(channels.dm_routing_key, getattr(agent, "dm_history", ())),
                     agent.chat_log.private_chats(access.PAGE_PLATFORM),
                     (channels.DM_ROUTING_PREFIX + key[len(channels.DM_LEARNING_PREFIX):]
                      for key in agent.pending_reactions.conversations()
                      if key.startswith(channels.DM_LEARNING_PREFIX)))
    return sorted(key for key in known if channels.platform_of(key) == access.PAGE_PLATFORM)


def about_payload(agent, chat: str) -> dict:
    """What belongs to one chat besides its lines: the story, the events, the notes about nobody in particular, the
    character's note on a one-to-one chat, and who has written there. `known`: whether it is a chat at all."""
    page, operator = chat == PAGE_ID, agent._operator_ids()
    convs = page_threads(agent, lines=False) if page else [chat]
    reader = "" if page else channels.dm_user(chat)
    out: dict = {"id": chat, "kind": "dm" if page or reader else "group",
                 "person": "" if page else _person_id(operator, reader) if reader else None,
                 "events": [], "notes": [], "members": []}
    told, bonds = [], []
    for conv in convs:
        thread, core = _thread_view(agent.episode_store.thread(conv)), agent.core_memory.get(conv, "")
        if thread:
            told.append({"conv": conv, "id": thread["id"], "text": thread["text"],
                         "at": thread["to_t"], "since": thread["from_t"]})
        if core:
            bonds.append({"conv": conv, "text": _clip(core, 600), "at": float(agent.memory_state.core_at(conv) or 0.0)})
        out["events"] += [{"conv": conv, "id": str(ep.get("id") or ""), "text": _clip(ep.get("text"), 300),
                           "at": _epoch(ep.get("t1") or ep.get("t0")), "refs": len(chatlog.refs_of(ep))}
                          for ep in agent.episode_store.episodes(conv)]
        if out["kind"] == "group":
            # In a one-to-one chat such a note is about its reader, and stands with them.
            out["notes"] = [{"conv": conv, "id": note["id"], "text": note["text"], "born": note["born"],
                             "refs": len(note["refs"])}
                            for item in agent.memories.get(conv, []) if not item.get("user_id")
                            for note in [_note_view(conv, item)]]
            out["members"] = [{"id": _person_id(operator, uid), "name": str(met.get("name") or ""),
                               "last": _epoch(met.get("last")), "days": int(met.get("days") or 0)}
                              for uid, met in agent.people_book.data.get(conv, {}).items()]
    for rows, at in (told, "at"), (bonds, "at"), (out["events"], "at"), (out["notes"], "born"), (out["members"], "last"):
        rows.sort(key=lambda row: -row[at])
    # Only the page's chat has several threads, and so a story of each.
    out.update(story=told[0] if told else None, earlier=told[1:], bond=bonds[0] if bonds else None)
    out["known"] = page or bool(told or bonds or out["events"] or out["notes"] or out["members"]) or any(
        chat in store for store in (agent.places.data, agent.people_book.data, agent.memories)
    ) or agent.chat_log.path(chat).is_file()
    return out


def _restore(learning: _Learning, cid: str, ts: str, reason: str) -> bool:
    """Bring back what the character or its time limit set aside; a rewrite
    of the same reply in use steps aside for it."""
    ledger = learning.ledger
    rivals = promotion.active_rivals(ledger.get(cid), ledger.all(), policy=learning.policy)
    if not ledger.restore(cid, ts=ts, actor=ACTOR, reason=reason):
        return False
    for rival in rivals:
        ledger.rollback(rival.get("candidate_id", ""), ts=ts, actor=ACTOR,
                        reason=f"replaced by {cid}")
    return True


def apply_action(agent, cid: str, action: str, reason: str = "") -> tuple[int, dict]:
    """Roll back or restore one candidate, then rebuild the views."""
    learning = _Learning(agent)
    ledger = learning.ledger
    cand = ledger.get(cid)
    if cand is None:
        return 404, {"error": "no such candidate", "code": "unknown_candidate"}
    before = cand.get("state", "")
    reason = _clip(reason, 300) or "operator decision"
    ts = datetime.now().isoformat(timespec="seconds")
    done = action in _allowed_actions(before, cand) and (
        _restore(learning, cid, ts, reason) if action == "restore"
        else ledger.rollback(cid, ts=ts, actor=ACTOR, reason=reason))
    if not done:
        return 409, {"error": f"cannot {action} a candidate that is {before}",
                     "code": "illegal_transition"}
    rebuilt = learning.rebuild()
    return 200, {"ok": True, "id": cid, "before": before,
                 "after": ledger.get(cid).get("state", ""),
                 "views_rebuilt": rebuilt}


# ----------------------------------------------------------------- routes ---

def _pointer() -> str:
    en = ("personagent is running. Run `{cli}` on this computer to open its "
          "page. On a server, `{cli} learned` reviews what it learned.\n")
    zh = ("personagent 正在运行。请在本机上运行 `{cli}` 打开页面。"
          "在服务器上，可使用 `{cli} learned` 查看角色学到的内容。\n")
    configured = langs.normalize(os.getenv("AGENT_LANG", ""))
    shown = [en, zh]
    if configured not in ("", "en", "zh"):
        shown.append(langs.say(en, zh, configured))
    return "\n".join(text.format(cli=_cli()) for text in shown)


@router.get("/", include_in_schema=False)
async def dashboard_pointer():
    return _harden(PlainTextResponse(_pointer()))


@router.get("/api/dashboard/now", include_in_schema=False)
async def dashboard_now(request: Request):
    """The chats it is writing in, and what the agent already knows of the model
    (the start-up probe, the last answer or failure); never a call of its own."""
    refused = _check(request)
    if refused is not None:
        return refused
    agent = _server().agent
    if agent is None:
        return _refused(503, "agent_off", "the character is not running")
    return _json({"model_unreachable": bool(agent.__dict__.get("model_unreachable")),
                  "answering": [key for key, line in agent._pending_outbound.items() if line.busy]}, agent)


@router.post("/api/dashboard/flush", include_in_schema=False)
async def dashboard_flush(request: Request):
    """Write what waits for its next write."""
    refused = _check(request, write=True)
    if refused is not None:
        return refused
    agent = _server().agent
    if agent is None:
        return _refused(503, "agent_off", "the character is not running")
    agent.flush_state()
    return _json({"ok": True}, agent)


@router.post("/api/dashboard/candidates/{cid}/{action}", include_in_schema=False)
async def dashboard_action(cid: str, action: str, request: Request):
    refused = _check(request, write=True)
    if refused is not None:
        return refused
    if action not in _VERBS:
        return _refused(404, "unknown_action", "unknown action")
    srv = _server()
    try:
        body = await srv._read_body_limited(request, _MAX_BODY)
    except srv.RequestBodyTooLarge:
        return _refused(413, "body_too_large", "request body too large")
    try:
        parsed = json.loads(body or b"{}")
    except ValueError:
        return _refused(400, "invalid_json", "body is not JSON")
    reason = parsed.get("reason", "") if isinstance(parsed, dict) else ""
    agent = srv.agent
    status, payload = apply_action(agent, cid, action, str(reason or ""))
    return _json(payload, agent, status)


async def _memory_write(request: Request) -> tuple[dict | None, Response | None]:
    """The JSON object a memory write sends, or the refusal."""
    refused = _check(request, write=True)
    if refused is not None:
        return None, refused
    srv = _server()
    try:
        body = await srv._read_body_limited(request, _MAX_BODY)
    except srv.RequestBodyTooLarge:
        return None, _refused(413, "body_too_large", "request body too large")
    try:
        parsed = json.loads(body or b"{}")
    except ValueError:
        return None, _refused(400, "invalid_json", "body is not JSON")
    if not isinstance(parsed, dict):
        return None, _refused(400, "invalid_json", "body is not an object")
    if srv.agent is None:
        return None, _refused(503, "agent_off", "the character is not running")
    return parsed, None


def _conv_of(parsed: dict) -> str:
    conv = str(parsed.get("conv") or "")
    return conv if 0 < len(conv) <= 512 else ""


@router.post("/api/dashboard/memory/forget", include_in_schema=False)
async def dashboard_forget(request: Request):
    """Forget one remembered item of a chat: a fact (`note`), an event, the
    summary (`thread`) or the always-present note (`core`). It can be brought
    back for a day with the trash id it answers."""
    parsed, refused = await _memory_write(request)
    if refused is not None:
        return refused
    conv = _conv_of(parsed)
    if not conv:
        return _refused(400, "invalid_id", "give a conversation id")
    item = str(parsed.get("id") or "")
    kind = str(parsed.get("kind") or "")
    if kind not in MEMORY_KINDS or len(item) > 128:
        return _refused(400, "invalid_kind", "kind is one of " + ", ".join(MEMORY_KINDS))
    by = parsed.get("by") if parsed.get("by") in _FORGET_BY else "page"
    agent = _server().agent
    async with agent.locks[conv]:
        tid = agent._forget_item(conv, kind, item, by=by)
    if not tid:
        return _refused(409, "already_forgotten", "that item is already gone")
    # "-": forgotten, but the trash could not keep it, so there is no undo.
    return _json({"ok": True, "tid": "" if tid == "-" else tid}, agent)


@router.post("/api/dashboard/memory/correct", include_in_schema=False)
async def dashboard_correct(request: Request):
    """Put a person's own wording in place of one remembered item's."""
    parsed, refused = await _memory_write(request)
    if refused is not None:
        return refused
    conv, kind = _conv_of(parsed), str(parsed.get("kind") or "")
    item, text = str(parsed.get("id") or ""), str(parsed.get("text") or "")
    if not conv or kind not in MEMORY_KINDS or len(item) > 128:
        return _refused(400, "invalid_id", "give a conversation id, a kind and an item")
    agent = _server().agent
    async with agent.locks[conv]:
        tid = agent._correct_item(conv, kind, item, text)
    if not tid:
        return _refused(409, "already_forgotten", "that item is already gone")
    return _json({"ok": True, "tid": tid}, agent)


@router.post("/api/dashboard/memory/restore", include_in_schema=False)
async def dashboard_restore(request: Request):
    """Bring back a removed item while it is still restorable."""
    parsed, refused = await _memory_write(request)
    if refused is not None:
        return refused
    tid = str(parsed.get("tid") or "")
    if not tid or len(tid) > 64:
        return _refused(400, "invalid_id", "give a trash id")
    by = parsed.get("by") if parsed.get("by") in _FORGET_BY else "page"
    agent = _server().agent
    row = agent.memory_trash.get(tid)
    if row is None:
        return _refused(404, "restore_gone", "that item can no longer be restored")
    async with agent.locks[str(row.get("conv") or "")]:
        result = agent._restore(tid, by=by)
    if result == "exists":
        return _refused(409, "already_exists", "that item already exists")
    if result != "ok":
        return _refused(404, "restore_gone", "that item can no longer be restored")
    return _json({"ok": True}, agent)


@router.post("/api/dashboard/memory/forget_chat", include_in_schema=False)
async def dashboard_forget_chat(request: Request):
    """Forget everything one chat remembers, with nothing kept to restore.
    With `earlier_page`, the page's earlier chats go with its current one."""
    parsed, refused = await _memory_write(request)
    if refused is not None:
        return refused
    conv = _conv_of(parsed)
    if not conv:
        return _refused(400, "invalid_id", "give a conversation id")
    agent = _server().agent
    convs = [conv]
    if parsed.get("earlier_page") is True and channels.platform_of(conv) == access.PAGE_PLATFORM:
        # "New chat" on the page leaves the earlier chat's memory behind, still recalled.
        convs += [key for key in page_threads(agent) if key != conv]
    count = 0
    for key in convs:
        async with agent.locks[key]:
            count += _memory_count(agent, key)
            agent._forget_chat(key)
    return _json({"ok": True, "forgotten": count}, agent)


@router.post("/api/dashboard/memory/forget_person", include_in_schema=False)
async def dashboard_forget_person(request: Request):
    """Forget everything about one person, in every chat, with nothing kept to restore."""
    parsed, refused = await _memory_write(request)
    if refused is not None:
        return refused
    agent = _server().agent
    uid = str(parsed.get("id") or "")
    if not agent._knows(uid):
        return _refused(400, "invalid_person", "nobody of that id is known")
    async with contextlib.AsyncExitStack() as held:
        # In one order: no turn holds a chat while it waits for another.
        for conv in sorted({channels.dm_routing_key(uid), *(
                conv for conv, members in agent.people_book.data.items() if uid in members)}):
            await held.enter_async_context(agent.locks[conv])
        count = agent._forget_person(uid)
    if count is None:
        return _refused(400, "invalid_person", "the operator is not forgotten this way")
    return _json({"ok": True, "forgotten": count}, agent)


@router.get("/api/dashboard/memory/overview", include_in_schema=False)
async def dashboard_memory_overview(request: Request):
    refused = _check(request)
    if refused is not None:
        return refused
    agent = _server().agent
    if agent is None:
        return _refused(503, "agent_off", "the character is not running")
    return _json(memory_overview(agent), agent)


@router.get("/api/dashboard/memory/about", include_in_schema=False)
async def dashboard_memory_about(request: Request, id: str = ""):
    refused = _check(request)
    if refused is not None:
        return refused
    agent = _server().agent
    if agent is None:
        return _refused(503, "agent_off", "the character is not running")
    return _json(about_payload(agent, id), agent)


@router.get("/api/dashboard/memory/list", include_in_schema=False)
async def dashboard_memory_list(request: Request, conv: str = ""):
    """What `personagent memory` lists while the service runs."""
    refused = _check(request)
    if refused is not None:
        return refused
    if len(conv) > 512:
        return _refused(400, "invalid_id", "give a conversation id")
    agent = _server().agent
    if agent is None:
        return _refused(503, "agent_off", "the character is not running")
    return _json(memory_listing(agent, conv), agent)


EVIDENCE_KINDS = ("note", "episode")


def _cited_by(agent, conv: str, kind: str, item_id: str) -> dict | None:
    """The fact or event of a chat with this id (a note may still go by its text key)."""
    if not item_id:
        return None
    if kind == "episode":
        return agent.episode_store.get(conv, item_id)
    for item in agent.memories.get(conv, []):
        if item.get("id") == item_id or (
                not item.get("id") and embeddings.text_key(item.get("text") or "") == item_id):
            return item
    return None


def evidence_lines(agent, conv: str, kind: str, item_id: str) -> dict | None:
    """The log lines one fact or event cites, as far as the log still keeps them."""
    item = _cited_by(agent, conv, kind, item_id)
    if item is None:
        return None
    refs = chatlog.refs_of(item)
    rows = agent.chat_log.lines(conv, refs) if refs else []
    operator = agent._operator_ids()
    return {"refs": len(refs), "on": agent.chat_log.on,
            "lines": [{"seq": r["seq"], "t": r["t"], "name": r.get("name") or "",
                       "person": _person_id(operator, r["user_id"]) if r["user_id"] else None,
                       "self": bool(r.get("self")), "text": _clip(r.get("text"), 500)}
                      for r in rows]}


@router.get("/api/dashboard/memory/evidence", include_in_schema=False)
async def dashboard_memory_evidence(request: Request, conv: str = "", kind: str = "note",
                                    id: str = ""):
    """The chat's own lines one remembered fact or event rests on."""
    refused = _check(request)
    if refused is not None:
        return refused
    if not conv or len(conv) > 512:
        return _refused(400, "invalid_id", "give a conversation id")
    if kind not in EVIDENCE_KINDS or not id or len(id) > 128:
        return _refused(400, "invalid_kind", "kind is one of " + ", ".join(EVIDENCE_KINDS))
    agent = _server().agent
    if agent is None:
        return _refused(503, "agent_off", "the character is not running")
    found = evidence_lines(agent, conv, kind, id)
    if found is None:
        return _refused(409, "already_forgotten", "that item is already gone")
    return _json(found, agent)
