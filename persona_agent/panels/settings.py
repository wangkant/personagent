"""The settings the page shows and saves. A save names only what changed: it is
checked whole before anything is written, `.env` is written last, and the
character starts anew once at most."""
from __future__ import annotations

import asyncio
import contextlib
from datetime import datetime
import functools
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import threading
from urllib.parse import urlsplit

from dotenv import dotenv_values
from fastapi import Request

from .. import access, approvals, charcard, langs
from .. import setup_wizard as sw
from ..config_env import env_bool, env_int, parse_tz_offset
from ..connections import BY_KIND, FieldError
from ..endpoints import chat_completions_url, model_problem, note_check
from ..home import resource
from ..settings import AgentSettings
from ..storage import LockUnavailable, atomic_write_text, dated_copy, file_stamp, replace
from . import detect
from .lore import MAX_ENTRIES, MAX_REQUEST, Lore, clean_entry

# Reply length bounds and charsets, as textproc.ReplyStyle clamps them.
MIN_REPLY_CHARS, MAX_REPLY_CHARS = 50, 800
CHARSETS = ("ellipsis", "music", "arrows")
MAX_LOG_DAYS = 3650
MAX_JOINS = 10_000
MAX_KEY = 4096
#: With whom the character speaks first, as the page names it -> PROACTIVE_ENABLED.
SPEAKS_FIRST = {"never": "false", "me": "me", "all": "true"}
# Platforms a setting may name: the ones the page knows, or QQ through NapCat.
PLATFORM_KINDS = frozenset(BY_KIND) | {"qq"}
# Read again on every call, or shown by the page alone: no restart is needed.
LIVE = frozenset({"UPDATE_CHECK_ENABLED", "PERSONA_AVATAR"})
#: What a save may name, by part, in the order the parts are read: the later ones look at the earlier.
FIELDS = {
    "model": ("provider", "baseUrl", "model", "key", "keyFrom"),
    "backup": ("baseUrl", "model", "key"),
    "judge": ("model",),
    "you": ("name", "relationship", "ids"),
    "character": ("key", "name", "lang", "avatar", "persona", "renew"),
    "speaks": ("joins", "first", "firstApps", "tz"),
    "style": ("emoji", "charsets", "maxChars"),
    "memory": ("days", "learn", "learnOnlyMe", "shareRooms"),
    "access": ("groups", "people"),
    "search": ("key",),
    "vision": ("enabled", "sameAsChat", "baseUrl", "model", "key"),
    "app": ("updates",),
    "notes": ("stamp", "entries"),
}

ERRORS: frozenset[str] = frozenset({
    "busy", "save_failed", "invalid_value", "invalid_provider", "invalid_url", "https_required",
    "key_required", "key_again", "key_malformed", "key_rejected", "model_required", "model_limited",
    "model_no_balance", "model_not_found", "model_no_network", "model_unreachable", "vision_unsupported",
    "invalid_character", "name_required", "invalid_your_name", "invalid_persona",
    "tuning_card_broken", "tuning_card_outside"})


def _no(field: str, code: str = "invalid_value") -> FieldError:
    return FieldError(code, field)


# ---- one value


def _expands(text: str) -> bool:
    """Would dotenv read `text` back as another setting? It expands ${VAR}
    even inside quotes, so ${LLM_API_KEY} saved as a vision key is the chat key."""
    return "${" in str(text)


def _endpoint(value, field: str) -> str:
    """An OpenAI-compatible base URL: https, or http only on this computer."""
    base = str(value or "").strip()
    parsed = urlsplit(base)
    if (parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username or parsed.password
            or _expands(base) or len(base) > 512 or any(c.isspace() for c in base)):
        raise _no(field, "invalid_url")
    if parsed.scheme == "http" and parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise _no(field, "https_required")
    return base


def _key(part: dict, field: str) -> str | None:
    """A typed key; "" where the saved one is to go, None where it stays."""
    if part.get("key", "") is None:
        return ""
    key = str(part.get("key", "")).strip()
    if len(key) > MAX_KEY or not key.isascii() or any(c.isspace() for c in key) or _expands(key):
        # Pasted with other words around it: no service would take it.
        raise _no(field, "key_malformed")
    return key or None


