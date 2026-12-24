"""Calling the models: clients, endpoints, retries, fallback and probes."""
from __future__ import annotations

import asyncio
import contextvars
import json
import logging
import random
import re
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from .access import ADMIN_MODE
from .endpoints import (adapt_rejected_payload, chat_completions_url, check_holds, endpoint_for,
                        is_loopback, model_problem, note_check)
from .usage import USAGE_FILE, UsageBook
from .textproc import (
    _as_protocol_object,
)

logger = logging.getLogger("agent")

# What the calls in this task are for, as counted in the usage tally
# (usage.PURPOSES); a context, so no fake `_call_llm` needs a new argument.
_call_purpose: contextvars.ContextVar[str] = contextvars.ContextVar(
    "model_call_purpose", default="other")


@contextmanager
def purpose(label: str):
    token = _call_purpose.set(label)
    try:
        yield
    finally:
        _call_purpose.reset(token)


# Hosts known to take or refuse DeepSeek's `thinking` switch; any other is
# asked by its first thinking-off call and the answer remembered.
_THINKING_HOSTS = ("deepseek.com", "bigmodel.cn", "z.ai", "moonshot.cn",
                   "moonshot.ai", "volces.com")
# Hosts whose switch is Qwen's `enable_thinking` (DashScope, SiliconFlow,
# Qianfan, Tencent TokenHub): they are sent that instead.
_ENABLE_THINKING_HOSTS = ("aliyuncs.com", "siliconflow.cn", "siliconflow.com",
                          "baidubce.com", "tencentmaas.com", "tencentcloudmaas.com")
_NO_THINKING_HOSTS = ("openai.com", "groq.com", "googleapis.com",
                      "openrouter.ai", "mistral.ai", "anthropic.com",
                      "x.ai") + _ENABLE_THINKING_HOSTS
# Hosts where reasoning is lowered with `reasoning_effort`, and the lowest
# value each documents for all its models (OpenAI's older lines refuse "none"
# and are moved to "low"). Gemini 3 and 4 and Grok cannot switch it off.
_EFFORT_HOSTS = (("openai.com", "none"), ("googleapis.com", "low"), ("x.ai", "low"))

# Words in an error that put the account, not the request, at fault.
_BILLING_WORDS = ("payment required", "insufficient", "balance", "quota",
                  "billing", "arrear", "good standing", "overdue", "欠费", "余额不足",
                  "资源包")


def _host(url: str) -> str:
    return (urlsplit(url or "").hostname or "").lower()


def _on_host(host: str, domains: tuple) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def thinking_off(payload: dict, url: str, takes_thinking, *,
                 k2_temperature: bool = False) -> dict:
    """Ask the model behind `url` to skip hidden reasoning, in the spellings
    that endpoint accepts. `takes_thinking` is what is known of it and
    DeepSeek's `thinking` switch; None sends the switch to find out, so only
    a caller that survives its refusal (`_post_chat`) passes None.
    `k2_temperature` also moves a K2 model to the one temperature it answers
    at with thinking off; a caller that chose its temperature leaves it out."""
    host = _host(url)
    model = str(payload.get("model") or "").lower()
    if _on_host(host, _ENABLE_THINKING_HOSTS):
        payload["enable_thinking"] = False
    elif takes_thinking is not False:
        payload["thinking"] = {"type": "disabled"}
        if k2_temperature and "k2" in model:
            payload["temperature"] = 0.6
    effort = next((low for domain, low in _EFFORT_HOSTS if _on_host(host, (domain,))), "")
    # Kimi K3 always reasons, at "max" unless told; K2 took `thinking` and refuses an effort.
    if not effort and takes_thinking is False and _on_host(host, ("moonshot.cn", "moonshot.ai")) and "k2" not in model:
        effort = "low"
    if effort:
        payload["reasoning_effort"] = effort
    if "openrouter.ai" in (url or ""):
        # The exclude/max_tokens form is 400-rejected by some upstreams.
        payload["reasoning"] = {"enabled": False}
    return payload


# Reasoning a model writes into its answer (MiniMax without reasoning_split,
# DeepSeek-R1 and Qwen3 on a local server without a reasoning parser).
_THINK_RE = re.compile(r"^\s*<think>.*?</think>\s*", re.S)


def answer_text(message: dict) -> str:
    """The answer's words: a content list (Mistral's reasoning models send
    thinking and text parts) read for its text, a leading <think> block dropped."""
    content = message.get("content") or ""
    if isinstance(content, list):
        content = "".join(str(p.get("text") or "") for p in content
                          if isinstance(p, dict) and p.get("type") == "text")
    return _THINK_RE.sub("", str(content)).strip()


def known_to_take_thinking(url: str, model: str) -> bool:
    """For a caller that cannot learn from a refusal (the doctor's probes): is
    `thinking` known to be taken here? By a listed host, and by a K2 model
    wherever it is served."""
    host = _host(url)
    if _on_host(host, _NO_THINKING_HOSTS):
        return False
    return _on_host(host, _THINKING_HOSTS) or "k2" in (model or "").lower()


