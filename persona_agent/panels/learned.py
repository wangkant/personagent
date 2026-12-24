"""The learned panel: everything the character learned, read from the ledger
files, so it works whether or not the character is running. The character
decides by itself; a person may step in here, never because anything waits."""
from __future__ import annotations

import asyncio
import functools
import os
import re
import threading
from datetime import datetime
from pathlib import Path

from fastapi import Request

from .. import access, bonds, candidates, channels, dashboard, evidence, lineage, promotion
from .. import connections as conn
from ..config_env import env_bool, env_float, env_int
from ..settings import content_lang
from ..storage import FileLock, LockUnavailable

# Error codes this panel raises as ValueError, which the page may show.
ERRORS: frozenset[str] = frozenset({
    "learned_invalid", "learned_unknown", "learned_changed", "learned_busy",
    "learned_unavailable", "learned_failed", "learned_scope"})

ACTOR = "dashboard"
REASON = "on the page"
TABS = {"in_use": (candidates.STATE_PROMOTED,), "observing": (candidates.STATE_PROPOSED,),
        "set_aside": (candidates.STATE_REJECTED, candidates.STATE_ROLLED_BACK,
                      candidates.STATE_SUPERSEDED)}
TAB_OF = {state: tab for tab, states in TABS.items() for state in states}
# A person's optional actions, each the dashboard API's own action.
VERBS = {"undo": "rollback", "bring_back": "restore"}
CANDIDATE_ID = re.compile(r"[0-9A-Za-z_-]{1,64}")
POOL = re.compile(r"candidate_ledger\.([a-z]{2,3}(?:-[A-Za-z]{2,4})?)\.jsonl")
LANG = re.compile(r"[a-z]{2,3}(?:-[A-Za-z]{2,4})?")
MAX_LIMIT = 500
# Gaps where bringing an item back is refused: an earlier character or page
# chat. Another language's items are used again once the character speaks it.
FINAL_GAPS = ("persona", "chat")
MAX_EVIDENCE = 40
_SECRET_SUFFIXES = ("_KEY", "_TOKEN", "_SECRET", "PASSWORD")
# One decision at a time from this page; the ledger's own lock covers each append.
_deciding = threading.Lock()


class _Pool:
    """One language's ledger, evidence log and policy, read from the files."""

    def __init__(self, home: Path, runtime: Path, lang: str, env: dict) -> None:
        self.runtime, self.lang, self.env = runtime, lang, env
        self.ledger = candidates.CandidateLedger(runtime / f"candidate_ledger.{lang}.jsonl")
        self.log = evidence.EvidenceLog(runtime / f"evidence.{lang}.jsonl")
        self.policy = promotion.Policy.from_env(env)
        judging = env_bool("PROMOTE_JUDGE_ENABLED", True, env=env) and self.policy.auto_promote
        self.observe_days = env_float("PROMOTE_OBSERVE_MAX_DAYS", 30.0, minimum=0.0, env=env) if judging else 0.0
        lin = lineage.PersonaLineage(runtime / lineage.FILE_NAME)
        for version, hashes in lin.versions().items():
            evidence.register_persona_lineage(version, hashes)
        self.live = _live(home, runtime, env, lin, lang)

    @functools.cached_property
    def index(self) -> promotion.EvidenceIndex:
        return promotion.EvidenceIndex(self.log.all(), self.ledger.all())

    def rebuild(self) -> bool:
        try:
            candidates.rebuild_views(
                self.ledger, self.runtime / f"promoted.examples.{self.lang}.jsonl",
                self.runtime / f"promoted.feedback.{self.lang}.jsonl",
                max_examples=env_int("PROMOTE_MAX_EXAMPLES", 500, minimum=0, env=self.env),
                max_pairs=env_int("PROMOTE_MAX_FEEDBACK", 500, minimum=0, env=self.env))
        except OSError:
            return False
        return True


def _env(workspace) -> dict:
    # What the service process sees: .env over this process's environment.
    return {**os.environ, **workspace.config()}


