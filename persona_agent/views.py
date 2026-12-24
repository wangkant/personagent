"""Seed and learned data kept fresh on disk: pools, promoted views, filters, lorebook."""
from __future__ import annotations

import json
import logging
import re
from functools import partial
from pathlib import Path

from . import channels
from . import chatlangs
from . import evidence as evidence_mod
from .home import resource
from .paths import parse_jsonl, read_jsonl, resolve_seed_lang_file
from .ranking import row_fields
from .storage import shorten
from .textproc import _TYPOGRAPHY_MAP, TextProcessing

logger = logging.getLogger("agent")

# Refused outright by the reply's character policy, or rewritten by it.
_UNSAFE = str.maketrans({c: " " for c in "[]<>{}|*`·→…"}
                        | {";": ",", "；": "，", "。": " ", "—": " "})


def _clip(text, limit: int = 60) -> str:
    """Chat text for one summary line: one line, policy-safe, at most
    `limit` characters."""
    s = " ".join(str(text or "").translate(_TYPOGRAPHY_MAP).translate(_UNSAFE).split())
    return s if len(s) <= limit else s[:limit - 3].rstrip() + "..."


class DataViews:
    @staticmethod
    def _save_json(path: Path, obj, label: str) -> bool:
        try:
            shorten(path, json.dumps(obj, ensure_ascii=False, indent=2))
        except OSError as e:
            logger.warning("[Agent] %s save failed: %s", label, e)
            return False
        return True

    def _reload_if_stale(self, paths, stamp_attr: str, load) -> None:
        """Run `load()` when a file in `paths` changed since the stamp kept in
        `stamp_attr`. An error from `load` is the caller's: the stamp stays,
        so the next turn loads again."""
        stamp = self._pool_stamp(paths)
        if stamp == getattr(self, stamp_attr):
            return
        load()
        setattr(self, stamp_attr, stamp)

    def _reload_pool_if_stale(self, files, stamp_attr: str, load, name: str) -> None:
        """`_reload_if_stale` for a retrieval pool, which keeps its cache
        through a read error. The promoted views must not: see there."""
        try:
            self._reload_if_stale(files, stamp_attr, load)
        except OSError as e:
            logger.warning("[Agent] %s reload failed: %s", name, e)

    def _reload_examples_if_stale(self) -> None:
        """Hot-reload the seed + runtime example pools when either file changes."""
        files = (self.examples_seed_file, self.examples_file)

        def load() -> None:
            self._examples_cache = self._read_pool(*files)

        self._reload_pool_if_stale(files, "_examples_mtime", load, "examples.jsonl")

    def _reload_pairs_if_stale(self) -> None:
        """Hot-reload the seed + runtime preference pairs (rating=better only)."""
        files = (self.feedback_seed_file, self.feedback_file)

        def load() -> None:
            self._pairs_cache = [r for r in self._read_pool(*files)
                                 if self._is_better_pair(r)]

        self._reload_pool_if_stale(files, "_pairs_mtime", load, "feedback.jsonl")

    def _live_scope(self, conv_id: str) -> dict:
        """This turn's scope, normalised the way the ledger stores one."""
        return evidence_mod.normalize_scope({
            "lang": self.agent_lang,
            "platform": channels.platform_of(conv_id) if conv_id else "",
            "conv_id": conv_id,
            "persona": self.character["label"],
            "persona_hash": self.persona_hash,
            "persona_version": self.persona_version,
        })

    def _scope_authorizes(self, scope, current_scope: dict,
                          identity: str | None = None) -> bool:
        """May a promoted row with ``scope`` reach a prompt in ``current_scope``?
        Persona is compared through its lineage, everything else exactly.
        Pass ``identity`` (self.persona_identity) when checking many rows."""
        if identity is None:
            # Read first: reading it registers the lineage the lookup below uses.
            identity = self.persona_identity
        return (all(str(scope.get(key) or "") == str(value or "")
                    for key, value in current_scope.items() if key != "persona_hash")
                and evidence_mod.persona_identity(scope) == identity)

    def _learned_summary(self, group_id: str, lang: str = "", owner: bool = False) -> str:
        """What people taught the character in this chat, in its own words and chat
        language `lang` (default: the agent's); the owner hears where the rest is."""
        say = chatlangs.spec(lang or self.chat_lang).learned_text
        current_scope = self._live_scope(group_id)
        identity = self.persona_identity
        self._reload_views_if_stale()

        def latest(rows: list[dict], most: int) -> list[dict]:
            return [r for r in rows if self._scope_authorizes(r.get("scope"), current_scope, identity)][:-most - 1:-1]

        lines = [say["pair"].format(was=_clip(r.get("reply")), better=_clip(r.get("better")))
                 for r in latest(self._view_pairs_cache, 3)]
        lines += [say["liked"].format(reply=_clip(r.get("reply"))) for r in latest(self._view_examples_cache, 2)]
        # One line the character policy refuses must not take the others with it.
        kept: list[str] = []
        for line in lines or [say["none"]]:
            text = "\n".join([*kept, line])
            if TextProcessing._sanitize_reply(text, self.agent_lang, self.reply_style) == text:
                kept.append(line)
        return "\n".join([*(kept or [say["none"]]), *([say["where"]] if owner else [])])

    def _reload_views_if_stale(self) -> None:
        """Hot-reload the promoted views, the only rows automatic learning can
        put in a prompt; a rollback takes effect on the next turn. A read
        error is raised, never met by keeping rows that may be rolled back."""
        def load(path: Path, attr: str, pairs_only: bool) -> None:
            rows = read_jsonl((path,))
            if pairs_only:
                rows = [r for r in rows if self._is_better_pair(r)]
            setattr(self, attr + "_cache", self._tag_rows(rows))

        for path, attr, pairs_only in (
            (self.promoted_examples_file, "_view_examples", False),
            (self.promoted_feedback_file, "_view_pairs", True),
        ):
            self._reload_if_stale(
                (path,), attr + "_stamp", partial(load, path, attr, pairs_only))

    @staticmethod
    def _is_better_pair(r: dict) -> bool:
        return bool(r.get("rating") == "better" and r.get("better") and r.get("reply"))

    @staticmethod
    def _tag_rows(rows: list) -> list:
        """Precompute the per-row retrieval fields once at load, not per turn."""
        for rec in rows:
            rec["_rt"] = row_fields(rec)
        return rows

    @staticmethod
    def _read_seed(path: Path) -> list:
        rows = read_jsonl((path,))
        for rec in rows:
            rec["_seed"] = True  # ranked below what this deployment learned
        return rows

    @staticmethod
    def _pool_stamp(paths, *, strict: bool = False) -> tuple:
        """Identity, nanosecond mtime and size per file; `strict` raises on an
        unreadable (not absent) file."""
        out: list = []
        for p in paths:
            try:
                st = p.stat()
                out.append((st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size))
            except FileNotFoundError:
                out.append((0, 0, 0, 0))
            except OSError:
                if strict:
                    raise
                out.append((0, 0, 0, 0))
        return tuple(out)

    @classmethod
    def _read_pool(cls, seed: Path, runtime: Path) -> list:
        """Seed rows then runtime rows, tagged. A runtime read error raises,
        so the caller keeps its cache and retries on the next turn."""
        try:
            blob = runtime.read_bytes()
        except FileNotFoundError:
            blob = b""
        return cls._tag_rows(cls._read_seed(seed) + parse_jsonl(blob))

    def _reload_json_if_stale(self, path: Path, attr: str, parse,
                              name: str, unit: str) -> None:
        """Re-read a changed JSON config; a missing file empties
        the cache. `parse(data)` returns the entries to cache."""
        try:
            stamp = self._pool_stamp((path,), strict=True)
        except OSError as exc:
            logger.warning("[Agent] %s stat failed: %s", name, exc)
            return
        if stamp == ((0, 0, 0, 0),):
            setattr(self, attr + "_cache", [])
            setattr(self, attr + "_stamp", stamp)
            return
        if stamp == getattr(self, attr + "_stamp"):
            return
        try:
            entries = parse(json.loads(path.read_text(encoding="utf-8-sig")))
            setattr(self, attr + "_cache", entries)
            setattr(self, attr + "_stamp", stamp)
            logger.info("[Agent] %s loaded %d %s", name, len(entries), unit)
        except Exception as e:
            logger.warning("[Agent] %s.json load failed: %s", name, e)

    def _reload_filters_if_stale(self) -> None:
        self._reload_json_if_stale(self.output_filter_file, "_filters", parse_filters,
                                   "output_filter", "rules")

    def _apply_output_filter(self, reply: str) -> tuple[str, str]:
        """Pre-send regex net: (filtered_reply, blocked_reason); a reason drops
        the whole reply."""
        self._reload_filters_if_stale()
        if not self._filters_cache or not reply:
            return reply, ""
        for f in self._filters_cache:
            m = f["regex"].search(reply)
            if not m:
                continue
            if f["action"] == "reject":
                return "", f"{f['name']} ({f['reason']})"
            if f["action"] == "replace":
                reply = f["regex"].sub(f.get("replacement", ""), reply)
        return reply.strip(), ""

    def _reload_lorebook_if_stale(self) -> None:
        self._reload_json_if_stale(self.lorebook_file, "_lorebook", parse_lorebook,
                                   "lorebook", "entries")


