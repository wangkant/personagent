"""The signin panel: sign in with OpenRouter instead of pasting a key. The page
starts an attempt, the system's browser shows OpenRouter's approval, and
OpenRouter sends the browser back to this server's callback with a code, which
the server exchanges for a key and saves with the settings the page sent along.
The key and the PKCE verifier never reach the page."""
from __future__ import annotations

import asyncio
import html
import json
import secrets
import threading
import time
import webbrowser

from fastapi import Request
from fastapi.responses import HTMLResponse

from .. import langs
from .. import openrouter_signin as osr
from .. import setup_wizard as sw
from . import settings
from .lore import MAX_REQUEST

ERRORS: frozenset[str] = frozenset({"signin_provider", "signin_code_invalid", "signin_link_invalid"})
# Where OpenRouter sends the browser back; outside /api/, as a navigation carries no token.
CALLBACK_PATH = "/signin/openrouter"


def open_browser(url: str) -> bool:
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def with_key(given: dict, key: str) -> dict:
    """The settings `given` with OpenRouter and `key` as the model's service."""
    model = given.get("model", {})
    if not isinstance(model, dict):
        raise settings.FieldError("invalid_value", "model")
    # The key works at openrouter.ai only; another address falls back to its own.
    known = sw.provider_for_base(str(model.get("baseUrl") or ""))
    kept = {name: value for name, value in model.items()
            if name != "baseUrl" or known and known.key == "openrouter"}
    return {**given, "model": {**kept, "provider": "openrouter", "key": key}}


class Attempt:
    def __init__(self, id: int, given: dict, lang: str):
        self.id = id
        self.state = secrets.token_urlsafe(32)
        self.verifier = osr.new_verifier()
        self.started = time.monotonic()
        self.settings = given
        self.lang = lang
        self.status = "waiting"
        self.error = ""
        self.url = ""
        # From another device: the person pastes the code OpenRouter shows.
        self.by_code = False


class SignIn:
    """One attempt at a time; a new one replaces a waiting one."""

    def __init__(self, workspace):
        self.workspace = workspace
        self._lock = threading.Lock()
        self.attempt: Attempt | None = None
        self._count = 0

    def _expire(self) -> None:
        a = self.attempt
        if a and a.status == "waiting" and time.monotonic() - a.started > osr.CODE_LIFETIME_S:
            a.status, a.error = "failed", "signin_timeout"

    def status(self) -> dict:
        with self._lock:
            self._expire()
            a = self.attempt
            if a is None:
                return {"id": 0, "state": "idle", "error": "", "url": "", "byCode": False}
            return {"id": a.id, "state": a.status, "error": a.error, "url": a.url if a.status == "waiting" else "",
                    "byCode": a.by_code}

    def start(self, payload: dict, port: int, remote: bool = False) -> dict:
        if str(payload.get("provider") or "") != "openrouter":
            raise ValueError("signin_provider")
        given = payload.get("settings") or {}
        if not isinstance(given, dict):
            raise settings.FieldError("invalid_value", "settings")
        # Refused now, while the page is still there; any key stands in for the one to come.
        self.workspace.settings.check(with_key(given, "sk-to-come"))
        lang = str(payload.get("pageLang") or "en")[:8]
        with self._lock:
            if self.attempt and self.attempt.status == "verifying":
                raise ValueError("busy")
            self._count += 1
            a = Attempt(self._count, given, lang)
            a.by_code = remote
            # A browser on another device cannot be sent back to this computer's localhost.
            a.url = (osr.authorize_url(a.verifier) if remote else
                     osr.authorize_url(a.verifier, callback=f"http://localhost:{port}{CALLBACK_PATH}",
                                       state=a.state))
            self.attempt = a
        opened = False if remote else open_browser(a.url)
        return {**self.status(), "opened": opened}

    def claim_code(self, code: str) -> Attempt:
        """The waiting attempt a pasted code finishes."""
        with self._lock:
            self._expire()
            a = self.attempt
            if a is None or a.status != "waiting" or not a.by_code:
                raise ValueError("signin_link_invalid")
            a.status = "verifying"
            return a

    def cancel(self) -> dict:
        with self._lock:
            if self.attempt and self.attempt.status != "verifying":
                self.attempt = None
        return self.status()

    def claim(self, code: str, state: str) -> tuple[Attempt | None, str]:
        """The attempt a callback finishes, or None and the reason it finishes none."""
        with self._lock:
            self._expire()
            a = self.attempt
            if a is None or a.status != "waiting" or a.by_code:
                return None, "signin_link_invalid"
            if not state:
                if code:
                    return None, "signin_link_invalid"
                # A refusal comes back without the state the attempt sent, and so can a
                # request from any page the person visits: the attempt keeps waiting.
                return None, "signin_denied"
            if not secrets.compare_digest(state.encode(), a.state.encode()):
                return None, "signin_link_invalid"
            if not code:
                a.status, a.error = "failed", "signin_denied"
                return a, "signin_denied"
            # Used once: a replayed link finds the attempt no longer waiting.
            a.status = "verifying"
            return a, ""

    def finish(self, a: Attempt, code: str) -> str:
        """Exchange the code and save; '' when the character is set up with the new key."""
        try:
            key = osr.exchange(code, a.verifier)
            self.workspace.settings.save(with_key(a.settings, key))
            error = ""
        except osr.SignInError as caught:
            error = str(caught)
        except ValueError as caught:
            error = str(caught) if str(caught) in settings.ERRORS else "generic"
            if error == "key_rejected":
                error = "signin_key_rejected"
        except Exception:
            error = "generic"
        with self._lock:
            a.status, a.error = ("failed", error) if error else ("done", "")
        return error