def _runtime(workspace, env: dict) -> Path:
    home = workspace.home
    path = Path(str(env.get("AGENT_RUNTIME_DIR") or "").strip() or "runtime").expanduser()
    path = (path if path.is_absolute() else home / path).resolve()
    try:
        path.relative_to(home)
    except ValueError:
        # The service refuses such a folder too; never read outside the home.
        raise ValueError("learned_unavailable") from None
    return path


def _current(env: dict) -> str:
    return content_lang(env.get("AGENT_LANG", "en") or "en")


def _pools(runtime: Path) -> list[str]:
    try:
        names = [p.name for p in runtime.iterdir() if p.is_file()]
    except OSError:
        return []
    return sorted({m.group(1) for n in names if (m := POOL.fullmatch(n))})


def _open(workspace, lang: str = "") -> _Pool:
    env = _env(workspace)
    runtime = _runtime(workspace, env)
    lang = str(lang or "") or _current(env)
    if not LANG.fullmatch(lang):
        raise ValueError("learned_invalid")
    return _Pool(workspace.home, runtime, lang, env)


def anything(workspace) -> bool:
    """Whether the present character learned or said something that stays with it."""
    from persona_agent.memory import SELF_FILE
    pool = _open(workspace)
    said = bonds.SelfBook(pool.runtime / SELF_FILE)
    said.who = lineage.present(workspace.home, pool.runtime, str(pool.env.get("PERSONA_NAME") or "").strip())["id"]
    return bool(said.own()) or any(_tab(cand, pool.live) == "in_use" for cand in pool.ledger.all())


def _live(home: Path, runtime: Path, env: dict, lin: lineage.PersonaLineage, pool: str) -> dict:
    """The scope the running character would use, as views._live_scope builds it."""
    version = str(env.get("PERSONA_VERSION") or "").strip()
    who = lineage.present(home, runtime, str(env.get("PERSONA_NAME") or "").strip())
    scope = evidence.normalize_scope({"lang": _current(env), "persona": who["label"],
                                      "persona_version": version})
    page = "".join(channels.learning_key(channels.DM_ROUTING_PREFIX + owner)
                   for owner in sorted(access.page_owner(runtime)))
    # The character reads only its own language's ledger.
    return {**scope, "root": lin.root(version), "page": page, "pool": pool}


def _gap(cand: dict, live: dict) -> str:
    """Why the character would not use this item now, as the agent's
    _scope_authorizes decides it; empty when it would."""
    scope = cand.get("scope") or {}
    if live["pool"] != live["lang"] or str(scope.get("lang") or "") != live["lang"]:
        return "lang"
    # Without a lineage for this version the current hash is unknown, so only the labels compare.
    if (any(str(scope.get(key) or "") != live[key] for key in ("persona", "persona_version"))
            or (live["root"] and evidence.persona_identity(scope) != live["root"])):
        return "persona"
    conv = str(scope.get("conv_id") or "")
    # A reset page chat never comes back; other chats may talk again.
    if live["page"] and channels.platform_of(conv) == access.PAGE_PLATFORM and conv != live["page"]:
        return "chat"
    return ""


def _secrets(env: dict) -> list[str]:
    values = {str(v or "").strip() for k, v in env.items() if k.upper().endswith(_SECRET_SUFFIXES)}
    return sorted((v for v in values if len(v) >= 8), key=len, reverse=True)


def _when(ts) -> float:
    return promotion.epoch(ts) if ts else 0.0


def _chat(conv: str) -> dict:
    """Where an item was learned, as the page names it; no persona keys."""
    key = dashboard._routing_key(conv)
    platform = channels.platform_of(key) if key else ""
    spec = conn.BY_KIND.get(platform)
    tail = key.split(":")[-1] if key else ""
    return {"id": key, "platform": platform, "name": list(spec.name) if spec else [platform, platform],
            "kind": "dm" if channels.is_dm(key) else "group",
            "tail": tail if len(tail) <= 8 else "…" + tail[-6:]}


def _tab(cand: dict, live: dict) -> str:
    """Where the panel lists an item: an item the character would not use in
    its own language is never counted or listed as in use or observed."""
    name = TAB_OF.get(str(cand.get("state") or ""), "")
    if name in ("in_use", "observing") and live["pool"] == live["lang"] and _gap(cand, live):
        return "set_aside"
    return name


