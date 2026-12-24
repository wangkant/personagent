"""The lorebook panel: the background notes the character uses, read and
imported here and saved with the settings, and where its word filters and
example dialogues come from."""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from fastapi import Request

from ..embeddings import text_key
from ..settings import AgentSettings, content_lang
from ..views import DATA_FILES, data_file_status, lore_used, parse_lorebook
from .learned import _env, _runtime

# The loader has no limits of its own; these keep one file and one prompt sane.
MAX_ENTRIES = 200
MAX_KEYWORDS = 200
MAX_KEYWORD = 100
MAX_CONTENT = 4000
MAX_NAME = 80
PRIORITY_RANGE = (-9999, 9999)
DEFAULT_PRIORITY = 100
# A whole lorebook or an imported file is larger than the page's usual request.
MAX_REQUEST = 1_000_000
FIELDS = ("keywords", "content", "name")
# Why an imported entry was left out, and what an entry lost on the way in.
SKIP_REASONS = ("disabled", "no_keywords", "no_text", "invalid", "duplicate")
PARTLY = ("secondary",)
_SPLIT = re.compile(r"[,，、\n]")

ERRORS: frozenset[str] = frozenset(
    {f"lore_invalid:{i}:{field}" for i in range(MAX_ENTRIES) for field in FIELDS}
    | {"lore_too_many", "lore_changed", "lore_import_unknown"})


def _bad(index: int, field: str) -> ValueError:
    return ValueError(f"lore_invalid:{index}:{field}")


def _keywords(raw) -> list[str] | None:
    if isinstance(raw, str):
        raw = _SPLIT.split(raw)
    if not isinstance(raw, list):
        return None
    seen: list[str] = []
    for item in raw:
        if isinstance(item, (dict, list)) or item is None:
            return None
        word = " ".join(str(item).split())
        if word and word.lower() not in (s.lower() for s in seen):
            seen.append(word)
    return seen


def clean_entry(raw, index: int) -> dict:
    """One entry as it is written to the file, or a ValueError naming the field."""
    if not isinstance(raw, dict):
        raise _bad(index, "content")
    keywords, always = _keywords(raw.get("keywords") or []), raw.get("always") is True
    if (keywords is None or not (keywords or always) or len(keywords) > MAX_KEYWORDS
            or any(len(k) > MAX_KEYWORD for k in keywords)):
        raise _bad(index, "keywords")
    content = str(raw.get("content") or "").replace("\r\n", "\n").strip()
    if not content or len(content) > MAX_CONTENT:
        raise _bad(index, "content")
    name = " ".join(str(raw.get("name") or "").split())
    if len(name) > MAX_NAME:
        raise _bad(index, "name")
    # The prompt shows the name; the loader's "?" says nothing.
    return {"name": name or (keywords or content.splitlines())[0][:MAX_NAME], "keywords": keywords,
            "content": content, "priority": _int_or(raw.get("priority"), DEFAULT_PRIORITY),
            **({"always": True} if always else {})}


def _int_or(value, default: int) -> int:
    try:
        number = int(value) if not isinstance(value, bool) else default
    except (TypeError, ValueError):
        return default
    return max(PRIORITY_RANGE[0], min(PRIORITY_RANGE[1], number))


def _skip_reason(shaped: dict, error: ValueError) -> str:
    field = str(error).rsplit(":", 1)[-1]
    if field == "keywords" and not _keywords(shaped.get("keywords")):
        return "no_keywords"
    if field == "content" and not str(shaped.get("content") or "").strip():
        return "no_text"
    return "invalid"