def _words(lang: str) -> dict:
    from ..welcome import ASSETS

    return json.loads((ASSETS / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))["strings"]


def page(lang: str, error: str) -> str:
    """What the browser shows after OpenRouter sends it back, in the words of the page."""
    lang = lang if lang in langs.CODES else "en"
    words = {**_words("en"), **_words(lang)}

    def say(key: str) -> str:
        return html.escape(words[f"signin.page_{key}"])

    title = say("title_failed" if error else "title_ok")
    reason = error.removeprefix("signin_")
    lines = [say(reason if f"signin.page_{reason}" in words else "verify") if error else say("ok")]
    # A link that finished nothing changed nothing in personagent either.
    if error and reason not in ("link_invalid", "denied"):
        lines.append(say("close"))
    return ("<!doctype html>\n"
            f'<html lang="{"zh-CN" if lang == "zh" else lang}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{title} - personagent</title>"
            '<link rel="icon" href="/assets/mark.svg">'
            '<link rel="stylesheet" href="/assets/css/base.css">'
            '<link rel="stylesheet" href="/assets/css/signin.css"></head>'
            '<body class="signin"><main><img src="/assets/mark.svg" width="40" height="40" alt="">'
            f"<h1>{title}</h1>{''.join(f'<p>{line}</p>' for line in lines)}</main></body></html>")


def admitted(request: Request) -> bool:
    """A browser navigation on this computer to the address the attempt named,
    and nothing else: a Host header alone is the caller's to choose."""
    from ..pageaccess import is_loopback

    client = request.client.host if request.client else ""
    if getattr(request.state, "remote", False) or not is_loopback(client):
        return False
    server = request.scope.get("server") or ("", 0)
    if request.headers.get("host", "").lower() != f"localhost:{server[1]}":
        return False
    if any(request.headers.get(key) for key in ("x-forwarded-host", "forwarded", "x-forwarded-for")):
        return False
    return True


def mount(app, workspace, body) -> None:
    signin = SignIn(workspace)
    app.state.signin = signin

    @app.get("/api/signin")
    async def signin_status():
        return signin.status()

    @app.post("/api/signin/start")
    async def signin_start(request: Request):
        payload = await body(request, MAX_REQUEST)
        port = (request.scope.get("server") or ("", 0))[1]
        remote = bool(getattr(request.state, "remote", False))
        return await asyncio.to_thread(signin.start, payload, port, remote)

    @app.post("/api/signin/code")
    async def signin_code(request: Request):
        payload = await body(request)
        try:
            code = osr.clean_code(payload.get("code"))
        except osr.SignInError as refused:
            raise ValueError(str(refused)) from None
        a = signin.claim_code(code)
        await asyncio.to_thread(signin.finish, a, code)
        return signin.status()

    @app.post("/api/signin/cancel")
    async def signin_cancel(request: Request):
        await body(request)
        return signin.cancel()

    @app.get(CALLBACK_PATH)
    async def signin_callback(request: Request, code: str = "", state: str = ""):
        if not admitted(request):
            return HTMLResponse(page("en", "signin_link_invalid"), status_code=403)
        a, error = signin.claim(code[:1024], state[:256])
        shown = a or signin.attempt
        lang = shown.lang if shown else "en"
        if a is not None and not error:
            error = await asyncio.to_thread(signin.finish, a, code)
        return HTMLResponse(page(lang, error), status_code=200 if not error else 400)