def _row(cand: dict, live: dict) -> dict:
    history = cand.get("history") or []
    payload = cand.get("payload") or {}
    state = str(cand.get("state") or "")
    return {"id": cand.get("candidate_id", ""), "tab": _tab(cand, live),
            "state": state, "gap": _gap(cand, live),
            "kind": "wording" if cand.get("type") == candidates.TYPE_PAIR else "repeat",
            "said": dashboard._clip(cand.get("reply"), 400),
            "better": dashboard._clip(cand.get("better"), 400),
            "lesson": dashboard._clip(payload.get("lesson"), 300),
            "chat": _chat(str((cand.get("scope") or {}).get("conv_id") or "")),
            "when": _when(cand.get("created_at")),
            "changed": _when(history[-1].get("ts")) if history else 0.0}


def _order(cand: dict) -> tuple:
    history = cand.get("history") or [{}]
    return str(history[-1].get("ts") or ""), str(cand.get("created_at") or "")


def overview(workspace, lang: str = "", tab: str = "", limit: int = 30) -> dict:
    pool = _open(workspace, lang)
    if tab and tab not in TABS:
        raise ValueError("learned_invalid")
    tab = tab or "in_use"
    limit = max(1, min(int(limit or 30), MAX_LIMIT))
    rows = pool.ledger.all()
    totals = {name: 0 for name in TABS}
    placed = []
    for cand in rows:
        name = _tab(cand, pool.live)
        if not name:
            continue
        placed.append((name, cand))
        totals[name] += 1
    # Newest change first, so what was just decided is on top.
    shown = sorted((c for name, c in placed if name == tab), key=_order, reverse=True)
    current = _current(pool.env)
    langs = []
    for code in sorted(set(_pools(pool.runtime)) | {current, pool.lang}):
        count = len(rows) if code == pool.lang else len(
            candidates.CandidateLedger(pool.runtime / f"candidate_ledger.{code}.jsonl").all())
        langs.append({"code": code, "count": count, "current": code == current})
    payload = {"lang": pool.lang, "current": current, "langs": langs, "tab": tab,
               "running": workspace.services.running("agent"),
               "totals": totals, "count": totals[tab],
               "items": [_detail(pool, c) for c in shown[:limit]]}
    return dashboard._scrub(payload, _secrets(pool.env))


# ------------------------------------------------------------- one item ----

def _expires(pool: _Pool, cand: dict) -> float:
    """When an observed item is set aside if no new reaction arrives, as
    learning._expire_observing; 0 while nothing sets it aside."""
    if not pool.observe_days:
        return 0.0
    newest = promotion.newest_reaction(cand, pool.index.linked(cand), pool.index.related(cand),
                                       policy=pool.policy)
    return newest + pool.observe_days * 86400.0 if newest else 0.0


def _event(ev: dict) -> dict:
    # The page's own chat sends under a placeholder; the page names its person.
    page = ev.get("kind") == evidence.KIND_REACTION and ev.get("platform") == access.PAGE_PLATFORM
    return {"who": "" if page else dashboard._clip(ev.get("speaker_name") or "", 64), "self": page,
            "said": dashboard._clip(ev.get("reaction_text"), 500), "when": _when(ev.get("ts"))}


def _actions(pool: _Pool, cand: dict) -> tuple[list[str], str]:
    """A person's optional verbs for this item, and the wording bringing it
    back would retire."""
    legal = dashboard._allowed_actions(str(cand.get("state") or ""), cand)
    verbs = [verb for verb, action in VERBS.items() if action in legal]
    # Using an item the character would not use changes nothing it says.
    if _gap(cand, pool.live) in FINAL_GAPS:
        verbs = [verb for verb in verbs if verb != "bring_back"]
    replaces = ""
    if "bring_back" in verbs:
        rivals = promotion.active_rivals(cand, pool.ledger.all(), policy=pool.policy)
        if rivals:
            replaces = dashboard._clip(rivals[0].get("better"), 400)
    return verbs, replaces