def _model_name(value, field: str, *, needed: bool = True) -> str:
    text = str(value or "").strip()
    if not text and not needed:
        return ""
    if not text or len(text) > 256 or _expands(text) or any(c.isspace() or not c.isprintable() for c in text):
        raise _no(field, "model_required")
    return text


def _line(value, field: str, code: str = "invalid_value") -> str:
    """One line of text dotenv reads back unchanged."""
    text = " ".join(str(value or "").split())
    if len(text) > 64 or _expands(text) or not text.isprintable():
        raise _no(field, code)
    return text


def _flag(value, field: str) -> str:
    if not isinstance(value, bool):
        raise _no(field)
    return "true" if value else "false"


def _number(value, field: str, low: int, high: int) -> int:
    text = "" if isinstance(value, bool) else str(value).strip()
    if not text.isdecimal() or not low <= int(text) <= high:
        raise _no(field)
    return int(text)


_PLATFORM = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*")


def _odd_id(entry: str) -> bool:
    """An entry that names no account: a bare one is a QQ number, so
    "telegram-100" or "my QQ" would be saved as QQ ids and close every QQ
    group; a prefixed one needs a platform's name before the colon."""
    prefix, sep, rest = entry.partition(":")
    if not sep:
        return not entry.isascii() or not entry.isdigit()
    return not _PLATFORM.fullmatch(prefix) or (prefix.lower() == "qq" and not rest.isdigit())


def _ids(value, field: str, natives=()) -> str:
    if not isinstance(value, list) or len(value) > 500:
        raise _no(field)
    entries = access.split_ids(",".join(str(e) for e in value).replace("，", ","))
    if any(len(e) > 160 or access.is_malformed(e) or _odd_id(e) or _expands(e)
           or any(c.isspace() or not c.isprintable() or c in "#'\"" for c in e) for e in entries):
        raise _no(field)
    return ",".join(access.canonical_ids(entries, native_platforms=natives))


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def _auto_tz(values: dict) -> float:
    if langs.content(langs.normalize(values.get("AGENT_LANG")) or "en") == "zh":
        return 8.0
    offset = datetime.now().astimezone().utcoffset()
    return offset.total_seconds() / 3600 if offset is not None else 0.0


def _hint(key: str) -> str:
    return sw.mask_secret(key) if key else ""


def main_model(values: dict) -> tuple[str, str, str]:
    """(address, key, model) the character uses; with a key alone, the service it has by default."""
    key = values.get("LLM_API_KEY", "")
    return (values.get("LLM_BASE_URL", "") or (AgentSettings.base_url if key else ""), key,
            values.get("LLM_MODEL", "") or (AgentSettings.model if key else ""))


def provider_key(base: str) -> str:
    known = sw.provider_for_base(base)
    return known.key if known else "other" if base else sw.PROVIDERS[0].key


# ---- asking a model


def _ask(runtime: Path, part: str, base: str, key: str, model: str) -> None:
    """Ask the model for one token; the error names what is wrong."""
    try:
        probe = sw.probe_key(base, key, model, timeout=20)
    except Exception:
        raise _no(f"{part}.baseUrl", "model_unreachable") from None
    if not probe.ok:
        # Never return an upstream response body: it may echo a key.
        code, field = {
            "key": ("key_rejected", "key"), "limited": ("model_limited", "key"),
            "no_balance": ("model_no_balance", "key"), "not_found": ("model_not_found", "model"),
        }.get(model_problem(probe.status, probe.detail),
              ("model_unreachable" if probe.status else "model_no_network", "baseUrl"))
        raise _no(f"{part}.{field}", code)
    if part == "model":
        # The character's own check at its start then costs no second request.
        note_check(runtime, chat_completions_url(base), key, model, True)


_VISION_VARS = ("VISION_MODEL", "VISION_BASE_URL", "VISION_API_KEY")
_vision_probe_lock = threading.Lock()