def parse_filters(data) -> list:
    """The output filter rules the agent applies; a rule whose pattern does
    not compile is left out. A file of the wrong shape raises."""
    raw = data.get("filters", []) if isinstance(data, dict) else data
    compiled = []
    for f in raw:
        pat = f.get("pattern")
        if not pat:
            continue
        try:
            compiled.append({
                "name": f.get("name", "?"),
                "regex": re.compile(pat, re.IGNORECASE | re.DOTALL),
                "action": f.get("action", "reject"),
                "replacement": f.get("replacement", ""),
                "reason": f.get("reason", ""),
            })
        except re.error as e:
            logger.warning("[Agent] output_filter '%s' regex compile failed: %s",
                           f.get("name"), e)
    return compiled


def parse_lorebook(data) -> list:
    """The lorebook entries the agent uses, highest priority first; one without content, or
    without keywords unless it is always used, is left out. A file of the wrong shape raises."""
    raw = data.get("entries", []) if isinstance(data, dict) else data
    entries = []
    for e in raw:
        kws, always = e.get("keywords") or [], e.get("always") is True
        if not (kws or always) or not e.get("content"):
            continue
        entries.append({
            "name": e.get("name", "?"),
            "keywords": [str(k).lower() for k in kws],
            "content": e["content"],
            "priority": int(e.get("priority", 100)),
            "always": always,
        })
    entries.sort(key=lambda x: -x["priority"])
    return entries