def _detail(pool: _Pool, cand: dict) -> dict:
    events = {e.get("event_id"): e for e in pool.log.many(cand.get("evidence") or [])}
    linked = sorted((events[eid] for eid in cand.get("evidence") or [] if eid in events),
                    key=lambda ev: _when(ev.get("ts")))
    verbs, replaces = _actions(pool, cand)
    steps = cand.get("history") or []
    successor = pool.ledger.get(cand.get("superseded_by") or "") if cand.get("superseded_by") else None
    observed = cand.get("state") == candidates.STATE_PROPOSED
    return {**_row(cand, pool.live), "lang": pool.lang,
            "events": [_event(ev) for ev in linked[-MAX_EVIDENCE:]],
            "actions": verbs, "replaces": replaces,
            "replacedBy": dashboard._clip(successor.get("better"), 400) if successor else "",
            "expires": _expires(pool, cand) if observed else 0.0,
            "decided": None if observed or not steps else dashboard.decided_by(steps[-1])}


def item(workspace, cid: str, lang: str = "") -> dict:
    if not CANDIDATE_ID.fullmatch(str(cid or "")):
        raise ValueError("learned_invalid")
    pool = _open(workspace, lang)
    cand = pool.ledger.get(cid)
    if cand is None:
        raise ValueError("learned_unknown")
    return dashboard._scrub(_detail(pool, cand), _secrets(pool.env))


# --------------------------------------------------------------- decide ----

def _local(pool: _Pool, cid: str, action: str) -> None:
    """The decision written straight to the files, as `personagent learned` does."""
    ledger = pool.ledger
    with _deciding:
        try:
            lock = FileLock(pool.runtime / ".learned-page.lock", timeout=5).acquire()
        except LockUnavailable:
            raise ValueError("learned_busy") from None
        try:
            cand = ledger.get(cid)
            if cand is None or action not in dashboard._allowed_actions(
                    str(cand.get("state") or ""), cand):
                raise ValueError("learned_changed")
            ts = datetime.now().isoformat(timespec="seconds")
            if not (dashboard._restore(pool, cid, ts, REASON) if action == "restore"
                    else ledger.rollback(cid, ts=ts, actor=ACTOR, reason=REASON)):
                raise ValueError("learned_changed")
            if not pool.rebuild():
                raise ValueError("learned_failed")
        finally:
            lock.release()


async def decide(workspace, payload: dict) -> dict:
    cid, verb = str(payload.get("id") or ""), str(payload.get("action") or "")
    if verb not in VERBS or not CANDIDATE_ID.fullmatch(cid):
        raise ValueError("learned_invalid")
    pool = await asyncio.to_thread(_open, workspace, str(payload.get("lang") or ""))
    cand = pool.ledger.get(cid)
    if cand is None:
        raise ValueError("learned_unknown")
    if verb == "bring_back" and _gap(cand, pool.live) in FINAL_GAPS:
        raise ValueError("learned_scope")
    if verb not in _actions(pool, cand)[0]:
        raise ValueError("learned_changed")
    action = VERBS[verb]
    # The running character holds its own pool's state, so it decides there.
    remote = None
    if pool.lang == _current(pool.env) and workspace.services.running("agent"):
        try:
            remote = await workspace._activity_call(
                "POST", f"/api/dashboard/candidates/{cid}/{action}", json={"reason": REASON})
        except ValueError as exc:
            raise ValueError("learned_changed" if str(exc) == "activity_changed"
                             else "learned_unavailable") from None
    if remote is None or remote.get("off"):
        await asyncio.to_thread(_local, pool, cid, action)
    return await asyncio.to_thread(item, workspace, cid, pool.lang)


def mount(app, workspace, body) -> None:
    @app.get("/api/learned")
    async def learned_overview(lang: str = "", tab: str = "", limit: int = 30):
        return await asyncio.to_thread(overview, workspace, lang, tab, limit)

    @app.post("/api/learned/decide")
    async def learned_decide(request: Request):
        return await decide(workspace, await body(request))
