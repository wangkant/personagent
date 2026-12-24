"""Persona lineage: which persona-document hashes count as the same character.

Every hash seen under one PERSONA_VERSION is one character for learning
scope, so editing the document orphans nothing; a new PERSONA_VERSION starts a
clean slate. `characters` holds who has lived in this home: a rename or an edit
keeps the character, another persona is another one, and one that returns is
known again."""
from __future__ import annotations

import json
import logging
from pathlib import Path

from .storage import atomic_write_text

logger = logging.getLogger("agent")

FILE_NAME = "persona_lineage.json"

_GRAM = 8
#: Two of the shipped characters share under 0.2 of their text, in any language.
_ALIKE = 0.3


def _grams(row: dict) -> set[str]:
    text = " ".join(row["text"].replace(row["name"] or "\n", "").lower().split())
    return {text[i:i + _GRAM] for i in range(len(text) - _GRAM + 1)}


def _same_character(a: dict, b: dict) -> bool:
    if a["ready"] and b["ready"]:
        return a["ready"] == b["ready"]
    mine, other = _grams(a), _grams(b)
    fewer = min(len(mine), len(other))
    return not fewer or len(mine & other) >= _ALIKE * fewer


def present(home: Path, runtime: Path, name: str) -> dict:
    """Who a home's character is, read without the running character."""
    try:
        text = (home / "persona.txt").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        text = ""
    return PersonaLineage(runtime / FILE_NAME).character(name, text, save=False)


def _ready(text: str, name: str) -> str:
    """The ready character `text` is, in any language, or ""."""
    from . import setup_wizard as sw
    shipped = sw.shipped_persona(text)
    return shipped[0] if shipped else sw.earlier_character(text, name)


class PersonaLineage:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lineages: dict[str, list[str]] = {}
        #: [{id, name, text, ready, label}], the present one last.
        self._characters: list[dict] = []
        self._unreadable = False
        self._load()

    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            return
        except (OSError, ValueError) as exc:
            self._unreadable = True
            logger.error("[Agent] persona lineage unreadable (%s): %s", self.path, exc)
            return
        raw = data.get("lineages") if isinstance(data, dict) else None
        if not isinstance(raw, dict):
            self._unreadable = True
            logger.error("[Agent] persona lineage malformed (%s)", self.path)
            return
        for version, hashes in raw.items():
            if isinstance(hashes, list):
                self._lineages[str(version)] = [str(h) for h in hashes if h]
        rows = data.get("characters")
        self._characters = [row for row in rows if isinstance(row, dict) and isinstance(row.get("id"), int) and all(
            isinstance(row.get(k), str) for k in ("name", "text", "ready", "label"))] if isinstance(rows, list) else []

    def _save(self) -> None:
        # An unparsed file still holds history that cannot be rebuilt.
        if self._unreadable:
            raise OSError(f"lineage did not parse, refusing to overwrite {self.path}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(self.path, json.dumps(
            {"lineages": self._lineages, "characters": self._characters}, ensure_ascii=False, indent=2) + "\n")

    def character(self, name: str, text: str, *, save: bool = True) -> dict:
        """Who the persona `text` under `name` is: the present character for a
        rename or an edit, an earlier one that is back, else a new one. `label`
        is the name its learned items carry, which a rename leaves alone."""
        now = self._characters[-1] if self._characters else None
        if now and (not text or (now["name"], now["text"]) == (name, text)):
            return now
        row = {"id": 1 + max((c["id"] for c in self._characters), default=0),
               "name": name, "text": text, "ready": _ready(text, name), "label": name}
        old = next((c for c in reversed(self._characters) if _same_character(c, row)), None)
        if old:
            row.update(id=old["id"], label=old["label"])
        if save:
            self._characters = [c for c in self._characters if c is not old] + [row]
            try:
                self._save()
            except OSError as exc:
                logger.warning("[Agent] persona lineage not saved (%s): %s", self.path, exc)
        return row

    def versions(self) -> dict[str, list[str]]:
        return {k: list(v) for k, v in self._lineages.items()}

    def hashes(self, version: str) -> list[str]:
        return list(self._lineages.get(version or "", []))

    def root(self, version: str) -> str:
        hashes = self._lineages.get(version or "")
        return hashes[0] if hashes else ""

    def extend(self, version: str, persona_hash: str) -> tuple[str, bool]:
        """Record ``persona_hash`` under ``version``. Returns (root, extended):
        ``extended`` is True when the hash was new to an existing lineage, i.e.
        the persona document changed and earlier revisions stay in scope."""
        version = version or ""
        hashes = self._lineages.setdefault(version, [])
        if persona_hash in hashes:
            return hashes[0], False
        was_empty = not hashes
        hashes.append(persona_hash)
        try:
            self._save()
        except OSError as exc:
            # Undone, or the early return above would swallow every retry.
            hashes.remove(persona_hash)
            logger.warning("[Agent] persona lineage not saved (%s): %s", self.path, exc)
            return (hashes[0] if hashes else persona_hash), not was_empty
        return hashes[0], not was_empty

    def adopt(self, version: str, persona_hash: str) -> bool:
        """Add a hash from before the lineage existed (operator recovery); a
        failed write raises, unlike ``extend``."""
        version = version or ""
        hashes = self._lineages.setdefault(version, [])
        if persona_hash in hashes:
            return False
        hashes.append(persona_hash)
        try:
            self._save()
        except OSError:
            hashes.remove(persona_hash)
            raise
        return True