LORE_USED_FILE = "lore_used.json"


def lore_used(folder: Path) -> dict[str, int]:
    """{text_key of a lorebook entry's content: when it was last in a prompt}, kept beside the memories."""
    try:
        return json.loads((folder / LORE_USED_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# (stem, extension) of the data files a home may replace, as the page names them.
DATA_FILES = {"lorebook": ("lorebook", "json"), "filters": ("output_filter", "json"),
              "examples": ("examples", "jsonl")}


def data_file_status(root: Path, lang: str, kind: str) -> dict:
    """Where one kind of data file comes from and how much of it the agent can
    use: {path, own, count, skipped, error}; `error` is {} or {reason, line, column}."""
    stem, ext = DATA_FILES[kind]
    path = resolve_seed_lang_file(stem, ext, lang, root)
    own_dir = (Path(root) / "data").resolve()
    own = path.exists() and path.parent.resolve() == own_dir and own_dir != resource("data").resolve()
    found = {"path": str(path), "own": own, "count": 0, "skipped": 0, "error": {}}
    if not path.exists():
        return found
    try:
        blob = path.read_bytes()
    except OSError:
        found["error"] = {"reason": "unreadable"}
        return found
    if kind == "examples":
        lines = [line for line in blob.decode("utf-8", "replace").splitlines() if line.strip()]
        found["count"] = len(parse_jsonl(blob))
        found["skipped"] = len(lines) - found["count"]
        return found
    try:
        data = json.loads(blob.decode("utf-8-sig"))
    except UnicodeDecodeError:
        found["error"] = {"reason": "encoding"}
        return found
    except json.JSONDecodeError as exc:
        found["error"] = {"reason": "syntax", "line": exc.lineno, "column": exc.colno}
        return found
    try:
        used = (parse_lorebook if kind == "lorebook" else parse_filters)(data)
        raw = data.get("entries" if kind == "lorebook" else "filters", []) \
            if isinstance(data, dict) else data
    except Exception:
        found["error"] = {"reason": "shape"}
        return found
    found["count"] = len(used)
    found["skipped"] = max(0, len(raw) - len(used))
    return found