def _vision_works(model: str, base: str, key: str) -> bool:
    """One `doctor` vision probe against values not saved yet. The check
    reads the environment, so they stand in there for its length."""
    from .. import health

    with _vision_probe_lock:
        before = {name: os.environ.get(name) for name in _VISION_VARS}
        os.environ.update(VISION_MODEL=model, VISION_BASE_URL=base, VISION_API_KEY=key)
        try:
            ok, said = health.check_vision()
        except Exception:
            ok, said = False, ""
        finally:
            for name, value in before.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
    # The probe shows a red square: only an answer naming its colour proves the model saw it.
    return ok is True and _names_red(str(said).rsplit("->", 1)[-1])


# "Red" as a vision model may answer the probe's "What color?" in the languages it speaks.
_RED = re.compile(r"\bred\b|\brot\b|rouge|roj[oa]|rosso|vermelh|красн|红|紅|赤|빨|적색|scarlet|crimson",
                  re.IGNORECASE)


def _names_red(answer: str) -> bool:
    return bool(_RED.search(answer))


def _ask_vision(model: str, base: str, key: str) -> None:
    if not _vision_works(model, base, key):
        raise _no("vision.model", "vision_unsupported")


# ---- one save


class _Draft:
    """What one save will write, before any of it is written."""

    def __init__(self, old: dict) -> None:
        self.old = old
        self.first = not old.get("LLM_API_KEY")
        self.changes: dict[str, str] = {}
        #: path -> its new text, None where the file goes
        self.files: dict[Path, str | None] = {}
        #: files a running character reads again by itself
        self.live: set[Path] = set()
        #: copies to make of what is replaced
        self.copies: list = []
        #: questions to a model
        self.asks: list = []
        self.stamps: dict[Path, tuple] = {}

    def now(self, name: str) -> str:
        return self.changes.get(name, self.old.get(name, ""))

    def set(self, name: str, value: str) -> None:
        if value == self.old.get(name, "").strip():
            self.changes.pop(name, None)
        else:
            self.changes[name] = value

    def main(self) -> tuple[str, str, str]:
        return main_model({**self.old, **self.changes})

    def write(self, path: Path, text: str | None) -> None:
        self.files[path] = text
        self.stamps[path] = file_stamp(path)

    def overtaken(self, values: dict) -> bool:
        """Did something it was made from change meanwhile?"""
        return values != self.old or any(file_stamp(path) != was for path, was in self.stamps.items())