def _status_of(e: BaseException):
    """The HTTP status an exception carries, structured or in its message."""
    status = getattr(e, "status_code", None)
    if status is None:
        status = getattr(getattr(e, "response", None), "status_code", None)
    try:
        status = int(status) if status is not None else None
    except (TypeError, ValueError):
        status = None
    if status is None:
        # \b keeps '401' from matching inside '4012345'.
        m = re.search(r"\b([45]\d\d)\b", str(e))
        if m:
            status = int(m.group(1))
    return status


def _response_text(e: BaseException, limit: int = 500) -> str:
    """The start of an HTTP error's body: httpx's message omits it, and the
    body is where a provider says the quota is gone."""
    try:
        return str(getattr(getattr(e, "response", None), "text", "") or "")[:limit]
    except Exception:
        return ""


def _error_text(e: BaseException, status) -> str:
    """The error's message, lowercased, with its body only on a status about
    the account: a 5xx body describes an outage and a 400 body may echo the
    request."""
    text = str(e).lower()
    if status in (None, 401, 402, 403, 429):
        text += " " + _response_text(e).lower()
    elif status in (400, 404, 422):
        # Only the provider's own message, where Gemini says the key is wrong,
        # Claude or DashScope that the balance is gone, any that the context is.
        text += " " + _provider_message(e).lower()
    return text


def _provider_message(e: BaseException) -> str:
    """The `error` object's message, code and type from a JSON error body."""
    try:
        # The whole body, or it is not JSON: Gemini's `details` alone pass 500
        # characters. Deep nesting is a RecursionError, not a ValueError.
        body = json.loads(_response_text(e, 20000) or "{}")
    except Exception:
        return ""
    if isinstance(body, list) and body:
        body = body[0]  # Gemini wraps its error in a one-item list
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, str):
        return error[:300]
    if not isinstance(error, dict):
        return ""
    return " ".join(str(error.get(k) or "") for k in ("message", "code", "type"))[:300]


class ProviderError(Exception):
    """An error a provider sent inside a 200, such as OpenRouter's upstream
    failure; `status_code` routes it as the same HTTP status would."""

    def __init__(self, body: dict, secret: str = "") -> None:
        error = body.get("error")
        error = error if isinstance(error, dict) else {"message": str(error or "")}
        code = error.get("code")
        try:
            self.status_code = int(code) if code is not None else None
        except (TypeError, ValueError):
            self.status_code = None
        #: The provider's own words, for `provider_reason`; "" when it gave none.
        self.said = _one_line(_said(body), secret)
        message = (_without_key(str(error.get("message") or ""), secret)[:300]
                   or "the answer had no choices")
        super().__init__(f"provider error {code}: {message}" if code is not None
                         else f"provider error: {message}")


class UnreadableAnswer(ValueError):
    """A 200 whose body is not JSON. `page` is True for a web page where the
    model should be (a wrong LLM_BASE_URL, the network's sign-in page, a
    proxy's notice), False for an answer that came blank or cut off."""

    status_code = 200

    def __init__(self, url: str, text: str) -> None:
        self.page = text.lstrip("\ufeff \t\r\n").startswith("<")
        host = _host(url) or "the model's address"
        super().__init__(f"{host} answered with a web page, not a model's answer"
                         if self.page else f"{host} answered with text that is not JSON")


def _said(body) -> str:
    """The message in a provider's error body, in the shapes they send: an
    `error` object or string, Gemini's one-item list, a bare `message` or
    `detail`. OpenRouter's "Provider returned error" is followed by what the
    upstream said, which it keeps in `metadata.raw`."""
    if isinstance(body, list) and body:
        body = body[0]
    if not isinstance(body, dict):
        return ""
    error = body.get("error")
    if isinstance(error, str):
        return error
    if not isinstance(error, dict):
        return next((value for value in (body.get("message"), body.get("detail"))
                     if isinstance(value, str)), "")
    message = error.get("message")
    message = message if isinstance(message, str) else ""
    meta = error.get("metadata")
    raw = meta.get("raw") if isinstance(meta, dict) else None
    if isinstance(raw, str) and raw.strip():
        try:
            raw = _said(json.loads(raw)) or raw
        except ValueError:
            pass
        message = f"{message.rstrip(' .:')}: {raw}" if message else raw
    return message


def _without_key(text: str, secret: str) -> str:
    """`text` with the key it may echo replaced. A stand-in key a local server
    is given ("x", "ollama") is no secret, and is a letter or a word of the
    sentence: only a key of some length is replaced."""
    secret = secret.strip()
    return text.replace(secret, "***") if len(secret) >= 8 else text