def convert(data) -> tuple[list[dict], dict[str, int], dict[str, int]]:
    """(entries, skipped by reason, what was taken only in part) from personagent's
    own lorebook or a SillyTavern World Info export."""
    if isinstance(data, dict) and isinstance(data.get("data"), dict) \
            and isinstance(data["data"].get("character_book"), dict):
        data = data["data"]["character_book"]  # a character card with its book inside
    if isinstance(data, list):
        raw = data
    elif isinstance(data, dict) and isinstance(data.get("entries"), (list, dict)):
        raw = data["entries"]
        raw = list(raw.values()) if isinstance(raw, dict) else raw
    else:
        raise ValueError("lore_import_unknown")
    entries: list[dict] = []
    skipped = dict.fromkeys(SKIP_REASONS, 0)
    partly = dict.fromkeys(PARTLY, 0)
    for item in raw:
        if not isinstance(item, dict):
            skipped["invalid"] += 1
            continue
        if item.get("disable") is True or item.get("enabled") is False:
            skipped["disabled"] += 1
            continue
        if "keywords" in item:
            shaped = item
        else:
            order = next((item[k] for k in ("order", "insertion_order", "priority") if k in item),
                         DEFAULT_PRIORITY)
            shaped = {"keywords": item.get("key", item.get("keys")),
                      "content": item.get("content"),
                      "name": item.get("comment") or item.get("name") or "",
                      "priority": _int_or(order, DEFAULT_PRIORITY), "always": item.get("constant")}
        try:
            entry = clean_entry(shaped, len(entries))
        except ValueError as error:
            skipped[_skip_reason(shaped, error)] += 1
            continue
        if any(e["keywords"] == entry["keywords"] and e["content"] == entry["content"] for e in entries):
            skipped["duplicate"] += 1
            continue
        entries.append(entry)
        if _keywords(item.get("keysecondary", item.get("secondary_keys"))):
            partly["secondary"] += 1
    return entries, skipped, partly


def _stamp(path: Path) -> str:
    try:
        st = path.stat()
    except OSError:
        return "absent"
    return f"{st.st_mtime_ns}:{st.st_size}"


class Lore:
    def __init__(self, workspace):
        self.ws = workspace

    @property
    def home(self) -> Path:
        return self.ws.home

    def _lang(self) -> str:
        return content_lang(self.ws.config().get("AGENT_LANG"))

    def _editable(self, path: Path) -> tuple[dict, list[dict]]:
        """The file's other top-level keys and the entries the loader uses, in file order."""
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        parse_lorebook(data)  # raises on a shape the agent cannot read
        raw = data.get("entries", []) if isinstance(data, dict) else data
        rest = {k: v for k, v in data.items() if k != "entries"} if isinstance(data, dict) else {}
        entries = []
        env = _env(self.ws)
        times = lore_used((_runtime(self.ws, env) / (env.get("MEMORY_FILE") or AgentSettings.memory_file)).parent)
        for item in raw:
            kws, always = item.get("keywords") or [], item.get("always") is True
            if not (kws or always) or not item.get("content"):
                continue
            entries.append({"name": str(item.get("name") or ""),
                            "keywords": [str(k) for k in kws] if isinstance(kws, list) else [str(kws)],
                            "content": str(item["content"]),
                            "priority": int(item.get("priority", DEFAULT_PRIORITY)),
                            "always": always, "used": times.get(text_key(str(item["content"])), 0)})
        return rest, entries

    def view(self) -> dict:
        lang = self._lang()
        lore = data_file_status(self.home, lang, "lorebook")
        path = Path(lore["path"])
        entries: list[dict] = []
        if lore["own"] and not lore["error"]:
            try:
                entries = self._editable(path)[1]
            except Exception:
                lore["error"] = {"reason": "shape"}
        stem, ext = DATA_FILES["lorebook"]
        target = path if lore["own"] else self.home / "data" / f"{stem}.{lang}.{ext}"
        return {"lang": lang, "own": lore["own"], "path": str(path),
                "file": str(target), "error": lore["error"], "skipped": lore["skipped"],
                "entries": entries, "stamp": _stamp(path) + (":own" if lore["own"] else ":none"),
                "filters": data_file_status(self.home, lang, "filters"),
                "examples": data_file_status(self.home, lang, "examples"),
                "limits": {"entries": MAX_ENTRIES, "keywords": MAX_KEYWORDS, "keyword": MAX_KEYWORD,
                           "content": MAX_CONTENT, "name": MAX_NAME, "priority": list(PRIORITY_RANGE)}}

    def rest(self, path: Path) -> dict:
        """What else the file holds beside its entries, kept by a save."""
        try:
            return self._editable(path)[0]
        except Exception:
            return {}

    @staticmethod
    def import_file(payload: dict) -> dict:
        """Entries converted from an uploaded file; nothing is written until saved.
        A file with nothing usable still answers, so the page can say why."""
        entries, skipped, partly = convert(payload.get("data"))
        return {"entries": entries, "skipped": sum(skipped.values()),
                "reasons": {k: n for k, n in skipped.items() if n},
                "partly": {k: n for k, n in partly.items() if n}}


def mount(app, workspace, body) -> None:
    lore = Lore(workspace)

    @app.get("/api/lore")
    async def lore_view():
        return await asyncio.to_thread(lore.view)

    @app.post("/api/lore/import")
    async def lore_import(request: Request):
        return await asyncio.to_thread(lore.import_file, await body(request, MAX_REQUEST))