class Settings:
    def __init__(self, workspace) -> None:
        self.ws = workspace

    @property
    def home(self) -> Path:
        return self.ws.home

    def _values(self) -> dict:
        """The settings in force; before the first save, those it will begin with."""
        return self.ws.config() or {k: str(v or "") for k, v in dotenv_values(resource(".env.example")).items()}

    # ---- reading

    def view(self) -> dict:
        """Every setting of the page; a key only ever as a hint."""
        values = self._values()

        def on(name: str, default: bool) -> bool:
            return env_bool(name, default, env=values)

        base, key, model = main_model(values)
        vision_base, vision_key = values.get("VISION_BASE_URL", ""), values.get("VISION_API_KEY", "")
        same = not vision_base or (vision_base.rstrip("/"), vision_key) == (base.rstrip("/"), key)
        first = values.get("PROACTIVE_ENABLED", "").strip().lower()
        kept = on("MEMORY_KEEP_RECENT", AgentSettings.memory_keep_recent)
        character = self.ws.character(values)
        return {
            "model": {"provider": provider_key(base), "baseUrl": base, "model": model, "key": _hint(key)},
            "backup": {"baseUrl": values.get("LLM_FALLBACK_BASE_URL", ""), "model": values.get("LLM_FALLBACK_MODEL", ""),
                       "key": _hint(values.get("LLM_FALLBACK_API_KEY", ""))},
            "judge": {"model": values.get("LLM_JUDGE_MODEL", "")},
            "character": {**character, "name": values.get("PERSONA_NAME", ""),
                          "lang": langs.normalize(values.get("AGENT_LANG"))},
            "you": {"name": values.get("ADMIN_NAME", "").strip(),
                    "relationship": values.get("ADMIN_RELATIONSHIP", "").strip(),
                    "ids": sw.split_ids(values.get("ADMIN_IDS", ""))},
            "speaks": {"joins": "called" if on("CHAT_ONLY_WHEN_CALLED", False) else env_int(
                           "CHAT_TRIGGER_COUNT", AgentSettings.chat_trigger_count, minimum=1, maximum=MAX_JOINS, env=values),
                       "first": "me" if first == "me" else "all" if on("PROACTIVE_ENABLED", False) else "never",
                       "firstApps": sw.split_ids(values.get("PROACTIVE_PLATFORMS", "")),
                       "tz": values.get("PERSONA_TZ_OFFSET_HOURS", "").strip(), "tzAuto": round(_auto_tz(values), 2)},
            "style": self._style_view(values),
            "memory": {"days": env_int("MEMORY_LOG_DAYS", AgentSettings.memory_log_days, minimum=0,
                                       maximum=MAX_LOG_DAYS, env=values) if kept else 0,
                       "learn": on("REACT_LEARN_ENABLED", True), "learnOnlyMe": on("REACT_LEARN_ADMIN_ONLY", False),
                       "shareRooms": on("MEMORY_SHARE_ROOMS", False)},
            "access": {"groups": sw.split_ids(values.get("ACCESS_GROUPS", "")),
                       "people": sw.split_ids(values.get("ACCESS_DM_USERS", ""))},
            "search": {"key": _hint(values.get("TAVILY_API_KEY", ""))},
            "vision": {"enabled": bool(values.get("VISION_MODEL")), "sameAsChat": same,
                       "baseUrl": "" if same else vision_base, "model": values.get("VISION_MODEL", ""),
                       "key": "" if same else _hint(vision_key)},
            "app": {"updates": on("UPDATE_CHECK_ENABLED", True)}}

    def _card_path(self, values: dict) -> Path:
        path = (self.home / (values.get("PERSONA_CARD_FILE") or "persona.card.json").strip()).resolve()
        if not path.is_relative_to(self.home):
            raise _no("style", "tuning_card_outside")
        return path

    def _card(self, values: dict) -> dict:
        path = self._card_path(values)
        if not path.is_file():
            return {}
        try:
            card = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            card = None
        if not isinstance(card, dict):
            raise _no("style", "tuning_card_broken")
        return card

    def _style_view(self, values: dict) -> dict:
        style, broken = {}, ""
        try:
            style = self._card(values).get("reply_style")
        except FieldError as error:
            broken = str(error)
        style = style if isinstance(style, dict) else {}
        limit, names = style.get("max_chars"), style.get("charsets")
        return {"emoji": style.get("emoji") is True,
                "charsets": [n for n in CHARSETS if isinstance(names, list) and n in names],
                "maxChars": limit if isinstance(limit, int) and not isinstance(limit, bool) else None,
                "min": MIN_REPLY_CHARS, "max": MAX_REPLY_CHARS, "broken": broken}

    # ---- saving

    def save(self, payload: dict) -> dict:
        """Save what `payload` names, all of it or nothing."""
        draft = self.check(payload)
        # Outside the lock: a model takes up to twenty seconds.
        for ask in draft.asks:
            ask()
        with self.ws._lock:
            self.ws._idle()
            if draft.overtaken(self._values()):
                raise ValueError("busy")
            self._write(draft)
            restarted = False
            if draft.files.keys() - draft.live or draft.changes.keys() - LIVE:
                restarted = self._restart()
            if draft.first and not self.ws.paused():
                self._begin()
            return {"settings": self.view(), "restarted": restarted,
                    "personaUpdated": self.home / "persona.txt" in draft.files}

    def _begin(self) -> None:
        """The character starts with the first save."""
        with contextlib.suppress(ValueError):
            self.ws.start_job("start")

    def _restart(self) -> bool:
        ran = self.ws.services.running("agent")
        # One that does not come back is saved all the same: the state says it stopped, and it is started again.
        with contextlib.suppress(RuntimeError):
            self.ws._restart_agent()
        return ran and self.ws.services.running("agent")

    def check(self, payload: dict) -> _Draft:
        """What saving `payload` would write; nothing is written and no model asked."""
        with self.ws._lock:
            self.ws._idle()
            now, draft = self.view(), _Draft(self._values())
            for part, fields in payload.items():
                if part not in FIELDS or not isinstance(fields, dict):
                    raise _no(part)
            # A value sent as it stands is no change; that goes for a key's hint too.
            given = {part: {name: value for name, value in fields.items()
                            if name not in now.get(part, {}) or now[part][name] != value}
                     for part, fields in payload.items()}
            for part, fields in given.items():
                for name in fields:
                    if name not in FIELDS[part]:
                        raise _no(f"{part}.{name}")
            for part in FIELDS:
                if given.get(part) or draft.first and part in ("model", "character"):
                    getattr(self, f"_{part}")(draft, given.get(part, {}), now.get(part, {}))
            if (draft.changes or draft.files) and not draft.old.get("CONNECTOR_TOKEN"):
                draft.set("CONNECTOR_TOKEN", secrets.token_urlsafe(32))
            return draft

    def _model(self, draft: _Draft, part: dict, now: dict) -> None:
        old_base, old_key, old_model = main_model(draft.old)
        wanted = part.get("provider", now["provider"])
        if wanted not in sw.PROVIDER_KEYS:
            raise _no("model.provider", "invalid_provider")
        provider = sw.provider_named(wanted)
        # Another service begins with its own address and model.
        stays = wanted == now["provider"]
        base = str(part.get("baseUrl") or "").strip()
        base = _endpoint(base or ("baseUrl" not in part and stays and old_base) or provider.base_url, "model.baseUrl")
        same = base.rstrip("/") == old_base.rstrip("/")
        model = _model_name(part["model"] if "model" in part else stays and old_model or provider.model, "model.model")
        key = _key(part, "model.key")
        if key is None and part.get("keyFrom"):
            # A key found in the environment, which the page never saw: only for its own service's address.
            home_of_key = sw.provider_for_base(base)
            if home_of_key and detect.ENV_KEYS.get(str(part["keyFrom"])) == home_of_key.key:
                key = detect.env_key(str(part["keyFrom"])) or None
        if key is None and same:
            key = old_key
        if provider.key == "ollama":
            key = key or "ollama"
        if not key:
            # The saved key belongs to the service it was saved for.
            raise _no("model.key", "key_again" if key is None and old_key else "key_required")
        if (base.rstrip("/"), key, model) != (old_base.rstrip("/"), old_key, old_model):
            draft.asks.append(functools.partial(_ask, self.ws._runtime(), "model", base, key, model))
        draft.set("LLM_BASE_URL", base)
        draft.set("LLM_MODEL", model)
        draft.set("LLM_API_KEY", key)
        old = draft.old
        if not same and not old.get("LLM_FALLBACK_BASE_URL"):
            # Without an address of its own the backup model follows; its key does not.
            draft.set("LLM_FALLBACK_API_KEY", "")
        elif _host(base) != _host(old_base) and old.get("LLM_FALLBACK_BASE_URL") and not old.get("LLM_FALLBACK_API_KEY"):
            # At its own address it goes on with the key it had there: the new one is for another service.
            draft.set("LLM_FALLBACK_API_KEY", old_key)
        if same and old.get("VISION_API_KEY") == old_key and old.get("VISION_BASE_URL", "").rstrip("/") == base.rstrip("/"):
            draft.set("VISION_API_KEY", key)

    def _backup(self, draft: _Draft, part: dict, now: dict) -> None:
        main, main_key, _model = draft.main()
        base = now["baseUrl"].rstrip("/")
        if "baseUrl" in part:
            base = _endpoint(part["baseUrl"], "backup.baseUrl").rstrip("/") if part["baseUrl"] else ""
        model = _model_name(part.get("model", now["model"]), "backup.model", needed=False)
        saved = draft.old.get("LLM_FALLBACK_API_KEY", "")
        key = _key(part, "backup.key")
        if key is None and (base or main).rstrip("/") == (now["baseUrl"] or main_model(draft.old)[0]).rstrip("/"):
            key = saved
        if base and _host(base) != _host(main) and not key:
            raise _no("backup.key", "key_again" if key is None and saved else "key_required")
        if model:
            draft.asks.append(functools.partial(_ask, self.ws._runtime(), "backup", base or main, key or main_key, model))
        draft.set("LLM_FALLBACK_BASE_URL", base)
        draft.set("LLM_FALLBACK_MODEL", model)
        draft.set("LLM_FALLBACK_API_KEY", key or "")

    def _judge(self, draft: _Draft, part: dict, now: dict) -> None:
        draft.set("LLM_JUDGE_MODEL", _model_name(part["model"], "judge.model", needed=False))

    def _you(self, draft: _Draft, part: dict, now: dict) -> None:
        if "name" in part:
            draft.set("ADMIN_NAME", _line(part["name"], "you.name", "invalid_your_name"))
        if "relationship" in part:
            draft.set("ADMIN_RELATIONSHIP", _line(part["relationship"], "you.relationship"))
        self._id_lists(draft, part, "you", {"ids": "ADMIN_IDS"})
        if "ids" in part and any(map(approvals.unverified, sw.split_ids(draft.now("ADMIN_IDS")))):
            raise _no("you.ids", "approvals_unverified")

    def _access(self, draft: _Draft, part: dict, now: dict) -> None:
        self._id_lists(draft, part, "access", {"groups": "ACCESS_GROUPS", "people": "ACCESS_DM_USERS"})

    @staticmethod
    def _id_lists(draft: _Draft, part: dict, name: str, settings: dict) -> None:
        natives = access.split_ids(draft.old.get("CONNECTOR_QQ_PLATFORMS", ""))
        for field, setting in settings.items():
            if field in part:
                draft.set(setting, _ids(part[field], f"{name}.{field}", natives))

    def _character(self, draft: _Draft, part: dict, now: dict) -> None:
        """Its text, name, language and look. A ready character's text is
        written for its name and language; of one's own text only the line
        that names the character ever changes."""
        ways = [way for way in ("key", "persona", "renew") if way in part]
        if len(ways) > 1:
            raise _no(f"character.{ways[1]}")
        path = self.home / "persona.txt"
        origin, earlier = self.ws.origin()
        old_lang = langs.normalize(draft.old.get("AGENT_LANG")) or "en"
        lang = langs.normalize(part.get("lang", old_lang))
        if not lang:
            raise _no("character.lang")
        key = part.get("key", "")
        if "key" in part and key not in sw.PERSONA_KEYS:
            raise _no("character.key", "invalid_character")
        if "renew" in part:
            if part["renew"] is not True or not earlier:
                raise _no("character.renew", "invalid_character")
            key = earlier
        if draft.first and not key and "persona" not in part and not path.is_file():
            key = "warm-listener"

        old_name = draft.old.get("PERSONA_NAME", "").strip()
        if "name" in part:
            name = " ".join(str(part["name"] or "").split())
            if not name:
                raise _no("character.name", "name_required")
            if len(name) > 64 or _expands(name):
                raise _no("character.name", "invalid_character")
        elif key:
            # A name somebody chose stays with the next character.
            name = sw.name_for(key, old_name or sw.DEFAULT_NAMES[lang], lang)
        elif lang != old_lang and "persona" not in part and (origin or earlier):
            name = sw.name_abroad(sw.default_character(origin) if origin else earlier, old_name, lang)
        else:
            name = old_name or (sw.DEFAULT_NAMES[lang] if draft.first else "")
        avatar = part.get("avatar")
        if avatar is not None and not (avatar == "" or sw.has_figure(avatar)
                                       or avatar == sw.OWN_AVATAR and sw.own_avatar(self.home)):
            raise _no("character.avatar", "invalid_character")

        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        if not key and "persona" not in part and lang != old_lang:
            # In another language only the present text exists.
            key = earlier
        written = key or (sw.default_character(origin) if origin else "")
        if "persona" in part:
            new = str(part["persona"] or "").replace("\r\n", "\n").strip()
            if not new or len(new) > charcard.PERSONA_LIMIT:
                raise _no("character.persona", "invalid_persona")
            new = (sw.renamed_persona(new, old_name, name) if old_name else new) + "\n"
        elif key or written in sw.PERSONA_KEYS and (name, lang) != (old_name, old_lang):
            new = sw.persona_text(written, name=name or sw.DEFAULT_NAMES[lang], lang=lang,
                                  admin_name=draft.now("ADMIN_NAME"),
                                  admin_relationship=draft.now("ADMIN_RELATIONSHIP"))
        else:
            new = sw.renamed_persona(text, old_name, name) if old_name else text
        if sw._normal(new) != sw._normal(text):
            draft.write(path, new)
            if key:
                draft.copies.append(functools.partial(charcard.back_up_persona, self.home))
        draft.set("PERSONA_NAME", name)
        if draft.first or lang != old_lang:
            draft.set("AGENT_LANG", lang)
        if avatar is not None:
            draft.set("PERSONA_AVATAR", avatar)
        elif key:
            draft.set("PERSONA_AVATAR", sw.kept_avatar(self.ws.env, key))

    def _speaks(self, draft: _Draft, part: dict, now: dict) -> None:
        if "joins" in part:
            called = part["joins"] == "called"
            if not called:
                draft.set("CHAT_TRIGGER_COUNT", str(_number(part["joins"], "speaks.joins", 1, MAX_JOINS)))
            draft.set("CHAT_ONLY_WHEN_CALLED", "true" if called else "false")
        if "first" in part:
            if part["first"] not in SPEAKS_FIRST:
                raise _no("speaks.first")
            draft.set("PROACTIVE_ENABLED", SPEAKS_FIRST[part["first"]])
        if "firstApps" in part:
            apps = part["firstApps"]
            if not isinstance(apps, list) or any(app not in PLATFORM_KINDS for app in apps):
                raise _no("speaks.firstApps")
            # The page offers only connected apps: an entry it could not show
            # (qq for NapCat, an app connected later) is kept, or an empty
            # list would widen the restriction to every platform.
            offered = set(self.ws.platforms())
            hidden = [app for app in now["firstApps"] if app not in offered]
            draft.set("PROACTIVE_PLATFORMS", ",".join(dict.fromkeys(hidden + apps)))
        if "tz" in part:
            offset = "" if part["tz"] is None else str(part["tz"]).strip()
            if offset and parse_tz_offset(offset) is None:
                raise _no("speaks.tz")
            draft.set("PERSONA_TZ_OFFSET_HOURS", offset)

    def _style(self, draft: _Draft, part: dict, now: dict) -> None:
        """The reply style, kept in the card file beside what else is written there."""
        wanted = {**now, **part}
        charsets, limit = wanted["charsets"], wanted["maxChars"]
        if not isinstance(wanted["emoji"], bool):
            raise _no("style.emoji")
        if not isinstance(charsets, list) or any(c not in CHARSETS for c in charsets):
            raise _no("style.charsets")
        if limit is not None:
            limit = _number(limit, "style.maxChars", MIN_REPLY_CHARS, MAX_REPLY_CHARS)
        card = self._card(draft.old)
        old = card.get("reply_style") if isinstance(card.get("reply_style"), dict) else {}
        style = {**{k: v for k, v in old.items() if k != "max_chars"}, "emoji": wanted["emoji"],
                 "charsets": [c for c in CHARSETS if c in charsets],
                 **({} if limit is None else {"max_chars": limit})}
        if style != old:
            draft.write(self._card_path(draft.old), json.dumps({**card, "reply_style": style},
                                                               ensure_ascii=False, indent=2) + "\n")

    def _memory(self, draft: _Draft, part: dict, now: dict) -> None:
        if "days" in part:
            days = _number(part["days"], "memory.days", 0, MAX_LOG_DAYS)
            draft.set("MEMORY_LOG_DAYS", str(days))
            if env_bool("MEMORY_KEEP_RECENT", True, env=draft.old) != bool(days):
                draft.set("MEMORY_KEEP_RECENT", "true" if days else "false")
        for field, name in (("learn", "REACT_LEARN_ENABLED"), ("learnOnlyMe", "REACT_LEARN_ADMIN_ONLY"),
                            ("shareRooms", "MEMORY_SHARE_ROOMS")):
            if field in part:
                draft.set(name, _flag(part[field], f"memory.{field}"))

    def _search(self, draft: _Draft, part: dict, now: dict) -> None:
        key = _key(part, "search.key")
        if key is not None:
            draft.set("TAVILY_API_KEY", key)

    def _vision(self, draft: _Draft, part: dict, now: dict) -> None:
        wanted = {**now, **part}
        for field in ("enabled", "sameAsChat"):
            _flag(wanted[field], f"vision.{field}")
        key = _key(part, "vision.key")
        if not wanted["enabled"]:
            draft.set("VISION_MODEL", "")
            if key == "":
                draft.set("VISION_API_KEY", "")
            return
        model = _model_name(wanted["model"], "vision.model")
        if wanted["sameAsChat"]:
            base, key, _model = draft.main()
        else:
            base = _endpoint(wanted["baseUrl"], "vision.baseUrl").rstrip("/")
            saved = draft.old.get("VISION_API_KEY", "")
            if key is None and base == draft.old.get("VISION_BASE_URL", "").rstrip("/"):
                key = saved
            if not key:
                raise _no("vision.key", "key_again" if key is None and saved else "key_required")
        draft.asks.append(functools.partial(_ask_vision, model, base, key))
        draft.set("VISION_MODEL", model)
        draft.set("VISION_BASE_URL", base)
        draft.set("VISION_API_KEY", key)

    def _app(self, draft: _Draft, part: dict, now: dict) -> None:
        draft.set("UPDATE_CHECK_ENABLED", _flag(part["updates"], "app.updates"))

    def _notes(self, draft: _Draft, part: dict, now: dict) -> None:
        """The background notes, the whole list at once; an empty one leaves no file."""
        wanted = part.get("entries")
        if not isinstance(wanted, list):
            raise _no("notes.entries")
        if len(wanted) > MAX_ENTRIES:
            raise _no("notes.entries", "lore_too_many")
        try:
            entries = [clean_entry(raw, i) for i, raw in enumerate(wanted)]
        except ValueError as error:
            raise _no("notes.entries", str(error)) from None
        lore = Lore(self.ws)
        current = lore.view()
        if part.get("stamp") != current["stamp"]:
            raise _no("notes.stamp", "lore_changed")
        target = Path(current["file"])
        if target.exists():
            draft.copies.append(functools.partial(_keep_copy, target, dated=not entries))
            draft.live.add(target)
        if entries:
            draft.write(target, json.dumps({**lore.rest(Path(current["path"])), "entries": entries},
                                           ensure_ascii=False, indent=2) + "\n")
        elif current["own"]:
            draft.write(target, None)

    def _write(self, draft: _Draft) -> None:
        kept: dict[Path, Path] = {}
        done: list[Path] = []
        try:
            for path in draft.files:
                if path.is_file():
                    kept[path] = Path(shutil.copy2(path, path.with_name(f".{path.name}.before")))
            for copy in draft.copies:
                copy()
            for path, text in draft.files.items():
                if text is None:
                    path.unlink()
                else:
                    atomic_write_text(path, text)
                done.append(path)
            if draft.changes:
                sw.copy_env_template(self.home)
                sw.write_env(self.ws.env, draft.changes)
        except (OSError, LockUnavailable):
            for path in done:
                with contextlib.suppress(OSError):
                    if path in kept:
                        replace(kept[path], path)
                    else:
                        path.unlink()
            raise ValueError("save_failed") from None
        finally:
            for copy in kept.values():
                with contextlib.suppress(OSError):
                    copy.unlink(missing_ok=True)


def _keep_copy(path: Path, *, dated: bool) -> None:
    kept = Path(shutil.copy2(path, path.with_name(path.name + ".bak")))
    if dated:
        # A later save or restore writes the .bak again: this copy stays.
        dated_copy(kept)


def mount(app, workspace, body) -> None:
    settings = workspace.settings

    @app.get("/api/settings")
    async def settings_view():
        return await asyncio.to_thread(settings.view)

    @app.post("/api/settings")
    async def settings_save(request: Request):
        payload = await body(request, MAX_REQUEST)
        saved = await asyncio.to_thread(settings.save, payload)
        return {"state": await app.state.state_of(request), **saved}