def _one_line(text: str, secret: str = "", limit: int = 300) -> str:
    """Third-party text made safe to print: one line of printable characters,
    the key it may echo replaced, clipped at `limit`."""
    text = _without_key(text, secret)
    text = " ".join("".join(ch if ch.isprintable() else " " for ch in text).split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def provider_reason(e: BaseException) -> str:
    """The provider's own explanation of a failed call as one printable line
    ("Insufficient credits. Add more using ..."), or "" when it sent none: a
    JSON error body's message, or the error it put inside a 200. Never the raw
    body (an HTML page, an echoed request), and never the key the call used,
    though a provider may quote part of a key it refused: a caller leaves this
    out of what it prints for a 401. The status beside it is `_status_of(e)`."""
    if isinstance(e, ProviderError):
        return e.said
    response = getattr(e, "response", None)
    try:
        body = json.loads(str(getattr(response, "text", "") or "")[:20000])
    except Exception:
        return ""
    try:
        secret = str(e.request.headers.get("Authorization") or "")
    except Exception:
        secret = ""
    return _one_line(_said(body), secret.partition(" ")[2])


# Gemini words its free tier's pace ("... free_tier_requests, limit: 5 ...
# Please retry in 33s") like an empty account; `limit: 0` is a model with no
# free quota at all, where waiting never helps.
_FREE_TIER_PACE = re.compile(r"free_tier|please retry in \d")
_NO_FREE_TIER = re.compile(r"limit: 0\b")

# Long keep-alive: turns are further apart than httpx's 5s expiry. The other
# two are httpx's defaults, spelled out because `Limits` resets omitted ones.
_HTTP_LIMITS = httpx.Limits(max_connections=100, max_keepalive_connections=20,
                            keepalive_expiry=300.0)

class _PooledHTTP:
    """``async with`` handle over a shared httpx client; exiting does not close it."""

    __slots__ = ("_client",)

    def __init__(self, client):
        self._client = client

    async def __aenter__(self):
        return self._client

    async def __aexit__(self, *exc):
        return False  # shared client — never closed here


class ModelCalls:
    def _http(self, **kwargs) -> "_PooledHTTP":
        """Pooled httpx client, used like an ``AsyncClient`` context; identical
        kwargs share one process-lived keep-alive pool."""
        kwargs.setdefault("limits", _HTTP_LIMITS)

        def _norm(v):
            if isinstance(v, dict):
                return tuple(sorted(v.items()))
            # httpx.Limits / Timeout define __eq__ without __hash__, so they
            # cannot key the pool dict as themselves.
            try:
                hash(v)
            except TypeError:
                return repr(v)
            return v

        key = tuple(sorted((k, _norm(v)) for k, v in kwargs.items()))
        client = self._http_pool.get(key)
        if client is None or client.is_closed:
            client = httpx.AsyncClient(**kwargs)
            self._http_pool[key] = client
        return _PooledHTTP(client)

    def _local_http(self, **kwargs) -> "_PooledHTTP":
        """Pooled client for a service on this computer (the NapCat bridge, a
        local model), with `trust_env=False`: httpx has no localhost proxy
        bypass, so an HTTP_PROXY would relay every call to it. It also keeps
        such calls in their own pool."""
        return self._http(trust_env=False, **kwargs)

    def _model_http(self, url: str, **kwargs) -> "_PooledHTTP":
        """Pooled client for the model at `url`. One on this computer (Ollama,
        LM Studio) is asked directly, as setup and the doctor ask it: the proxy
        named for the internet, in the shell or in the system's settings,
        cannot reach this machine's localhost. Not over https: `trust_env`
        also covers SSL_CERT_FILE, which a certificate of one's own needs."""
        if is_loopback(url) and urlsplit(url).scheme != "https":
            return self._local_http(**kwargs)
        return self._http(**kwargs)

    def _endpoint_for(self, model: str) -> tuple[str, str]:
        """(chat-completions URL, API key) for one model name; the fallback may
        have its own endpoint. Read per call, since callers reassign them."""
        base, key = endpoint_for(
            model, primary_model=self.model, fallback_model=self.llm_fallback_model,
            base_url=self.base_url, api_key=self.api_key,
            fallback_base_url=self.llm_fallback_base_url,
            fallback_api_key=self.llm_fallback_api_key)
        return chat_completions_url(base), key

    @property
    def _api_quirks(self) -> dict:
        """What each endpoint has shown it refuses or takes, learned per
        process: ("thinking", url, model) -> bool, and (field, url, model) ->
        True for a `max_tokens` or `temperature` it refused."""
        quirks = self.__dict__.get("_api_quirks_map")
        if quirks is None:
            quirks = self.__dict__["_api_quirks_map"] = {}
        return quirks

    def _thinking_verdict(self, url: str, model: str):
        """Whether `model` at `url` takes DeepSeek's `thinking` switch: True,
        False, or None when unknown (others 400 it rather than ignore it)."""
        verdict = self._api_quirks.get(("thinking", url, model))
        if verdict is not None:
            return verdict
        host = _host(url)
        if _on_host(host, _THINKING_HOSTS):
            return True
        if (self.llm_fallback_thinking
                and host == _host(self.llm_fallback_base_url or self.base_url)):
            return True
        if _on_host(host, _NO_THINKING_HOSTS):
            return False
        return None

    def _thinking_off(self, payload: dict, url: str, *,
                      k2_temperature: bool = False) -> dict:
        """`thinking_off` with what this endpoint has shown so far; an unknown
        one is sent `thinking`, and `_post_chat` remembers its answer."""
        return thinking_off(payload, url, self._thinking_verdict(
            url, str(payload.get("model") or "")), k2_temperature=k2_temperature)

    def _apply_quirks(self, url: str, payload: dict) -> None:
        """Spell `payload` the way `url` has shown it accepts."""
        quirks = self._api_quirks
        model = str(payload.get("model") or "")
        if quirks.get(("thinking", url, model)) is False:
            payload.pop("thinking", None)
        if ("max_tokens", url, model) in quirks and "max_tokens" in payload:
            payload["max_completion_tokens"] = payload.pop("max_tokens")
        if ("temperature", url, model) in quirks:
            payload.pop("temperature", None)
        if ("reasoning", url, model) in quirks and payload.get("reasoning") == {"enabled": False}:
            payload["reasoning"] = {"effort": "minimal"}
        if ("response_format", url, model) in quirks:
            payload.pop("response_format", None)
        if ("enable_thinking", url, model) in quirks:
            payload.pop("enable_thinking", None)
        if ("reasoning_effort_none", url, model) in quirks and payload.get("reasoning_effort") == "none":
            payload["reasoning_effort"] = "low"
        if ("reasoning_effort", url, model) in quirks:
            payload.pop("reasoning_effort", None)

    def _remember_refusal(self, url: str, model: str, field: str) -> None:
        self._api_quirks[(field, url, model)] = False if field == "thinking" else True
        instead = {"max_tokens": "sending max_completion_tokens instead",
                   "reasoning": "asking for the lowest effort instead",
                   "response_format": "asking for JSON in the prompt alone",
                   "reasoning_effort_none": "asking for low effort instead"}.get(field, "leaving it out")
        logger.info("[Agent] %s does not take `%s` for model %s; %s from now on",
                    _host(url) or url, field, model, instead)

    async def _post_chat(self, url: str, key: str, payload: dict, *,
                         timeout: float):
        """POST one chat completion and return the response, unraised. A 400
        refusing a field (`thinking`, `max_tokens`, `temperature`, or
        `reasoning` off) is retried without it, and the endpoint's answer
        remembered."""
        self._apply_quirks(url, payload)
        model = str(payload.get("model") or "")
        asking = ("thinking" in payload
                  and self._thinking_verdict(url, model) is None)
        headers = {"Authorization": f"Bearer {key}",
                   "Content-Type": "application/json"}
        status = 200
        refused: list[str] = []
        async with self._model_http(url, timeout=timeout) as client:
            for _ in range(4):
                resp = await client.post(url, json=dict(payload), headers=headers)
                status = getattr(resp, "status_code", 200)
                # OpenRouter answers 404 when no host of the model takes JSON mode.
                if status not in (400, 422) and not (status == 404 and "response_format" in payload):
                    break
                field = adapt_rejected_payload(
                    payload, str(getattr(resp, "text", "") or ""))
                if not field and asking and "thinking" in payload:
                    # An endpoint being asked may refuse it in words of its own.
                    payload.pop("thinking")
                    field = "thinking"
                if not field:
                    break
                refused.append(field)
        if isinstance(status, int) and 200 <= status < 300:
            self._count_usage(model, resp)
            for field in refused:
                self._remember_refusal(url, model, field)
            if asking and "thinking" in payload:
                self._api_quirks[("thinking", url, model)] = True
            # Working again, so a later failure is worth a line again.
            reported = self._fatal_reported_hosts()
            for item in [k for k in reported if k[0] == _host(url)]:
                reported.discard(item)
            if model == getattr(self, "model", None):
                self.__dict__["model_unreachable"] = False
        return resp

    def _count_usage(self, model: str, resp) -> None:
        """Add one answered request to the per-model tally the page shows; a
        tally that cannot be kept never costs the call."""
        memory_file = getattr(self, "memory_file", None)
        if not memory_file:
            return
        try:
            body = resp.json()
        except Exception:
            return
        if not isinstance(body, dict):
            return
        book = self.__dict__.get("_usage_book")
        if book is None:
            book = self.__dict__["_usage_book"] = UsageBook(
                Path(memory_file).with_name(USAGE_FILE))
        now = time.time()
        book.add(model, body.get("usage"), now, _call_purpose.get())
        wait = book.due(now)
        try:
            if not wait:
                book.flush_soon(now)
            elif not self.__dict__.get("_usage_flush"):
                def later() -> None:
                    self.__dict__["_usage_flush"] = None
                    try:
                        book.flush_soon(time.time())
                    except (OSError, RuntimeError) as e:
                        logger.debug("[Agent] model use tally not written: %s", e)
                self.__dict__["_usage_flush"] = asyncio.get_running_loop().call_later(wait, later)
        except (OSError, RuntimeError) as e:
            logger.debug("[Agent] model use tally not written: %s", e)

    def _fatal_reported_hosts(self) -> set:
        reported = self.__dict__.get("_fatal_reported")
        if reported is None:
            reported = self.__dict__["_fatal_reported"] = set()
        return reported

    def _separate_fallback(self, model: str) -> bool:
        """Whether `model` is the backup, with an address or a key of its own."""
        return (model == self.llm_fallback_model and model != self.model
                and bool(self.llm_fallback_base_url or self.llm_fallback_api_key))

    def _report_fatal(self, e: BaseException, model: str) -> None:
        """One operator line per provider when the key or the account is the
        problem, naming the settings that fix it."""
        url, _key = self._endpoint_for(model)
        host = _host(url) or url
        status = _status_of(e)
        text = _error_text(e, status)
        billing = status == 402 or any(w in text for w in _BILLING_WORDS)
        kind = "billing" if billing else "auth"
        reported = self._fatal_reported_hosts()
        if (host, kind) in reported:
            return
        reported.add((host, kind))
        key_name, url_name = (("LLM_FALLBACK_API_KEY", "LLM_FALLBACK_BASE_URL")
                              if self._separate_fallback(model) else ("LLM_API_KEY", "LLM_BASE_URL"))
        if billing:
            logger.error(
                "[Agent] the model provider at %s refused the call: the "
                "account's balance or quota is used up (HTTP %s). Top it up, "
                "or set %s / %s to another account.",
                host, status or "?", key_name, url_name)
        else:
            logger.error(
                "[Agent] the model provider at %s rejected the API key (HTTP "
                "%s). Check %s, and that %s is that provider's address.",
                host, status or "?", key_name, url_name)

    @staticmethod
    def _classify_api_error(e: BaseException) -> str:
        """Pick a recovery strategy for one failed call.

        Returns:
          rate_limit    — throttle/overload: switch to fallback model now + set cooldown
          transient     — network/timeout/5xx: jittered backoff, retry same model
          fatal_auth    — auth/billing: neither retry nor model swap helps; re-raise
          fatal_request — 4xx request-level: don't retry, but a fallback model may work
        Unknown errors are treated as transient (retryable).
        """
        if isinstance(e, UnreadableAnswer):
            # A web page answers the same way a second time; a backup at
            # another address may still work. A cut-off answer is worth a retry.
            return "fatal_request" if e.page else "transient"
        # A structured status first, so a number inside a request id or a
        # token count is not read as one.
        status = _status_of(e)
        msg = _error_text(e, status)
        # A pace, not a balance: worth the wait, or the fallback model.
        if status == 429 and _FREE_TIER_PACE.search(msg) and not _NO_FREE_TIER.search(msg):
            return "rate_limit"
        # Before the 429 check: OpenAI, Kimi and Zhipu answer an exhausted
        # quota with a 429; a wrong Gemini key is a 400.
        if status == 402 or model_problem(status, msg) in ("no_balance", "key") or any(k in msg for k in (
                "payment required", "insufficient_quota", "insufficient balance",
                "exceeded your current quota")):
            return "fatal_auth"
        if status in (429, 529) or any(k in msg for k in (
                "rate limit", "rate_limit", "too many requests", "overloaded")):
            return "rate_limit"
        if status in (401, 403) or any(k in msg for k in (
                "invalid api key", "authentication", "insufficient",
                "balance", "quota", "billing")):
            return "fatal_auth"
        if status in (400, 404, 422) or any(k in msg for k in (
                "model not found", "bad request", "invalid request", "unprocessable")):
            return "fatal_request"
        return "transient"

    async def _call_llm(
        self,
        system: str,
        messages: list[dict],
        model: str,
        max_tokens: int = 4096,
        enable_search: bool = True,
        disable_thinking: bool = False,
        temperature: float | None = None,
        search_hint: str = "",
        json_object: bool = False,
        plain_text_fallback: bool = False,
    ) -> str:
        """OpenAI-compatible chat completion with web search, jittered retry and
        error-driven fallback. `json_object` sets response_format, without which
        a thinking model drops the JSON protocol on some turns.

        `plain_text_fallback` (reply calls only, where `reply` IS the schema):
        with response_format and a prior assistant turn DeepSeek can answer
        blank, so a still-blank reply is asked once more without it and the
        prose wrapped by `_as_protocol_object`."""
        if not (self.base_url and self.api_key):
            logger.warning("[Agent] missing base_url/api_key; cannot call LLM")
            return ""

        async def _do_call(mtok: int, mdl: str, force_disable_thinking: bool = False,
                           force_plain_text: bool = False):
            # Per call: `mdl` changes across the rungs, and the endpoint with it.
            _url, _key = self._endpoint_for(mdl)
            payload = {"model": mdl, "max_tokens": mtok, "messages": _oai_messages}
            if temperature is not None:
                payload["temperature"] = temperature
            if json_object and not force_plain_text:
                payload["response_format"] = {"type": "json_object"}
            if disable_thinking or force_disable_thinking:
                self._thinking_off(payload, _url)
            resp = await self._post_chat(_url, _key, payload,
                                         timeout=self.llm_timeout_s)
            resp.raise_for_status()
            try:
                body = resp.json()
            except ValueError:
                raise UnreadableAnswer(_url, str(getattr(resp, "text", "") or "")) from None
            if isinstance(body, dict) and (body.get("error") or not body.get("choices")):
                raise ProviderError(body, _key)
            return body

        # Web search grounding; a failure never blocks the reply.
        if enable_search:
            messages = await self._ground_with_search(messages, hint=search_hint)

        # OpenAI endpoint uses a single system message; provider auto prefix-caches.
        _oai_messages = ([{"role": "system", "content": system}] if system else []) + list(messages)

        # Recovery: transient errors back off and retry; throttling arms a
        # cooldown and switches to the fallback at once; anything else but
        # auth gets one last try on the fallback.
        async def _call_with_recovery():
            cur_model = model
            # A model that was throttled or unreachable is skipped by every
            # caller while it cools down: a DM would otherwise sit through the
            # retries each turn. One refused request does not count.
            skipped, last_try = "", False
            if (self.llm_fallback_model and cur_model != self.llm_fallback_model
                    and self._unreachable_until.get(cur_model, 0.0) > time.time()):
                skipped, cur_model = cur_model, self.llm_fallback_model
            attempt = 0
            while True:
                try:
                    return (await _do_call(max_tokens, cur_model)), cur_model
                except Exception as e:
                    kind = self._classify_api_error(e)
                    if kind in ("transient", "rate_limit") and self.llm_fallback_model:
                        self._unreachable_until[cur_model] = time.time() + (
                            self.llm_rate_limit_cooldown_s if kind == "rate_limit"
                            else self.llm_fallback_duration_s)
                    # The fallback it started on failed too: the model that was
                    # cooling down gets its one try after all.
                    if skipped and kind != "fatal_auth" and (
                            kind == "fatal_request" or attempt >= self.api_max_retries):
                        cur_model, skipped, attempt = skipped, "", self.api_max_retries
                        last_try = True
                        self._unreachable_until.pop(cur_model, None)
                        continue
                    # Throttled: cool down whichever model failed (the short,
                    # metering window) and switch to a distinct fallback now.
                    if kind == "rate_limit" and self.llm_fallback_model:
                        self._fallback_until[cur_model] = max(
                            self._fallback_until.get(cur_model, 0.0),
                            time.time() + self.llm_rate_limit_cooldown_s)
                        if cur_model != self.llm_fallback_model and not last_try:
                            logger.warning(
                                "[Agent] throttled (model=%s); cooldown %ds, switching to fallback=%s: %s",
                                cur_model, self.llm_rate_limit_cooldown_s, self.llm_fallback_model, e)
                            cur_model = self.llm_fallback_model
                            attempt = 0  # give the fallback model its own retry budget
                            continue
                    # A hang or a dropped connection: a retry on the same model
                    # would spend the turn's budget before the backup is asked.
                    if (kind == "transient" and isinstance(e, httpx.TransportError)
                            and self.llm_fallback_model
                            and cur_model != self.llm_fallback_model and not last_try):
                        self._fallback_until[cur_model] = max(
                            self._fallback_until.get(cur_model, 0.0),
                            time.time() + self.llm_fallback_duration_s)
                        logger.warning(
                            "[Agent] model=%s did not answer (%s); switching to fallback=%s",
                            cur_model, type(e).__name__, self.llm_fallback_model)
                        cur_model = self.llm_fallback_model
                        attempt = 0
                        continue
                    # Transient: exponential backoff + jitter, retry same model.
                    if (kind in ("transient", "rate_limit")
                            and attempt < self.api_max_retries):
                        delay = (1.5 * (2 ** attempt)) * (0.7 + random.random() * 0.6)
                        attempt += 1
                        logger.warning(
                            "[Agent] API %s error (attempt %d/%d, model=%s), retrying in %.1fs: %s",
                            kind, attempt, self.api_max_retries, cur_model, delay, e)
                        await asyncio.sleep(delay)
                        continue
                    # Exhausted or request-level: one last try on the fallback,
                    # which can't fix auth or billing.
                    if kind != "fatal_auth" and self.llm_fallback_model:
                        self._fallback_until[cur_model] = max(
                            self._fallback_until.get(cur_model, 0.0),
                            time.time() + self.llm_fallback_duration_s)
                        if cur_model != self.llm_fallback_model and not last_try:
                            logger.warning(
                                "[Agent] model=%s failed (%s); last attempt on fallback=%s: %s",
                                cur_model, kind, self.llm_fallback_model, e)
                            cur_model = self.llm_fallback_model
                            attempt = 0  # give the fallback model its own retry budget
                            continue
                    if kind == "fatal_auth":
                        self._report_fatal(e, cur_model)
                        # The page's word on a wrong key would be read as the main model's.
                        e.on_fallback = self._separate_fallback(cur_model)
                    # A web page where the model should be is no model reached
                    # either, though the 200 it came with had cleared the mark.
                    if ((kind == "transient" or isinstance(e, UnreadableAnswer))
                            and cur_model == self.model):
                        self.__dict__["model_unreachable"] = True
                    if kind == "fatal_auth" or self.__dict__.get("model_unreachable"):
                        self._note_check(cur_model, False)
                    # A 429's body says which limit it was; httpx's message does not.
                    logger.warning("[Agent] LLM call failed (model=%s, %s): %s %s",
                                   cur_model, kind, e,
                                   _response_text(e)[:300] if kind == "rate_limit" else "")
                    raise

        def _pick(d: dict) -> tuple[str, str]:
            choice = (d.get("choices") or [{}])[0]
            return (answer_text(choice.get("message") or {}),
                    choice.get("finish_reason", "?"))

        def _hidden_reasoning(d: dict) -> str:
            # Only to decide on a retry, never to take text from: salvaging a
            # reasoning fragment would cross the protocol boundary.
            choice = (d.get("choices") or [{}])[0]
            return ((choice.get("message") or {}).get("reasoning_content") or "").strip()

        data, used_model = await _call_with_recovery()
        try:
            text, finish = _pick(data)
            reasoning = _hidden_reasoning(data)
        except Exception as e:
            logger.warning("[Agent] failed to parse LLM response: %s; data=%.300s", e, str(data))
            return ""

        def _budget_starved(t: str, fin: str) -> bool:
            # Truncation: no visible text, or a half-emitted JSON object the
            # parser would drop.
            if fin != "length":
                return False
            if not t:
                return True
            if json_object:
                try:
                    json.loads(t)
                except (json.JSONDecodeError, TypeError):
                    return True
            return False

        async def _once_more(what: str, mtok: int, **force):
            """Ask the model that answered one more time: (text, finish), or
            None when that failed. `data` becomes the new response, whose
            usage is the one reported."""
            nonlocal data
            try:
                data = await _do_call(mtok, used_model, **force)
                return _pick(data)
            except Exception as e:
                logger.warning("[Agent] %s failed: %s: %s",
                               what, type(e).__name__, e)
                return None

        if _budget_starved(text, finish):
            # A reasoning model can spend the whole budget thinking: retry once
            # with a bigger one, then say plainly what happened.
            retry_tokens = max_tokens * 4
            logger.warning(
                "[Agent] empty reply, finish_reason=length (model=%s, "
                "max_tokens=%d) — retrying once at %d. If this repeats, the "
                "model is likely a reasoning model whose thinking tokens "
                "exhaust the budget before the answer; pick a non-reasoning "
                "model or raise the cap.",
                used_model, max_tokens, retry_tokens)
            again = await _once_more("retry at a larger budget", retry_tokens)
            if again is not None:
                text, finish = again
            if not text:
                logger.warning(
                    "[Agent] still empty at max_tokens=%d (model=%s). This model "
                    "cannot answer within the budget — switch to a non-reasoning "
                    "model, or one that accepts thinking off.",
                    retry_tokens, used_model)
        elif not text and finish == "stop" and not disable_thinking and reasoning:
            # Some thinking models put the whole answer in reasoning_content and
            # finish "stop" with blank content; thinking off answers in content.
            logger.warning(
                "[Agent] blank content with %d chars of reasoning_content "
                "(model=%s); retrying once with thinking disabled",
                len(reasoning), used_model)
            again = await _once_more("retry with thinking disabled", max_tokens,
                                     force_disable_thinking=True)
            if again is not None:
                text, finish = again
            if not text:
                logger.warning("[Agent] LLM returned empty text; finish_reason=%s (model=%s)",
                               finish, used_model)
        elif not text and finish == "content_filter":
            logger.warning("[Agent] the provider's content filter withheld the answer "
                           "(model=%s)", used_model)
        elif not text:
            logger.warning("[Agent] LLM returned empty text; finish_reason=%s (model=%s)",
                           finish, used_model)
        # Last rung, after the ladder so it catches whatever is still blank.
        # JSON mode is a request, not a guarantee: prose is the reply.
        if (text and json_object and plain_text_fallback
                and not re.sub(r"^```(?:json)?\s*", "", text.lstrip(),
                               flags=re.IGNORECASE).startswith(("{", "["))):
            logger.info("[Agent] prose answer in JSON mode, wrapped (model=%s)",
                        used_model)
            text = _as_protocol_object(text)
        if not text and json_object and plain_text_fallback:
            logger.warning(
                "[Agent] blank content in json_object mode (model=%s, "
                "finish=%s); retrying once WITHOUT response_format",
                used_model, finish)
            again = await _once_more("plain-text retry", max_tokens,
                                     force_plain_text=True)
            plain = again[0] if again is not None else ""
            if plain:
                text = _as_protocol_object(plain)
                logger.info("[Agent] plain-text retry recovered %d chars (model=%s)",
                            len(plain), used_model)
        # Cache usage comes in DeepSeek's and the OpenAI-style spelling.
        usage = data.get("usage") or {}
        _hit = usage.get("prompt_cache_hit_tokens")
        _miss = usage.get("prompt_cache_miss_tokens")
        if _hit is None and isinstance(usage.get("prompt_tokens_details"), dict):
            _hit = usage["prompt_tokens_details"].get("cached_tokens")
        _in = usage.get("prompt_tokens")
        # Logged at hit=0 too: a zero hit rate is what is worth noticing.
        if _in or _hit or _miss:
            logger.info("[Agent] cache: hit=%s miss=%s in=%s (model=%s)",
                        _hit or 0, _miss, _in, used_model)
        return text

    async def probe_models(self) -> None:
        """Lightweight probe at startup to confirm what each endpoint actually
        returns; one that passed within a day is not repeated."""
        if not self.enabled:
            return
        gate = self.llm_judge_model
        logger.info("[Agent] models: replies %s, reply gate %s%s", self.model, gate,
                    " (the reply model; LLM_JUDGE_MODEL can name a cheaper one)"
                    if gate == self.model else "")

        # DM shares the primary endpoint, so the group probe covers it. The
        # fallback is probed only on its own endpoint, so a typo there shows
        # now rather than during the outage it exists for.
        probes = [("group", self.model)]
        if self._endpoint_for(self.llm_fallback_model) != self._endpoint_for(self.model):
            probes.append(("fallback", self.llm_fallback_model))
        for label, model in probes:
            url, key = self._endpoint_for(model)
            if check_holds(self.memory_file.parent, url, key, model):
                continue
            payload = {"model": model,
                       "messages": [{"role": "user", "content": "hi"}],
                       "max_tokens": 1}
            # A host of unknown dialect is asked about `thinking` here, before
            # the first gate call; _post_chat remembers the answer.
            if self._thinking_verdict(url, model) is None:
                payload["thinking"] = {"type": "disabled"}
            try:
                with purpose("check"):
                    r = await self._post_chat(url, key, payload, timeout=15)
                r.raise_for_status()
                actual = r.json().get("model", "?")
                logger.info("[Agent] %s model probe OK: configured=%s actual=%s",
                            label, model, actual)
                self._note_check(model, True)
            except Exception as e:
                if self._classify_api_error(e) == "fatal_auth":
                    self._report_fatal(e, model)
                logger.warning("[Agent] %s model probe failed: %s", label, e)
                # What the page's status shows, until an answer from the model clears it.
                if label == "group":
                    self.__dict__["model_unreachable"] = True
        await self._probe_embeddings()

    def _note_check(self, model: str, passed: bool) -> None:
        note_check(self.memory_file.parent, *self._endpoint_for(model), model, passed)

    async def _probe_embeddings(self) -> None:
        """Say at startup whether a configured embedding endpoint answers, and
        embed the pools before the first turn needs them."""
        if not self.embedding_model:
            return
        try:
            vectors = await self._embed(["hi"], 15.0)
        except Exception as e:
            self._embedding_failed(e)
            return
        logger.info("[Agent] embedding probe OK: model=%s dims=%d",
                    self.embedding_model, len(vectors[0]))
        self._start_embedding_backfill()

    def _pick_group_model(self, mode: str = "") -> str:
        """Primary or fallback model. Frequency-driven downgrade applies only to
        self-initiated modes: being @-ed often must not make the bot dumber."""
        now = time.time()
        while self.model_calls and self.model_calls[0] < now - self.llm_rate_window_s:
            self.model_calls.popleft()

        # A real provider throttle on the primary applies to every mode.
        if self._fallback_until.get(self.model, 0.0) > now:
            return self.llm_fallback_model

        # called/admin are exempt from the frequency downgrade.
        if mode in ("called", ADMIN_MODE):
            return self.model

        # Self-initiated modes: still inside the frequency-downgrade cooldown
        if self._freq_fallback_until > now:
            return self.llm_fallback_model

        # Rate threshold exceeded → arm the (self-throttling) downgrade
        if len(self.model_calls) >= self.llm_rate_threshold:
            self._freq_fallback_until = now + self.llm_fallback_duration_s
            if self.llm_fallback_model == self.model:
                logger.warning(
                    "[Agent] busy (%d calls in %ds): unasked turns use the same model; "
                    "set LLM_FALLBACK_MODEL to a cheaper one",
                    len(self.model_calls), self.llm_rate_window_s)
                return self.model
            logger.warning(
                "[Agent] high call rate (%d/%ds); self-initiated modes fall back to %s for %ds",
                len(self.model_calls), self.llm_rate_window_s,
                self.llm_fallback_model, self.llm_fallback_duration_s,
            )
            return self.llm_fallback_model

        return self.model
