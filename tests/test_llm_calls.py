"""How a model call reads a provider's errors and learns its dialect: retries,
JSON mode, fallback models and their cooldowns."""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

import httpx

from persona_agent.agent import Agent
from persona_agent.endpoints import adapt_rejected_payload
from persona_agent.textproc import TextProcessing

from helpers import check, isolated_agent


def make_agent(tmp: Path, base_url: str) -> Agent:
    a = isolated_agent(tmp, persona_name="Luna", base_url=base_url)
    a.model = a.llm_fallback_model = a.llm_judge_model = "m"
    a.api_max_retries = 0
    return a


def _error(status: int, body: str) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://llm.example/v1/chat/completions")
    response = httpx.Response(status, request=request, text=body)
    return httpx.HTTPStatusError(f"{status}", request=request, response=response)


def test_only_an_account_status_reads_the_body_for_account_words() -> None:
    classify = Agent._classify_api_error
    for status, body in ((503, "insufficient capacity, try later"),
                         (502, "upstream quota service unavailable")):
        got = classify(_error(status, body))
        check(f"{status} {body!r} is an outage, retried", got == "transient", got)
    for body in ("my bank balance is low", "rate limit exceeded in your text"):
        got = classify(_error(400, body))
        check(f"a 400 echoing {body!r} is the request's fault", got == "fatal_request", got)
    for status, body, want in (
            (401, "invalid api key", "fatal_auth"),
            (403, "Insufficient Balance", "fatal_auth"),
            (429, '{"error": {"type": "insufficient_quota"}}', "fatal_auth"),
            (429, '{"error": {"message": "账户余额不足"}}', "fatal_auth"),
            (429, "rate limit reached", "rate_limit")):
        got = classify(_error(status, body))
        check(f"{status} {body!r} -> {want}", got == want, got)


def test_a_400_refuses_a_field_only_when_it_names_the_field() -> None:
    for text, model in (("Model does not exist: Qwen3-235B-Thinking", "Qwen3-235B-Thinking"),
                        ("unknown model kimi-k2-thinking", "other"),
                        ("invalid request: messages[1]: I was thinking about it", "m")):
        payload = {"model": model, "thinking": {"type": "disabled"}}
        check(f"{text!r} keeps `thinking`",
              adapt_rejected_payload(payload, text) == "" and "thinking" in payload)
    for text in ("property 'thinking' is unsupported",
                 "Unrecognized request argument supplied: thinking",
                 "[{'type': 'extra_forbidden', 'loc': ('body', 'thinking'), "
                 "'msg': 'Extra inputs are not permitted'}]",
                 'Invalid JSON payload received. Unknown name "thinking": Cannot find field.'):
        payload = {"model": "m", "thinking": {"type": "disabled"}}
        check(f"{text!r} drops `thinking`", adapt_rejected_payload(payload, text) == "thinking")
    payload = {"model": "m", "temperature": 3.0}
    check("a temperature value error keeps the temperature",
          adapt_rejected_payload(payload, "temperature: unknown value, must be in [0, 2]") == ""
          and payload["temperature"] == 3.0, repr(payload))


class _Endpoint:
    """Fake chat endpoint: `answer(payload)` -> (status, body text)."""

    def __init__(self, answer) -> None:
        self.answer, self.sent = answer, []

    def __call__(self, **kw):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        self.sent.append((json["model"], "thinking" in json))
        status, text = self.answer(json)
        request = httpx.Request("POST", url)
        if status == 200:
            return httpx.Response(200, request=request, json={"choices": [
                {"message": {"content": "ok"}, "finish_reason": "stop"}]})
        return httpx.Response(status, request=request, text=text)


async def _gate(agent: Agent, model: str = "m") -> str:
    try:
        return await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                     model=model, max_tokens=50, enable_search=False,
                                     disable_thinking=True)
    except httpx.HTTPStatusError:
        return "error"


async def test_a_refusal_is_remembered_only_when_the_retry_works(tmp: Path) -> None:
    agent = make_agent(tmp, "https://api.deepseek.com")
    agent.model = agent.llm_fallback_model = "Qwen3-235B-Thinking"
    http = _Endpoint(lambda p: (400, f"Model does not exist: {p['model']}"))
    agent._http = http
    check("a wrong model name fails", await _gate(agent, agent.model) == "error")
    check("...without a retry that drops `thinking`",
          http.sent == [(agent.model, True)], repr(http.sent))
    http.answer = lambda p: (400, "property 'thinking' is unsupported" if "thinking" in p
                             else "model is overloaded, bad request")
    await _gate(agent, agent.model)
    http.answer = lambda p: (200, "")
    http.sent.clear()
    await _gate(agent, agent.model)
    check("a refusal whose retry also failed is not remembered",
          http.sent == [(agent.model, True)], repr(http.sent))


async def test_the_thinking_verdict_is_per_model(tmp: Path) -> None:
    agent = make_agent(tmp, "https://gateway.example/v1")
    agent.llm_fallback_thinking = True
    http = _Endpoint(lambda p: (400, "property 'thinking' is unsupported")
                     if p["model"] == "thinker" and "thinking" in p else (200, ""))
    agent._http = http
    check("the model that refuses it answers", await _gate(agent, "thinker") == "ok")
    http.sent.clear()
    await _gate(agent, "plain")
    await _gate(agent, "thinker")
    check("another model on the same gateway is still sent it",
          http.sent == [("plain", True), ("thinker", False)], repr(http.sent))


async def test_an_unknown_endpoint_is_asked_by_its_first_gate_call(tmp: Path) -> None:
    """No startup probe ran (personagent chat, demo and eval never run one)."""
    for refuses, want in ((False, True), (True, False)):
        agent = make_agent(tmp, "https://proxy.example/v1")
        # A refusal in words of its own, as an unknown server may phrase it.
        http = _Endpoint(lambda p: (422, "bad body") if refuses and "thinking" in p
                         else (200, ""))
        agent._http = http
        check(f"asked and answered (refuses={refuses})", await _gate(agent) == "ok")
        check("...sending `thinking` first",
              http.sent[0] == ("m", True), repr(http.sent))
        http.sent.clear()
        await _gate(agent)
        check(f"the next gate call sends it only if it was taken ({want})",
              http.sent == [("m", want)], repr(http.sent))


def test_a_base_url_is_judged_by_the_resolver_that_uses_it() -> None:
    from persona_agent import preflight
    from persona_agent.endpoints import chat_completions_url

    check("an uppercase version is a version root",
          chat_completions_url("https://llm.example/V1") == "https://llm.example/V1/chat/completions")

    def found(**env):
        return {(f.level, f.key): f.detail for f in preflight.check_config(
            env={"LLM_API_KEY": "sk-x", **env})}

    for base in ("https://api.groq.com/openai/v1", "https://api.groq.com/openai",
                 "https://generativelanguage.googleapis.com/v1beta/openai"):
        check(f"{base} is fine", not found(LLM_BASE_URL=base), repr(found(LLM_BASE_URL=base)))
    gemini = found(LLM_BASE_URL="https://generativelanguage.googleapis.com/v1beta")
    check("Gemini's native /v1beta is named, with the address to use",
          "https://generativelanguage.googleapis.com/v1beta/openai"
          in gemini.get(("WARN", "LLM_BASE_URL"), ""), repr(gemini))
    for key, level in (("LLM_BASE_URL", "ERROR"), ("LLM_FALLBACK_BASE_URL", "WARN"),
                       ("EMBEDDING_BASE_URL", "WARN")):
        got = found(**{key: "api.deepseek.com", "LLM_FALLBACK_MODEL": "f",
                       "LLM_FALLBACK_API_KEY": "k", "EMBEDDING_MODEL": "e"})
        check(f"{key} without a scheme is named", "https://api.deepseek.com"
              in got.get((level, key), ""), repr(got))


# ---------------------------------------------------------------------------
# Routing, retries, JSON mode, fallback models and cooldowns
# ---------------------------------------------------------------------------

def test_pick_group_model_mode_exempt() -> None:
    """Frequency-driven downgrade must exempt called/admin (no 'dumber when most
    @-ed'); error-driven fallback (_fallback_until, keyed by model name) must
    apply to ALL modes."""
    from collections import deque
    with tempfile.TemporaryDirectory() as d:
        a = isolated_agent(Path(d))
        a.model, a.llm_fallback_model = "pro", "flash"
        a.llm_rate_window_s = 60
        a.llm_rate_threshold = 5
        a.llm_fallback_duration_s = 300
        a.model_calls = deque([time.time()] * 6)  # over threshold
        check("route: hot window called stays pro", a._pick_group_model("called") == "pro")
        check("route: hot window admin stays pro", a._pick_group_model("owner") == "pro")
        check("route: hot window followup downgrades", a._pick_group_model("followup") == "flash")
        check("route: after trip judge downgraded", a._pick_group_model("judge") == "flash")
        check("route: after trip called still pro", a._pick_group_model("called") == "pro")
        a._freq_fallback_until = 0.0
        a._fallback_until = {"pro": time.time() + 100}  # real 429 on the primary
        check("route: api-429 downgrades called too", a._pick_group_model("called") == "flash")
        check("route: api-429 downgrades admin too", a._pick_group_model("owner") == "flash")


async def test_cache_hits_are_logged_in_either_spelling(tmp: Path, caplog) -> None:
    """The cache line read only DeepSeek's usage keys, so it never fired on
    an OpenAI-style provider (prompt_tokens_details.cached_tokens), and a
    zero hit rate was indistinguishable from no telemetry at all."""
    import logging

    agent = isolated_agent(tmp)

    class _Resp:
        def __init__(self, usage: dict) -> None:
            self._usage = usage

        def raise_for_status(self) -> None:
            pass

        def json(self):
            return {"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
                    "usage": self._usage}

    class _HTTP:
        def __init__(self, usage: dict) -> None:
            self._usage = usage

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            return _Resp(self._usage)

    async def cache_line(usage: dict) -> str:
        caplog.clear()
        agent._http = lambda **kw: _HTTP(usage)
        with caplog.at_level(logging.INFO, logger="agent"):
            await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                  model="m", max_tokens=100, enable_search=False)
        lines = [r.getMessage() for r in caplog.records if "cache:" in r.getMessage()]
        return lines[0] if lines else ""

    line = await cache_line({"prompt_tokens": 500,
                             "prompt_tokens_details": {"cached_tokens": 300}})
    check("cache: the OpenAI-style spelling is read",
          "hit=300" in line and "in=500" in line, repr(line))
    line = await cache_line({"prompt_tokens": 500, "prompt_cache_hit_tokens": 120,
                             "prompt_cache_miss_tokens": 380})
    check("cache: DeepSeek's spelling still is",
          "hit=120" in line and "miss=380" in line, repr(line))
    line = await cache_line({"prompt_tokens": 500})
    check("cache: a zero hit rate is logged, not silent",
          "hit=0" in line and "in=500" in line, repr(line))


async def test_truncated_reply_retries_once(tmp: Path) -> None:
    """An empty reply with finish_reason=length must be diagnosed, not shrugged at.

    A reasoning model spends the budget on its chain of thought and can hit the
    cap before emitting a single visible token, so every turn comes back empty.
    The only clue used to be "finish_reason=length" in a warning, which does not
    tell an operator that their model choice is the cause. Found by running the
    benchmark against deepseek-v4-pro: every reply empty, every self-eval 1/5,
    and nothing in the logs pointing at why."""
    agent = isolated_agent(tmp)
    budgets: list[int] = []

    class _Resp:
        def __init__(self, content: str) -> None:
            self._c = content

        def raise_for_status(self) -> None:
            pass

        def json(self):
            return {"choices": [{"message": {"content": self._c},
                                 "finish_reason": "length" if not self._c else "stop"}]}

    class _HTTP:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            budgets.append(json["max_tokens"])
            return _Resp("" if len(budgets) == 1 else '{"reply":"recovered"}')

    agent._http = lambda **kw: _HTTP()
    out = await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                model="reasoner", max_tokens=1200,
                                enable_search=False)
    check("truncation: retried once at a larger budget",
          budgets == [1200, 4800], repr(budgets))
    check("truncation: the retry's answer is returned",
          out == '{"reply":"recovered"}', repr(out))

    # json_object mode: a truncated non-empty JSON with finish=length must
    # also retry -- it used to bypass the empty-only check and get dropped by
    # the fail-closed parser with no length warning at all. And the payload
    # must actually carry response_format, or none of this mode exists.
    budgets.clear()
    payloads = []

    class _Trunc(_Resp):
        def json(self):
            return {"choices": [{"message": {"content": '{"reasoning": "half'},
                                 "finish_reason": "length" if len(budgets) == 1
                                 else "stop"}]}

    class _HTTP3(_HTTP):
        async def post(self, url, headers=None, json=None):
            budgets.append(json["max_tokens"])
            payloads.append(json)
            if len(budgets) == 1:
                return _Trunc("")
            return _Resp('{"reply":"whole"}')

    agent._http = lambda **kw: _HTTP3()
    out = await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                model="m", max_tokens=1200,
                                enable_search=False, json_object=True)
    check("truncation: half-emitted JSON retries too",
          budgets == [1200, 4800], repr(budgets))
    check("truncation: whole JSON comes back from the retry",
          out == '{"reply":"whole"}', repr(out))
    check("json_object: payload carries response_format",
          all(pl.get("response_format") == {"type": "json_object"}
              for pl in payloads), repr(payloads[:1]))

    # A non-length empty reply must NOT trigger the retry.
    budgets.clear()

    class _EmptyStop(_Resp):
        def json(self):
            return {"choices": [{"message": {"content": ""},
                                 "finish_reason": "stop"}]}

    class _HTTP2(_HTTP):
        async def post(self, url, headers=None, json=None):
            budgets.append(json["max_tokens"])
            return _EmptyStop("")

    agent._http = lambda **kw: _HTTP2()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model="m", max_tokens=1200, enable_search=False)
    check("truncation: an empty stop is not retried", budgets == [1200], repr(budgets))


async def test_blank_content_with_reasoning_retries_thinking_disabled(tmp: Path) -> None:
    """A thinking model (deepseek-v4-flash) can put the ENTIRE protocol answer
    in reasoning_content and leave `content` whitespace while finishing
    normally -- finish_reason="stop", not "length", so the truncation retry
    above never fires, and the stripped "" became a silent turn. Intermittent
    and prompt-dependent. The fix is one retry with thinking forced off; text
    is never salvaged from reasoning_content itself, because a fluent
    reasoning fragment is indistinguishable from an ordinary chat line."""
    agent = isolated_agent(tmp)
    payloads: list[dict] = []
    reasoning_blob = "the user hit a missing-header build error, " * 8
    answer = '{"reasoning":"","intent":"chat","reply":"try the include path","mem":""}'

    class _Resp:
        def __init__(self, content: str, reasoning: str = "") -> None:
            self._c, self._r = content, reasoning

        def raise_for_status(self) -> None:
            pass

        def json(self):
            msg = {"content": self._c}
            if self._r:
                msg["reasoning_content"] = self._r
            return {"choices": [{"message": msg, "finish_reason": "stop"}]}

    class _HTTP:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            payloads.append(json)
            if len(payloads) == 1:
                return _Resp("   ", reasoning=reasoning_blob)
            return _Resp(answer)

    async def call(**kw) -> str:
        payloads.clear()
        agent._http = lambda **_kw: _HTTP()
        return await agent._call_llm(
            "sys", [{"role": "user", "content": "hi"}], model="deepseek-v4-flash",
            max_tokens=1200, enable_search=False, json_object=True, **kw)

    out = await call()
    check("blank+reasoning: retried exactly once", len(payloads) == 2, repr(payloads))
    check("blank+reasoning: the first ask left thinking on",
          "thinking" not in payloads[0], repr(payloads[0]))
    check("blank+reasoning: the retry forces thinking off",
          payloads[1].get("thinking") == {"type": "disabled"}, repr(payloads[1]))
    check("blank+reasoning: the retry keeps the same token budget",
          payloads[1].get("max_tokens") == 1200, repr(payloads[1]))
    check("blank+reasoning: the retry keeps json_object mode",
          payloads[1].get("response_format") == {"type": "json_object"},
          repr(payloads[1]))
    check("blank+reasoning: the retry's reply is returned, not the reasoning",
          out == answer, repr(out))

    # Thinking was already off: the same request again would answer the same.
    out = await call(disable_thinking=True)
    check("blank+reasoning: no retry when the caller already disabled thinking",
          len(payloads) == 1 and out == "", repr((len(payloads), out)))

    class _HTTPNormal(_HTTP):
        async def post(self, url, headers=None, json=None):
            payloads.append(json)
            return _Resp('{"reply":"fine"}', reasoning=reasoning_blob)

    payloads.clear()
    agent._http = lambda **kw: _HTTPNormal()
    out = await agent._call_llm(
        "sys", [{"role": "user", "content": "hi"}], model="deepseek-v4-flash",
        max_tokens=1200, enable_search=False, json_object=True)
    check("normal reply: reasoning beside real content does not retry",
          len(payloads) == 1 and out == '{"reply":"fine"}',
          repr((len(payloads), out)))


async def test_disabled_thinking_speaks_openrouters_dialect_too(tmp: Path) -> None:
    """`thinking: {type: disabled}` is passed through by OpenRouter and
    ignored by some of its upstreams (measured: qwen3.7-flash and
    deepseek-v4-flash kept reasoning under it, 10-20s and 300+ tokens), so a
    call that asks for no hidden reasoning also sends OpenRouter's own
    `reasoning: {enabled: false}` -- on OpenRouter's host only, since another
    vendor may 400 an unknown field. A call that did not ask keeps its
    reasoning: this only makes an existing request mean what it says."""
    agent = isolated_agent(tmp)
    payloads: list = []

    class _Resp:
        status_code = 200

        def raise_for_status(self) -> None:
            pass

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}

    class _HTTP:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            payloads.append(json)
            return _Resp()

    agent._http = lambda **kw: _HTTP()

    async def call(base_url: str, disable_thinking: bool) -> dict:
        agent.base_url = base_url
        await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                              model=agent.model, max_tokens=100, enable_search=False,
                              disable_thinking=disable_thinking)
        return payloads[-1]

    p = await call("https://openrouter.ai/api/v1", True)
    check("openrouter: thinking off in OpenRouter's own dialect",
          p.get("reasoning") == {"enabled": False}, repr(p))
    check("openrouter: ...and not in DeepSeek's, which it does not need",
          "thinking" not in p, repr(p))
    p = await call("https://api.deepseek.com", True)
    check("deepseek: thinking off in its dialect, and no OpenRouter field leaks to it",
          p.get("thinking") == {"type": "disabled"} and "reasoning" not in p, repr(p))
    p = await call("https://llm.example/api/v4/chat/completions", True)
    check("a vendor of unknown dialect is asked in DeepSeek's dialect, not OpenRouter's",
          p.get("thinking") == {"type": "disabled"} and "reasoning" not in p, repr(p))
    p = await call("https://openrouter.ai/api/v1", False)
    check("openrouter: a call that keeps its reasoning is not changed",
          "thinking" not in p and "reasoning" not in p, repr(p))
    # The search decision builds its own payload, and with reasoning on it
    # rarely emits a tool call at all -- so the search never fired.
    agent.base_url = "https://openrouter.ai/api/v1"
    await agent._decide_and_search([], hint="what is the price of gold today")
    p = payloads[-1]
    check("openrouter: the search decision turns reasoning off in its dialect too",
          p.get("reasoning") == {"enabled": False} and "thinking" not in p, repr(p))


async def test_a_vision_verdict_on_openrouter_does_not_think(tmp: Path) -> None:
    """The vision calls budget 60-120 tokens; a reasoning model on OpenRouter
    spent all of them thinking and every caption and verdict came back empty.
    The call site hands the endpoint to the switch, not just the model name."""
    import io

    from PIL import Image

    agent = isolated_agent(tmp)
    agent.vision_model = "qwen/qwen3.7-flash"
    agent.vision_api_key = "vision-key"
    agent.vision_base_url = "https://openrouter.ai/api/v1"
    payloads: list = []

    class _Resp:
        status_code = 200

        def json(self):
            return {"choices": [{"message": {"content": '{"tacky": false}'}}]}

    class _HTTP:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            payloads.append(json)
            return _Resp()

    agent._http = lambda **kw: _HTTP()
    buf = io.BytesIO()
    Image.effect_noise((64, 64), 64).convert("RGB").save(buf, "PNG")
    verdict = await agent._judge_sticker_aesthetic(buf.getvalue())
    check("vision: the verdict still parses", verdict is False, repr(verdict))
    check("vision: OpenRouter's reasoning switch is on the payload",
          payloads and payloads[0].get("reasoning") == {"enabled": False},
          repr(payloads[:1]))


async def test_json_mode_blank_falls_back_to_plain_text(tmp: Path) -> None:
    """With `response_format: json_object` AND a prior assistant turn in the
    history, DeepSeek answers whitespace with finish_reason="stop". Measured,
    4 trials per arm, on two of its models:

        user only                                   blank 1/4
        user + assistant + user                     blank 4/4
        assistant turn reshaped as protocol JSON    blank 4/4
        same messages, no response_format           blank 0/4

    A private chat replays the persona's own turns, so every DM after the
    first could come back empty. Neither earlier rung sees it (not "length",
    no reasoning_content required), so the reply calls get a last rung that
    drops response_format and wraps the prose into the protocol."""
    agent = isolated_agent(tmp)
    payloads: list = []

    class _Resp:
        def __init__(self, content: str, reasoning: str = "") -> None:
            self._c, self._r = content, reasoning

        def raise_for_status(self) -> None:
            pass

        def json(self):
            msg = {"content": self._c}
            if self._r:
                msg["reasoning_content"] = self._r
            return {"choices": [{"message": msg, "finish_reason": "stop"}]}

    class _HTTP:
        def __init__(self, last: str, reasoning: str = "") -> None:
            self._last, self._reasoning = last, reasoning

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            payloads.append(json)
            if "response_format" in json:
                # Whitespace, not "" — the shape the provider actually returns.
                return _Resp("   \n  ", self._reasoning)
            return _Resp(self._last)

    async def call(last: str, reasoning: str = "", **kw) -> str:
        payloads.clear()
        agent._http = lambda **_kw: _HTTP(last, reasoning)
        return await agent._call_llm(
            "sys", [{"role": "user", "content": "hi"}], model="m",
            max_tokens=1200, enable_search=False, json_object=True, **kw)

    out = await call("the street is gone by morning", plain_text_fallback=True)
    check("the blank turn is retried WITHOUT response_format",
          len(payloads) == 2
          and payloads[0].get("response_format") == {"type": "json_object"}
          and "response_format" not in payloads[1],
          repr([sorted(p) for p in payloads]))
    reply, _r, _i, _m = TextProcessing._parse_model_output(out)
    check("...and the recovered prose reaches the parser as the reply",
          reply == "the street is gone by morning", repr((out, reply)))

    # The system prompt still asks for JSON, and the model sometimes obliges
    # with response_format gone: pass it through rather than nest it.
    out = await call('{"reply": "already protocol-shaped"}', plain_text_fallback=True)
    reply, _r, _i, _m = TextProcessing._parse_model_output(out)
    check("a protocol object from the retry is passed through, not double-wrapped",
          reply == "already protocol-shaped", repr((out, reply)))
    out = await call('```json\n{"reply": "fenced"}\n```', plain_text_fallback=True)
    check("...fenced the way a model writes JSON without response_format too",
          TextProcessing._parse_model_output(out)[0] == "fenced", repr(out))
    out = await call('[{"reasoning": "", "intent": "chat", "reply": "wrapped",'
                     ' "mem": ""}]', plain_text_fallback=True)
    check("...or wrapped in an array, which the parser unwraps",
          TextProcessing._parse_model_output(out)[0] == "wrapped", repr(out))

    # After the thinking-off rung, not instead of it: that rung keeps
    # response_format, so a provider that blanks on JSON mode blanks there too.
    out = await call("recovered", reasoning="planned an answer",
                     plain_text_fallback=True)
    check("the plain-text rung runs last, after the thinking-off retry",
          [("response_format" in p, "thinking" in p) for p in payloads]
          == [(True, False), (True, True), (False, False)],
          repr([sorted(p) for p in payloads]))
    check("...and still recovers the turn",
          TextProcessing._parse_model_output(out)[0] == "recovered", repr(out))

    # Off by default: every json_object caller whose schema is not `reply`.
    out = await call("the street is gone by morning")
    check("without the flag there is no second call and nothing is recovered",
          len(payloads) == 1 and out == "", repr((len(payloads), out)))

    # Some upstreams ignore JSON mode and answer in prose on the FIRST call.
    class _ProseHTTP(_HTTP):
        async def post(self, url, headers=None, json=None):
            payloads.append(json)
            return _Resp("the lane is quiet tonight")

    payloads.clear()
    agent._http = lambda **_kw: _ProseHTTP("")
    out = await agent._call_llm(
        "sys", [{"role": "user", "content": "hi"}], model="m", max_tokens=1200,
        enable_search=False, json_object=True, plain_text_fallback=True)
    check("prose answered in JSON mode is wrapped, not dropped, in one call",
          TextProcessing._parse_model_output(out)[0] == "the lane is quiet tonight"
          and len(payloads) == 1, repr((out, len(payloads))))


async def test_only_the_reply_calls_recover_plain_text(tmp: Path) -> None:
    """The plain-text rung is for calls whose schema IS `reply`. The group
    gate's output is a PASS/reply decision; recovering prose for it would
    turn "could not decide" into "decided to say this"."""
    agent = isolated_agent(tmp)
    agent.llm_judge_model = "gate-model"
    calls: list[tuple[str, bool]] = []

    async def fake_call(*, system, messages, model, **kw):
        calls.append((model, kw.get("plain_text_fallback", False)))
        return '{"reasoning": "r", "intent": "chat", "reply": "sure", "mem": ""}'

    agent._call_llm = fake_call
    agent._append_buffer("g", "Alice", "anyone around tonight", "42")
    await agent._think("g", "judge", "anyone around tonight")
    check("group: the gate call does not recover plain text",
          calls[0] == ("gate-model", False), repr(calls))
    check("group: the reply call does",
          len(calls) == 2 and calls[1][1] is True, repr(calls))

    calls.clear()
    await agent._chat_dm([{"role": "user", "content": "hey"}],
                              is_admin=True, pkey="private:42")
    check("private: the 1:1 reply call recovers plain text",
          calls == [(agent.llm_dm_model, True)], repr(calls))


class _429Resp:
    """Minimal httpx.Response stand-in: raise_for_status() always throttles."""

    def raise_for_status(self) -> None:
        raise RuntimeError("429 too many requests (status 429)")

    def json(self):
        return {}


def _llm_http(posts: list, fail_models: set) -> type:
    """Fake ``self._http()`` context manager: 429s for any model in
    ``fail_models``, otherwise a normal stop-finished reply that names the
    model that answered (so the caller can tell which one won)."""

    class _OKResp:
        def __init__(self, mdl: str) -> None:
            self._mdl = mdl

        def raise_for_status(self) -> None:
            pass

        def json(self):
            return {"choices": [{"message": {"content": f"ok from {self._mdl}"},
                                 "finish_reason": "stop"}]}

    class _HTTP:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            mdl = json["model"]
            posts.append(mdl)
            if mdl in fail_models:
                return _429Resp()
            return _OKResp(mdl)

    return _HTTP


def _two_model_agent(tmp: Path) -> Agent:
    a = isolated_agent(tmp)
    a.model, a.llm_fallback_model = "primary", "fallback"
    a.llm_fallback_duration_s = 300
    a.api_max_retries = 0
    return a


async def test_error_cooldown_cools_only_failed_model(tmp: Path) -> None:
    """A 429 on the primary cools ONLY the primary: the fallback stays
    eligible, both as the mid-call failover and on the next
    _pick_group_model() in every mode (error-driven cooldown applies to
    called/admin too)."""
    agent = _two_model_agent(tmp)
    posts: list = []
    agent._http = lambda **kw: _llm_http(posts, {"primary"})()

    out = await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                model="primary", max_tokens=100, enable_search=False)
    check("cooldown: mid-call failover lands on the fallback",
          out == "ok from fallback", repr(out))
    check("cooldown: primary tried once, then fallback -- no bouncing",
          posts == ["primary", "fallback"], repr(posts))
    now = time.time()
    check("cooldown: primary's entry is armed",
          agent._fallback_until.get("primary", 0.0) > now, repr(agent._fallback_until))
    check("cooldown: fallback's entry is untouched -- it never failed",
          "fallback" not in agent._fallback_until, repr(agent._fallback_until))
    picks = {m: agent._pick_group_model(m) for m in ("called", "owner", "followup")}
    check("cooldown: next pick routes straight to fallback for every mode",
          all(p == "fallback" for p in picks.values()), repr(picks))


async def test_a_side_model_failure_does_not_cool_the_group_model(tmp: Path) -> None:
    """The defect the per-model clock fixes: one scalar clock meant a failing
    LLM_DM_MODEL, LLM_JUDGE_MODEL or EVAL_MODEL -- any model sent through
    _call_llm -- armed the cooldown and moved every group reply to the
    fallback, though the primary never failed."""
    agent = _two_model_agent(tmp)
    posts: list = []
    agent._http = lambda **kw: _llm_http(posts, {"dm-model"})()

    out = await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                model="dm-model", max_tokens=100, enable_search=False)
    check("side model: its call still fails over to the fallback",
          out == "ok from fallback" and posts == ["dm-model", "fallback"],
          repr((out, posts)))
    check("side model: only the model that failed is cooling",
          set(agent._fallback_until) == {"dm-model"}, repr(agent._fallback_until))
    picks = {m: agent._pick_group_model(m) for m in ("called", "owner")}
    check("side model: group replies stay on the primary",
          all(p == "primary" for p in picks.values()), repr(picks))


async def test_a_throttled_model_cools_in_seconds_not_minutes(tmp: Path) -> None:
    """A 429 is not a breakage, and treating it as one threw away most of a
    working model: under the one shared 300s window, a primary that 429s on
    one call in four spent most of its time routed around. The call that hit
    the 429 already failed over; the window only has to keep the next few
    turns off the same wall. So `llm_rate_limit_cooldown_s` is for metered, and
    `llm_fallback_duration_s` for a model that answered 400 or ran out of retries."""
    agent = _two_model_agent(tmp)
    agent.llm_rate_limit_cooldown_s = 20
    posts: list = []
    agent._http = lambda **kw: _llm_http(posts, {"primary"})()

    before = time.time()
    out = await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                model="primary", max_tokens=100, enable_search=False)
    check("throttled: the turn is still served, by the fallback",
          out == "ok from fallback", repr(out))
    armed = agent._fallback_until.get("primary", 0.0) - before
    check("throttled: the window is the SHORT one",
          19 <= armed <= 22, f"{armed:.1f}s")

    # The other class of failure keeps the long window: a model that answers
    # 400 will answer 400 again, and five minutes of not asking is cheap.
    broken = _two_model_agent(tmp / "b")
    broken.llm_rate_limit_cooldown_s = 20
    bad: list = []

    class _Bad:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            bad.append(json["model"])
            if json["model"] == "primary":
                raise httpx.HTTPStatusError(
                    "bad request",
                    request=httpx.Request("POST", "https://x.invalid"),
                    response=httpx.Response(400))
            return await _llm_http([], set())().post(url, headers, json)

    broken._http = lambda **kw: _Bad()
    t0 = time.time()
    out = await broken._call_llm("sys", [{"role": "user", "content": "hi"}],
                                 model="primary", max_tokens=100, enable_search=False)
    long_window = broken._fallback_until.get("primary", 0.0) - t0
    check("a 400 is served by the fallback too",
          out == "ok from fallback" and bad == ["primary", "fallback"],
          repr((out, bad)))
    check("a 400 still cools for the long window",
          long_window > 200, f"{long_window:.1f}s")


async def test_error_cooldown_both_models_can_cool(tmp: Path) -> None:
    """One call, two in-call failover attempts: the primary 429s, the call
    fails over to the fallback, and the fallback ALSO throttles -- there is
    nowhere left to route, so the call raises. The per-model dict records
    both cooldowns; the old scalar had no slot for the fallback's own."""
    agent = _two_model_agent(tmp)
    posts: list = []
    agent._http = lambda **kw: _llm_http(posts, {"primary", "fallback"})()

    raised = None
    try:
        await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                              model="primary", max_tokens=100, enable_search=False)
    except RuntimeError as e:
        raised = e
    check("cooldown: the call still raises when both throttle",
          raised is not None and "429" in str(raised), repr(raised))
    check("cooldown: tried primary once then fallback once, no infinite bounce",
          posts == ["primary", "fallback"], repr(posts))
    now = time.time()
    check("cooldown: primary cooled", agent._fallback_until.get("primary", 0.0) > now,
          repr(agent._fallback_until))
    check("cooldown: fallback ALSO cooled",
          agent._fallback_until.get("fallback", 0.0) > now, repr(agent._fallback_until))
    picked = agent._pick_group_model("called")
    check("cooldown: pick still routes to fallback -- no third option",
          picked == "fallback", picked)


async def test_error_cooldown_single_model_unchanged(tmp: Path) -> None:
    """With no distinct fallback (LLM_FALLBACK_MODEL blank resolves to the main
    model) there is nowhere to switch: the call retries the one model and
    raises, exactly as before. The dict does gain the model's own entry, but
    it gates to the same name, so routing is unchanged."""
    agent = isolated_agent(tmp)
    agent.model = agent.llm_fallback_model = "solo"
    agent.api_max_retries = 0
    posts: list = []
    agent._http = lambda **kw: _llm_http(posts, {"solo"})()

    raised = None
    try:
        await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                              model="solo", max_tokens=100, enable_search=False)
    except RuntimeError as e:
        raised = e
    check("cooldown: solo model raises on exhaustion", raised is not None, repr(raised))
    check("cooldown: only ever tried the one model, no phantom switch",
          posts == ["solo"], repr(posts))
    check("cooldown: solo's own entry is armed",
          agent._fallback_until.get("solo", 0.0) > time.time(),
          repr(agent._fallback_until))
    picks = {m: agent._pick_group_model(m) for m in ("called", "followup")}
    check("cooldown: routing unchanged -- still the one model",
          all(p == "solo" for p in picks.values()), repr(picks))


class _EndpointSpy:
    """Fake ``self._http()`` that records (url, bearer key, model) for every
    POST: 429 for a model in ``fail``, otherwise a 200 whose content also
    parses as a self-eval verdict."""

    def __init__(self, seen: list, fail: set = frozenset()) -> None:
        self._seen, self._fail = seen, fail

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        self._seen.append((url, headers["Authorization"], json["model"]))
        if json["model"] in self._fail:
            return _429Resp()

        class _OK:
            status_code = 200

            def raise_for_status(self) -> None:
                pass

            def json(self):
                return {"choices": [{"message": {"content": '{"score": 5, "reason": "ok"}'},
                                     "finish_reason": "stop"}]}
        return _OK()


async def test_the_fallback_model_calls_its_own_endpoint(tmp: Path) -> None:
    """The fallback model used to be only a NAME on the primary's endpoint, so
    an outage at the primary's provider took the fallback down with it.
    LLM_FALLBACK_BASE_URL / LLM_FALLBACK_API_KEY give it an endpoint of its own, used
    wherever that model is called: the in-call failover, and the gate,
    search decision and self-eval, whose models default to it."""
    agent = _two_model_agent(tmp)
    agent.base_url, agent.api_key = "https://primary.example", "primary-key"
    agent.llm_fallback_base_url = "https://fallback.example/v1"
    agent.llm_fallback_api_key = "fallback-key"
    agent.llm_judge_model = agent.eval_model = "fallback"  # what blank resolves to
    agent.llm_dm_model = "dm-model"
    primary = ("https://primary.example/v1/chat/completions", "Bearer primary-key")
    fallback = ("https://fallback.example/v1/chat/completions", "Bearer fallback-key")
    seen: list = []
    agent._http = lambda **kw: _EndpointSpy(seen, fail={"primary"})

    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model="primary", max_tokens=100, enable_search=False)
    check("failover: the primary is asked on its endpoint, the fallback on its own",
          seen == [(*primary, "primary"), (*fallback, "fallback")], repr(seen))

    seen.clear()
    await agent._decide_and_search([], hint="what is the price of gold today")
    check("search decision: the judge model is the fallback, so its endpoint",
          seen == [(*fallback, "fallback")], repr(seen))

    seen.clear()
    agent.examples_seed_file = tmp / "examples.seed.jsonl"
    agent.examples_file = tmp / "examples.jsonl"
    await agent._evaluate_reply("g", "called", "question", "a reply", None, "chat",
                                ["Alice: question"])
    check("self-eval: the eval model is the fallback, so its endpoint",
          seen == [(*fallback, "fallback")], repr(seen))

    seen.clear()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model="dm-model", max_tokens=100, enable_search=False)
    check("every other model name stays on the primary endpoint",
          seen == [(*primary, "dm-model")], repr(seen))

    # The failed primary is cooling down, for every caller and not only a
    # group reply: the next call starts on the fallback without the retries.
    seen.clear()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model="primary", max_tokens=100, enable_search=False)
    check("cooldown: a call for the cooling model goes straight to the fallback",
          seen == [(*fallback, "fallback")], repr(seen))

    # Unset: the fallback shares the primary's endpoint, as it always did.
    agent.llm_fallback_base_url = agent.llm_fallback_api_key = ""
    agent._fallback_until.clear()
    agent._unreachable_until.clear()
    seen.clear()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model="primary", max_tokens=100, enable_search=False)
    check("unset: the fallback is a name on the primary's endpoint",
          seen == [(*primary, "primary"), (*primary, "fallback")], repr(seen))


class _ThinkingSpy:
    """Fake ``self._http()`` recording ``(url, model, sent thinking?)`` per
    POST. A host containing ``rejects`` answers 400 to ``thinking``, as Groq
    does (`400 property 'thinking' is unsupported`); every other answer is a
    reply that is also a web_search tool call."""

    def __init__(self, seen: list, rejects: str = "") -> None:
        self._seen, self._rejects = seen, rejects

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        self._seen.append((url, json["model"], "thinking" in json))
        refused = bool(self._rejects) and self._rejects in url and "thinking" in json

        class _Resp:
            status_code = 400 if refused else 200
            text = "property 'thinking' is unsupported" if refused else ""

            def raise_for_status(self) -> None:
                if refused:
                    raise RuntimeError("400 bad request: property 'thinking' is unsupported")

            def json(self):
                call = {"function": {"name": "web_search",
                                     "arguments": '{"query": "gold price"}'}}
                return {"choices": [{"message": {"content": "ok", "tool_calls": [call]},
                                     "finish_reason": "stop"}]}
        return _Resp()


async def test_a_fallback_on_another_vendor_is_not_sent_thinking(tmp: Path) -> None:
    """`thinking` is DeepSeek's field; Groq and OpenAI answer 400 to it. The
    gate, the search decision and the sticker tagger ask for thinking off and
    run on the judge model, which defaults to the fallback — so with the
    fallback on its own vendor all three went there with the field on EVERY
    turn: the gate had no rung left to fail over to and the bot never spoke
    up in a group, the search never fired, and no sticker was tagged."""
    agent = _two_model_agent(tmp)
    agent.base_url, agent.api_key = "https://api.deepseek.com", "primary-key"
    agent.llm_fallback_base_url = "https://api.groq.com/openai/v1"
    agent.llm_fallback_api_key = "fallback-key"
    agent.llm_judge_model = "fallback"  # what a blank LLM_JUDGE_MODEL resolves to
    primary = "https://api.deepseek.com/v1/chat/completions"
    fallback = "https://api.groq.com/openai/v1/chat/completions"
    seen: list = []
    agent._http = lambda **kw: _ThinkingSpy(seen, rejects="groq.com")

    async def fake_search(query: str, max_results: int = 4) -> str:
        return f"results for {query}"

    agent._web_search = fake_search

    async def thinking_off(model: str) -> str:
        # The gate's and the sticker tagger's call shape.
        return await agent._call_llm(
            "sys", [{"role": "user", "content": "hi"}], model=model,
            max_tokens=100, enable_search=False, disable_thinking=True,
            json_object=True)

    out = await thinking_off(agent.llm_judge_model)
    check("gate on the fallback's vendor: answered, without `thinking`",
          out == "ok" and seen == [(fallback, "fallback", False)], repr((out, seen)))
    seen.clear()
    found = await agent._decide_and_search([], hint="what is the price of gold today")
    check("search decision on the fallback's vendor: fires, without `thinking`",
          found == "results for gold price" and seen == [(fallback, "fallback", False)],
          repr((found, seen)))
    seen.clear()
    await thinking_off("primary")
    check("a vendor known to take it is sent `thinking`",
          seen == [(primary, "primary", True)], repr(seen))

    # Told it takes it, and wrong: the 400 that names the field is retried
    # without it once, and the endpoint is remembered.
    agent.llm_fallback_thinking = True
    seen.clear()
    out = await thinking_off("fallback")
    check("a 400 naming `thinking` is retried without it",
          out == "ok" and seen == [(fallback, "fallback", True),
                                   (fallback, "fallback", False)], repr((out, seen)))
    seen.clear()
    await thinking_off("fallback")
    await agent._decide_and_search([], hint="what is the price of gold today")
    check("...and that endpoint is not sent it again",
          seen == [(fallback, "fallback", False)] * 2, repr(seen))

    agent._api_quirks.clear()
    agent._http = lambda **kw: _ThinkingSpy(seen)
    seen.clear()
    await thinking_off("fallback")
    await agent._decide_and_search([], hint="what is the price of gold today")
    check("LLM_FALLBACK_THINKING: a fallback vendor that takes it is sent it",
          seen == [(fallback, "fallback", True)] * 2, repr(seen))

    agent.llm_fallback_thinking = False
    for base in ("https://api.deepseek.com/beta", ""):
        agent.llm_fallback_base_url = base
        seen.clear()
        await thinking_off("fallback")
        check(f"a fallback on the primary's known host is sent it ({base or 'unset'})",
              [t for _u, _m, t in seen] == [True], repr(seen))


async def test_the_startup_probe_learns_whether_an_endpoint_takes_thinking(tmp: Path) -> None:
    """A host of unknown dialect is asked once, by the startup probe, rather
    than by every gate call: if it takes `thinking` the gate gets it from then
    on, and if it 400s the probe is retried without it and nothing else is
    ever sent it."""
    for rejects, want in (("", True), ("custom.example", False)):
        agent = isolated_agent(tmp)
        agent.base_url = "https://custom.example/v1"
        agent.model = agent.llm_fallback_model = agent.llm_judge_model = "m"
        seen: list = []
        agent._http = lambda **kw: _ThinkingSpy(seen, rejects=rejects)
        await agent.probe_models()
        url = "https://custom.example/v1/chat/completions"
        check(f"the probe asked about `thinking` (rejects={bool(rejects)})",
              seen[0] == (url, "m", True), repr(seen))
        check("...and answered, retried without it when refused",
              [t for _u, _m, t in seen] == ([True] if want else [True, False]),
              repr(seen))
        seen.clear()
        await agent._call_llm("sys", [{"role": "user", "content": "hi"}], model="m",
                              max_tokens=100, enable_search=False,
                              disable_thinking=True)
        check(f"a gate call afterwards sends it only if it was taken ({want})",
              seen == [(url, "m", want)], repr(seen))
    agent.base_url = "https://api.openai.com"
    agent._api_quirks.clear()
    seen.clear()
    await agent.probe_models()
    check("a vendor known to refuse it is not asked",
          [t for _u, _m, t in seen] == [False], repr(seen))


async def test_a_reasoning_model_gets_the_spelling_it_takes(tmp: Path) -> None:
    """OpenAI's reasoning models 400 `max_tokens` and any non-default
    `temperature`. The call is retried once with `max_completion_tokens` and
    without the temperature, and the endpoint and model are remembered."""
    agent = isolated_agent(tmp)
    agent.base_url = "https://api.openai.com"
    agent.model = agent.llm_fallback_model = agent.llm_judge_model = "gpt-5-mini"
    sent: list = []

    class _Resp:
        def __init__(self, status: int, text: str = "") -> None:
            self.status_code, self.text = status, text

        def raise_for_status(self) -> None:
            if self.status_code >= 400:
                raise RuntimeError(f"{self.status_code} bad request")

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}

    class _OpenAI:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            sent.append(sorted(k for k in json if k not in ("model", "messages")))
            if "max_tokens" in json:
                return _Resp(400, "Unsupported parameter: 'max_tokens' is not "
                                  "supported with this model. Use "
                                  "'max_completion_tokens' instead.")
            if "temperature" in json:
                return _Resp(400, "Unsupported value: 'temperature' does not "
                                  "support 0.3 with this model. Only the default "
                                  "(1) value is supported.")
            return _Resp(200)

    agent._http = lambda **kw: _OpenAI()

    async def gate() -> str:
        return await agent._call_llm(
            "sys", [{"role": "user", "content": "hi"}], model="gpt-5-mini",
            max_tokens=1500, enable_search=False, disable_thinking=True,
            temperature=0.3)

    check("the gate answers on a reasoning model", await gate() == "ok")
    check("...after one retry per refused field",
          sent == [["max_tokens", "reasoning_effort", "temperature"],
                   ["max_completion_tokens", "reasoning_effort", "temperature"],
                   ["max_completion_tokens", "reasoning_effort"]], repr(sent))
    sent.clear()
    check("the next call is spelled right the first time", await gate() == "ok")
    check("...with no 400 at all", sent == [["max_completion_tokens", "reasoning_effort"]], repr(sent))


async def test_a_model_that_must_reason_is_asked_for_the_lowest_effort(tmp: Path) -> None:
    """Some OpenRouter models refuse `reasoning: {enabled: false}` with "Reasoning
    is mandatory". The call is retried once at the lowest effort instead of
    failing, and that model is asked that way from then on."""
    agent = isolated_agent(tmp)
    agent.base_url = "https://openrouter.ai/api/v1"
    agent.model = agent.llm_fallback_model = agent.llm_judge_model = "z-ai/glm-5.3-flash"
    sent: list = []

    class _Resp:
        def __init__(self, status: int, text: str = "") -> None:
            self.status_code, self.text = status, text

        def raise_for_status(self) -> None:
            if self.status_code >= 400:
                raise RuntimeError(f"{self.status_code} bad request")

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}

    class _OpenRouter:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            sent.append(json.get("reasoning"))
            if json.get("reasoning") == {"enabled": False}:
                return _Resp(400, '{"error": {"message": "Reasoning is mandatory for '
                                  'this endpoint and cannot be disabled."}}')
            return _Resp(200)

    agent._http = lambda **kw: _OpenRouter()

    async def gate() -> str:
        return await agent._call_llm(
            "sys", [{"role": "user", "content": "hi"}], model="z-ai/glm-5.3-flash",
            max_tokens=200, enable_search=False, disable_thinking=True)

    check("the gate answers on a model that must reason", await gate() == "ok")
    check("...after one retry at the lowest effort",
          sent == [{"enabled": False}, {"effort": "minimal"}], repr(sent))
    sent.clear()
    check("the next call asks that way the first time", await gate() == "ok")
    check("...with no 400 at all", sent == [{"effort": "minimal"}], repr(sent))
    payload = {"model": "m", "reasoning": {"effort": "minimal"}}
    check("only a switched-off `reasoning` is rewritten",
          adapt_rejected_payload(payload, "Reasoning is mandatory") == ""
          and payload["reasoning"] == {"effort": "minimal"}, repr(payload))


async def test_an_exhausted_balance_is_fatal_and_said_once(tmp: Path, caplog) -> None:
    """A 402 is the account, not the network: no retries, no failover to a
    model on the same account, and one operator line naming the host and the
    settings that fix it."""
    import logging

    import httpx

    agent = _two_model_agent(tmp)
    agent.api_max_retries = 2
    agent.base_url = "https://api.deepseek.com"
    posts: list = []

    class _Pay:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            posts.append(json["model"])
            request = httpx.Request("POST", url)
            return httpx.Response(402, request=request,
                                  json={"error": {"message": "Insufficient Balance"}})

    agent._http = lambda **kw: _Pay()
    check("402 classifies as fatal", agent._classify_api_error(httpx.HTTPStatusError(
        "402", request=httpx.Request("POST", "https://x"),
        response=httpx.Response(402))) == "fatal_auth")
    check("an exhausted OpenAI quota (a 429) is fatal too",
          agent._classify_api_error(httpx.HTTPStatusError(
              "429", request=httpx.Request("POST", "https://x"),
              response=httpx.Response(429, json={"error": {
                  "type": "insufficient_quota",
                  "message": "You exceeded your current quota"}}))) == "fatal_auth")
    for limit, kind in ((5, "rate_limit"), (0, "fatal_auth")):
        # The same words from Gemini's free tier are a pace to wait out,
        # except for a model it gives no free quota at all.
        check(f"Gemini's free tier at limit {limit} is {kind}",
              agent._classify_api_error(httpx.HTTPStatusError(
                  "429", request=httpx.Request("POST", "https://x"),
                  response=httpx.Response(429, json=[{"error": {
                      "code": 429, "status": "RESOURCE_EXHAUSTED",
                      "message": "You exceeded your current quota, please check your plan. "
                                 "* Quota exceeded for metric: generate_content_free_tier_requests, "
                                 f"limit: {limit}, model: m Please retry in 33.1s."}}]))) == kind)
    with caplog.at_level(logging.ERROR, logger="agent"):
        for _ in range(2):
            try:
                await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                      model="primary", max_tokens=10,
                                      enable_search=False)
            except Exception:
                pass
    check("no retry and no failover on a 402", posts == ["primary", "primary"],
          repr(posts))
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    check("one operator line, naming the host and the settings",
          len(lines) == 1 and "api.deepseek.com" in lines[0]
          and "balance or quota" in lines[0] and "LLM_API_KEY" in lines[0]
          and "LLM_BASE_URL" in lines[0], repr(lines))


async def test_a_separate_fallback_endpoint_is_probed_at_startup(tmp: Path) -> None:
    """It exists for the primary's outage, so a typo in its URL or key would
    otherwise surface during that outage and not before."""
    agent = _two_model_agent(tmp)
    agent.base_url = "https://primary.example"
    seen: list = []
    agent._http = lambda **kw: _EndpointSpy(seen)

    await agent.probe_models()
    check("probe: one endpoint, one probe",
          [m for _u, _k, m in seen] == ["primary"], repr(seen))
    agent.llm_fallback_base_url = "https://fallback.example"
    seen.clear()
    await agent.probe_models()
    check("probe: a fallback on its own endpoint is probed there too",
          [(u, m) for u, _k, m in seen]
          == [("https://primary.example/v1/chat/completions", "primary"),
              ("https://fallback.example/v1/chat/completions", "fallback")],
          repr(seen))


async def test_one_refused_request_does_not_take_a_model_out(tmp: Path) -> None:
    """A provider's 400 for one message (a content filter, say) is about that
    message. The next call still starts on the model it asked for; and when a
    model is skipped while it cools down and the fallback then fails, the
    skipped model gets its one try."""
    agent = _two_model_agent(tmp)
    posts: list = []
    refuse = {"primary"}

    class _Resp:
        def __init__(self, model: str) -> None:
            self._model = model

        def raise_for_status(self) -> None:
            if self._model in refuse:
                raise RuntimeError("400 bad request (status 400)")
            if self._model in throttled:
                raise RuntimeError("429 too many requests (status 429)")

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}

    class _Http:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            posts.append(json["model"])
            return _Resp(json["model"])

    throttled: set = set()
    agent._http = lambda **kw: _Http()
    ask = dict(model="primary", max_tokens=100, enable_search=False)
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}], **ask)
    check("a refused request is answered by the fallback", posts == ["primary", "fallback"], repr(posts))
    refuse.clear()
    posts.clear()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}], **ask)
    check("and the next call asks the same model again", posts == ["primary"], repr(posts))

    throttled.add("primary")
    posts.clear()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}], **ask)
    throttled.clear()
    throttled.add("fallback")
    posts.clear()
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}], **ask)
    check("a skipped model still gets a try when the fallback fails",
          posts == ["fallback", "primary"], repr(posts))


# ---- the three single retries ------------------------------------------------

class _Scripted:
    """Fake `agent._http`: each POST takes the next scripted answer, either a
    response body or an exception to raise; `payloads` keeps what was sent."""

    def __init__(self, *answers) -> None:
        self.answers, self.payloads = list(answers), []

    def __call__(self, **kw):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        self.payloads.append(json)
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return httpx.Response(200, request=httpx.Request("POST", url), json=answer)


def _answer(content: str, finish: str = "stop", *, tokens: int,
            reasoning: str = "") -> dict:
    return {"choices": [{"message": {"content": content,
                                     "reasoning_content": reasoning},
                         "finish_reason": finish}],
            "usage": {"prompt_tokens": tokens}}


async def _ask(agent: Agent, caplog, *answers, **call) -> tuple:
    """(text, payloads, log lines) of one `_call_llm` against `answers`."""
    import logging

    http = _Scripted(*answers)
    agent._http = http
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="agent"):
        out = await agent._call_llm(
            "sys", [{"role": "user", "content": "hi"}],
            **{"model": "m", "max_tokens": 100, "enable_search": False, **call})
    return out, http.payloads, [r.getMessage() for r in caplog.records]


def _has(lines: list, *parts: str) -> bool:
    return any(all(part in line for part in parts) for line in lines)


async def test_the_larger_budget_retry_in_every_outcome(tmp: Path, caplog) -> None:
    agent = isolated_agent(tmp)
    cut_off = _answer("", "length", tokens=11)

    out, sent, lines = await _ask(agent, caplog, cut_off,
                                  _answer('{"reply":"whole"}', tokens=22))
    check("budget: the retry's answer is returned", out == '{"reply":"whole"}', out)
    check("budget: asked again at four times the cap",
          [p["max_tokens"] for p in sent] == [100, 400], repr(sent))
    check("budget: the usage line is the retry's", _has(lines, "cache:", "in=22"),
          repr(lines))

    out, sent, lines = await _ask(agent, caplog, cut_off, httpx.ReadTimeout("slow"))
    check("budget, retry raised: blank, and nothing asked a third time",
          out == "" and len(sent) == 2, repr((out, len(sent))))
    check("budget, retry raised: the failure is named",
          _has(lines, "retry at a larger budget failed: ReadTimeout: slow"),
          repr(lines))
    check("budget, retry raised: and the dead end said plainly",
          _has(lines, "still empty at max_tokens=400"), repr(lines))
    check("budget, retry raised: the usage line stays the first answer's",
          _has(lines, "cache:", "in=11"), repr(lines))

    out, sent, lines = await _ask(agent, caplog, cut_off,
                                  _answer("", "length", tokens=22))
    check("budget, still cut off: blank, said plainly, one retry only",
          out == "" and len(sent) == 2
          and _has(lines, "still empty at max_tokens=400"), repr(lines))

    malformed = {"choices": "oops", "usage": {"prompt_tokens": 33}}
    out, sent, lines = await _ask(agent, caplog, cut_off, malformed)
    check("budget, unreadable retry: blank and named",
          out == "" and _has(lines, "retry at a larger budget failed: AttributeError"),
          repr(lines))
    check("budget, unreadable retry: its usage is still the one reported",
          _has(lines, "cache:", "in=33"), repr(lines))


async def test_the_thinking_off_retry_in_every_outcome(tmp: Path, caplog) -> None:
    agent = isolated_agent(tmp, base_url="https://api.deepseek.com")
    all_thought = _answer("", tokens=11, reasoning="the whole answer, in here")

    out, sent, lines = await _ask(agent, caplog, all_thought,
                                  _answer('{"reply":"said"}', tokens=22))
    check("thinking: the retry's answer is returned", out == '{"reply":"said"}', out)
    check("thinking: only the retry switches it off",
          ["thinking" in p for p in sent] == [False, True], repr(sent))
    check("thinking: the usage line is the retry's", _has(lines, "cache:", "in=22"),
          repr(lines))

    out, sent, lines = await _ask(agent, caplog, all_thought, httpx.ReadTimeout("slow"))
    check("thinking, retry raised: blank after one retry",
          out == "" and len(sent) == 2, repr((out, len(sent))))
    check("thinking, retry raised: the failure is named",
          _has(lines, "retry with thinking disabled failed: ReadTimeout: slow"),
          repr(lines))
    check("thinking, retry raised: and the empty answer reported",
          _has(lines, "LLM returned empty text; finish_reason=stop"), repr(lines))
    check("thinking, retry raised: the usage line stays the first answer's",
          _has(lines, "cache:", "in=11"), repr(lines))

    out, sent, lines = await _ask(agent, caplog, all_thought,
                                  _answer("", "length", tokens=22))
    check("thinking, retry blank: reported with the retry's finish reason",
          out == "" and _has(lines, "LLM returned empty text; finish_reason=length"),
          repr(lines))


async def test_the_plain_text_retry_in_every_outcome(tmp: Path, caplog) -> None:
    agent = isolated_agent(tmp)
    reply_call = {"json_object": True, "plain_text_fallback": True}
    blank = _answer("", tokens=11)

    out, sent, lines = await _ask(agent, caplog, blank,
                                  _answer("just words", tokens=22), **reply_call)
    check("plain: the prose is wrapped as the protocol object",
          TextProcessing._parse_model_output(out)[0] == "just words", out)
    check("plain: only the retry drops response_format",
          ["response_format" in p for p in sent] == [True, False], repr(sent))
    check("plain: recovery and the retry's usage are logged",
          _has(lines, "plain-text retry recovered 10 chars")
          and _has(lines, "cache:", "in=22"), repr(lines))

    out, sent, lines = await _ask(agent, caplog, blank, httpx.ReadTimeout("slow"),
                                  **reply_call)
    check("plain, retry raised: blank after one retry",
          out == "" and len(sent) == 2, repr((out, len(sent))))
    check("plain, retry raised: the failure is named",
          _has(lines, "plain-text retry failed: ReadTimeout: slow"), repr(lines))
    check("plain, retry raised: the usage line stays the first answer's",
          _has(lines, "cache:", "in=11"), repr(lines))

    out, sent, lines = await _ask(agent, caplog, blank, _answer("", tokens=22),
                                  **reply_call)
    check("plain, retry blank: blank, with the retry's usage",
          out == "" and _has(lines, "cache:", "in=22")
          and not _has(lines, "recovered"), repr(lines))

    # The rungs chain: a cut-off answer is retried larger, then as plain text.
    out, sent, lines = await _ask(
        agent, caplog, _answer("", "length", tokens=11),
        _answer("", "length", tokens=22), _answer("words", tokens=33), **reply_call)
    check("chained: larger budget first, plain text last",
          [(p["max_tokens"], "response_format" in p) for p in sent]
          == [(100, True), (400, True), (100, False)], repr(sent))
    check("chained: the last rung's prose is the reply",
          TextProcessing._parse_model_output(out)[0] == "words"
          and _has(lines, "cache:", "in=33"), repr((out, lines)))


# ---- one switch for hidden reasoning -----------------------------------------

def _noise_png() -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.effect_noise((64, 64), 64).convert("RGB").save(buf, "PNG")
    return buf.getvalue()


async def test_the_short_calls_turn_thinking_off_the_way_a_reply_does(
        tmp: Path, monkeypatch) -> None:
    """Self-eval, the vision calls and the doctor's probes went through an
    older switch keyed on the model's name. On a host that takes `thinking`
    (DeepSeek, Zhipu, Moonshot, Ark) it left hidden reasoning on, so every
    self-eval call paid for reasoning nobody reads."""
    from persona_agent import health

    agent = isolated_agent(tmp, base_url="https://api.deepseek.com")
    agent.model = agent.llm_fallback_model = agent.eval_model = "chat-model"
    agent.examples_seed_file = tmp / "examples.seed.jsonl"
    agent.examples_file = tmp / "examples.jsonl"
    verdict = _answer('{"score": 3, "reason": "fine", "tacky": false}', tokens=1)
    http = _Scripted(verdict, verdict, verdict)
    agent._http = http

    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model=agent.model, max_tokens=50, enable_search=False,
                          disable_thinking=True)
    switch = http.payloads[-1].get("thinking")
    check("a reply turns thinking off", switch == {"type": "disabled"}, repr(switch))

    await agent._evaluate_reply("g", "called", "question", "a reply", None, "chat",
                                ["Alice: question"])
    check("self-eval carries the same switch",
          len(http.payloads) == 2 and http.payloads[-1].get("thinking") == switch,
          repr(http.payloads[-1].get("thinking")))

    agent.vision_model, agent.vision_api_key = "vision-model", "vision-key"
    agent.vision_base_url = "https://open.bigmodel.cn/api/paas/v4"
    await agent._judge_sticker_aesthetic(_noise_png())
    check("a vision call carries it",
          len(http.payloads) == 3 and http.payloads[-1].get("thinking") == switch,
          repr(http.payloads[-1].get("thinking")))

    probes: list = []

    def fake_post(url, payload, headers, timeout=30):
        probes.append(payload)
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(health, "_post_json", fake_post)
    for name, value in (
            ("LLM_API_KEY", "k"), ("LLM_BASE_URL", "https://api.deepseek.com"),
            ("LLM_MODEL", "chat-model"), ("LLM_FALLBACK_MODEL", ""),
            ("EVAL_MODEL", "chat-model"), ("VISION_MODEL", "vision-model"),
            ("VISION_API_KEY", "vision-key"), ("EVAL_ENABLED", "true"),
            ("VISION_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")):
        monkeypatch.setenv(name, value)
    health.check_eval()
    health.check_vision()
    check("the eval and vision probes carry it",
          [p.get("thinking") for p in probes] == [switch, switch], repr(probes)[:300])


async def test_self_eval_learns_an_unknown_endpoint_like_any_reply_call(
        tmp: Path) -> None:
    agent = make_agent(tmp, "https://proxy.example/v1")
    agent.eval_model = "m"
    agent.examples_seed_file = tmp / "examples.seed.jsonl"
    agent.examples_file = tmp / "examples.jsonl"
    http = _Endpoint(lambda p: (400, "property 'thinking' is unsupported")
                     if "thinking" in p else (200, ""))
    agent._http = http

    async def evaluate() -> None:
        await agent._evaluate_reply("g", "called", "question", "a reply", None,
                                    "chat", ["Alice: question"])

    await evaluate()
    check("self-eval asks an unknown endpoint, and resends without on a refusal",
          http.sent == [("m", True), ("m", False)], repr(http.sent))
    http.sent.clear()
    await evaluate()
    await _gate(agent)
    check("the answer is remembered, for self-eval and for the gate alike",
          http.sent == [("m", False), ("m", False)], repr(http.sent))


def test_a_call_that_cannot_ask_goes_by_what_is_known_of_the_endpoint() -> None:
    """The doctor's probes run once and keep no memory, so they cannot learn
    from a refusal: they send `thinking` only where it is known to be taken,
    and an unknown endpoint is left alone."""
    from persona_agent.llm import known_to_take_thinking, thinking_off

    def switched(model: str, url: str) -> dict:
        payload = {"model": model, "temperature": 0.3}
        return thinking_off(payload, url, known_to_take_thinking(url, model),
                            k2_temperature=True)

    check("a host that takes it gets it, for any model",
          switched("vision-model", "https://open.bigmodel.cn/api/paas/v4")
          == {"model": "vision-model", "temperature": 0.3,
              "thinking": {"type": "disabled"}})
    check("an unknown host is not asked",
          switched("vision-model", "https://vision.example/v1")
          == {"model": "vision-model", "temperature": 0.3})
    check("a K2 model on its own host: thinking off at its one temperature",
          switched("kimi-k2.6", "https://api.moonshot.cn/v1")
          == {"model": "kimi-k2.6", "temperature": 0.6,
              "thinking": {"type": "disabled"}})
    check("a K2 model takes it wherever it is served, at its one temperature",
          switched("kimi-k2.6", "https://gateway.example/v1")
          == {"model": "kimi-k2.6", "temperature": 0.6,
              "thinking": {"type": "disabled"}})
    # OpenRouter ignores `thinking` rather than refusing it: a reasoning
    # vision model there spent its whole budget thinking and captioned nothing.
    check("OpenRouter gets its own switch, for any model",
          switched("qwen/qwen3.7-flash", "https://openrouter.ai/api/v1")
          == {"model": "qwen/qwen3.7-flash", "temperature": 0.3,
              "reasoning": {"enabled": False}})
    check("...and the endpoint wins over a K2 model's name",
          switched("moonshotai/kimi-k2", "https://openrouter.ai/api/v1")
          == {"model": "moonshotai/kimi-k2", "temperature": 0.3,
              "reasoning": {"enabled": False}})
    check("a host that refuses `thinking` is not sent it, K2 or not",
          switched("moonshotai/kimi-k2-instruct", "https://api.groq.com/openai/v1")
          == {"model": "moonshotai/kimi-k2-instruct", "temperature": 0.3})


def test_k2s_one_temperature_is_given_only_to_a_caller_that_asks() -> None:
    """One function holds the rule. `textproc.apply_k2_quirks`, the older
    switch, had no caller left but its own tests and would have drifted."""
    from persona_agent import textproc
    from persona_agent.llm import thinking_off

    check("the older switch is gone", not hasattr(textproc, "apply_k2_quirks"))
    moonshot = "https://api.moonshot.cn/v1/chat/completions"
    off = {"type": "disabled"}
    check("unasked, a K2 call keeps the temperature it set",
          thinking_off({"model": "kimi-k2.6", "temperature": 0.3}, moonshot, True)
          == {"model": "kimi-k2.6", "temperature": 0.3, "thinking": off})
    check("asked, a call that set none is given it too",
          thinking_off({"model": "kimi-k2.6"}, moonshot, True, k2_temperature=True)
          == {"model": "kimi-k2.6", "temperature": 0.6, "thinking": off})
    check("it goes with the switch: K2 left thinking keeps its temperature",
          thinking_off({"model": "kimi-k2.6", "temperature": 0.3}, moonshot, False,
                       k2_temperature=True)
          == {"model": "kimi-k2.6", "temperature": 0.3})
    check("another model's temperature is its own",
          thinking_off({"model": "chat-model", "temperature": 0}, moonshot, True,
                       k2_temperature=True)["temperature"] == 0)


async def test_the_gate_keeps_its_temperature_on_a_k2_model(tmp: Path) -> None:
    """With thinking off K2 is given one temperature by self-eval, vision and
    the doctor's probes (tests/test_deployment.py). Moving them onto the
    replies' switch gave it to every caller, so the gate's 0.3, chosen to keep
    the decision to speak steady, went out as 0.6."""
    from types import SimpleNamespace

    off = {"type": "disabled"}
    verdict = _answer('{"reply": "ok", "score": 3, "reason": "fine", '
                      '"tacky": false}', tokens=1)

    def k2_agent(name: str, base_url: str, model: str) -> tuple:
        agent = isolated_agent(tmp / name, base_url=base_url)
        agent.model = agent.llm_fallback_model = agent.llm_judge_model = model
        agent.eval_model = model
        agent.examples_seed_file = tmp / name / "examples.seed.jsonl"
        http = _Scripted(*[verdict] * 4)
        agent._http = http
        return agent, http

    async def evaluate(agent: Agent) -> None:
        await agent._evaluate_reply("g", "called", "question", "a reply", None,
                                    "chat", ["Alice: question"])

    moonshot = "https://api.moonshot.cn/v1"
    agent, http = k2_agent("moonshot", moonshot, "kimi-k2.6")
    await agent._gate(SimpleNamespace(gate_system="sys", user="hi"))
    p = http.payloads[-1]
    check("the gate: thinking off, at the temperature it chose",
          len(http.payloads) == 1 and p.get("thinking") == off
          and p["temperature"] == 0.3, repr(p))
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                          model="kimi-k2.6", max_tokens=50, enable_search=False,
                          disable_thinking=True)
    p = http.payloads[-1]
    check("a thinking-off call that sets no temperature is not given one",
          p.get("thinking") == off and "temperature" not in p, repr(p))

    await evaluate(agent)
    p = http.payloads[-1]
    check("self-eval: thinking off at K2's temperature",
          len(http.payloads) == 3 and p.get("thinking") == off
          and p["temperature"] == 0.6, repr(p))
    agent.vision_model, agent.vision_api_key = "kimi-k2.6", "vision-key"
    agent.vision_base_url = moonshot
    await agent._judge_sticker_aesthetic(_noise_png())
    p = http.payloads[-1]
    check("a vision call: thinking off at K2's temperature",
          len(http.payloads) == 4 and p.get("thinking") == off
          and p["temperature"] == 0.6, repr(p))

    openrouter = "https://openrouter.ai/api/v1"
    agent, http = k2_agent("openrouter", openrouter, "moonshotai/kimi-k2")
    await evaluate(agent)
    agent.vision_model, agent.vision_api_key = "moonshotai/kimi-k2", "vision-key"
    agent.vision_base_url = openrouter
    await agent._judge_sticker_aesthetic(_noise_png())
    check("on OpenRouter both get its switch and keep their own temperature",
          [(p.get("reasoning"), "thinking" in p, p["temperature"])
           for p in http.payloads] == [({"enabled": False}, False, 0)] * 2,
          repr(http.payloads)[:400])


class _ByModel:
    """Fake `agent._http`: each model answers with its own scripted callable,
    which returns a JSON body or raises."""

    def __init__(self, **answers) -> None:
        self.answers, self.models = answers, []

    def __call__(self, **kw):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        self.models.append(json["model"])
        body = self.answers[json["model"]](json)
        return httpx.Response(200, request=httpx.Request("POST", url), json=body)


def _ok(text: str, **usage):
    return lambda payload: {"choices": [{"message": {"content": text}, "finish_reason": "stop"}],
                            **({"usage": usage} if usage else {})}


async def test_an_error_inside_a_200_goes_to_the_fallback(tmp: Path, caplog) -> None:
    """OpenRouter reports an upstream outage as a 200 whose body is an error:
    read as a blank answer, the turn went silent and the backup was never asked."""
    import logging

    agent = _two_model_agent(tmp)
    http = _ByModel(primary=lambda p: {"error": {"code": 502, "message": "upstream is down"}},
                    fallback=_ok("from the backup"))
    agent._http = http
    with caplog.at_level(logging.INFO, logger="agent"):
        out = await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                                    model="primary", max_tokens=50, enable_search=False)
    lines = [r.getMessage() for r in caplog.records]
    check("an error body is answered by the fallback",
          out == "from the backup" and http.models == ["primary", "fallback"],
          repr((out, http.models)))
    check("the log names the provider's message", _has(lines, "upstream is down"), repr(lines))

    billing = _two_model_agent(tmp / "b")
    billing.base_url = "https://openrouter.ai/api/v1"
    http = _ByModel(primary=lambda p: {"error": {"code": 402, "message": "Insufficient credits"}},
                    fallback=_ok("never"))
    billing._http = http
    caplog.clear()
    with caplog.at_level(logging.ERROR, logger="agent"):
        try:
            await billing._call_llm("sys", [{"role": "user", "content": "hi"}],
                                    model="primary", max_tokens=50, enable_search=False)
        except Exception:
            pass
    lines = [r.getMessage() for r in caplog.records]
    check("a 402 inside a 200 is the account: no failover, one billing line",
          http.models == ["primary"] and _has(lines, "balance or quota"),
          repr((http.models, lines)))


async def test_a_content_filter_finish_is_named(tmp: Path, caplog) -> None:
    agent = isolated_agent(tmp)
    out, _sent, lines = await _ask(agent, caplog, _answer("", "content_filter", tokens=5))
    check("a filtered answer stays blank", out == "", repr(out))
    check("the log names the content filter", _has(lines, "content filter"), repr(lines))


async def test_a_hanging_main_model_hands_the_turn_to_the_backup(tmp: Path) -> None:
    """A timeout used to be retried with backoff on the same model, and the
    turn budget ran out before the backup was reached."""
    agent = _two_model_agent(tmp)
    agent.api_max_retries = 2
    agent.llm_timeout_s = 0.4

    def hang(payload):
        raise httpx.ReadTimeout("read timed out")

    http = _ByModel(primary=hang, fallback=_ok("from the backup"))
    agent._http = http
    started = time.monotonic()
    out = await agent._within_turn_budget(agent._call_llm(
        "sys", [{"role": "user", "content": "hi"}], model="primary", max_tokens=50,
        enable_search=False))
    check("the backup answers within the turn",
          out == "from the backup" and http.models == ["primary", "fallback"],
          repr((out, http.models)))
    check("no backoff on the hanging model", time.monotonic() - started < 0.5)

    solo = isolated_agent(tmp / "solo")
    solo.model = solo.llm_fallback_model = "primary"
    solo.api_max_retries = 1
    http = _ByModel(primary=hang)
    solo._http = http
    try:
        await solo._call_llm("sys", [{"role": "user", "content": "hi"}], model="primary",
                             max_tokens=50, enable_search=False)
    except httpx.TimeoutException:
        pass
    check("without a backup a timeout keeps today's retry",
          http.models == ["primary", "primary"], repr(http.models))


async def test_each_answers_usage_is_counted_per_model_and_day(tmp: Path) -> None:
    """Nothing showed what the character spends; the account is the user's."""
    from persona_agent import usage

    agent = _two_model_agent(tmp)
    http = _ByModel(
        primary=_ok("a", prompt_tokens=100, completion_tokens=20,
                    prompt_tokens_details={"cached_tokens": 60}, cost=0.002),
        fallback=_ok("b"))
    agent._http = http
    for model in ("primary", "primary", "fallback"):
        await agent._call_llm("sys", [{"role": "user", "content": "hi"}], model=model,
                              max_tokens=50, enable_search=False)
    path = tmp / usage.USAGE_FILE
    pending = agent.__dict__["_usage_book"]._pending
    if pending is not None:
        pending.result()    # written on a worker thread
    check("the first count is written beside the memory file at once",
          usage.load(path)[usage.day_of(time.time())]["primary"]["calls"] == 1)
    # The rest wait for the minute; the next write carries them.
    agent.__dict__["_usage_book"].flush(time.time())
    today = usage.load(path)[usage.day_of(time.time())]
    check("two answers with usage are summed for their model", today["primary"] == {
        "calls": 2, "prompt_tokens": 200, "completion_tokens": 40, "cached_tokens": 120,
        "cost": 0.004, "costed": 2, "purposes": {"other": 2}}, repr(today["primary"]))
    check("an answer without usage is a call with no tokens", today["fallback"] == {
        "calls": 1, "prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0,
        "purposes": {"other": 1}}, repr(today["fallback"]))
    shown = usage.read_summary(path)
    check("the summary adds today's models up",
          shown["today"]["calls"] == 3 and shown["today"]["tokens"] == 240
          and abs(shown["today"]["cost"] - 0.004) < 1e-9 and shown["week"]["calls"] == 3,
          repr(shown))


async def test_each_request_is_counted_under_what_it_was_for(tmp: Path) -> None:
    """Ten messages showed as 21 requests with no way to tell why."""
    from persona_agent import llm, usage

    agent = _two_model_agent(tmp)
    agent._http = _ByModel(primary=_ok("a"), fallback=_ok("b"))
    for label in ("reply", "reply", "gate", "made-up"):
        with llm.purpose(label):
            await agent._call_llm("sys", [{"role": "user", "content": "hi"}], model="primary",
                                  max_tokens=50, enable_search=False)
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}], model="fallback",
                          max_tokens=50, enable_search=False)
    book = agent.__dict__["_usage_book"]
    book.flush(time.time())
    shown = usage.read_summary(tmp / usage.USAGE_FILE)
    check("today's requests are split by purpose, unknown and unlabeled as other",
          shown["todayPurposes"] == {"reply": 2, "gate": 1, "other": 2}, repr(shown))


async def test_the_gate_and_the_start_up_check_name_their_purpose(tmp: Path) -> None:
    import types

    from persona_agent import llm

    agent = _two_model_agent(tmp)
    seen = []

    async def fake_llm(*_a, **_kw):
        seen.append(llm._call_purpose.get())
        return '{"reply": "[PASS]"}'

    agent._call_llm = fake_llm
    await agent._gate(types.SimpleNamespace(gate_system="s", user="u"))

    async def fake_post(*_a, **_kw):
        seen.append(llm._call_purpose.get())
        raise httpx.ConnectError("down")

    agent._post_chat = fake_post
    agent.embedding_model = ""
    await agent.probe_models()
    check("the gate counts as gate and the probe as the check",
          seen[0] == "gate" and set(seen[1:]) == {"check"}, repr(seen))
    check("outside any call the purpose is other", llm._call_purpose.get() == "other")
    check("a failed start-up probe marks the model unreachable",
          agent.__dict__.get("model_unreachable") is True)
    del agent._post_chat, agent._call_llm
    agent._http = _ByModel(primary=_ok("a"), fallback=_ok("b"))
    await agent._call_llm("sys", [{"role": "user", "content": "hi"}], model="primary",
                          max_tokens=50, enable_search=False)
    check("an answer from the model clears it", agent.__dict__.get("model_unreachable") is False)


def test_a_usage_file_from_before_purposes_still_loads(tmp: Path) -> None:
    import json

    from persona_agent import usage

    now = time.time()
    path = tmp / usage.USAGE_FILE
    path.write_text(json.dumps({"days": {usage.day_of(now): {"m": {"calls": 4, "prompt_tokens": 9}}}}),
                    encoding="utf-8")
    book = usage.UsageBook(path)
    book.add("m", {}, now, "reply")
    shown = usage.summary(book.days, now)
    check("old calls count as other beside the new split",
          shown["today"]["calls"] == 5 and shown["todayPurposes"] == {"reply": 1, "other": 4},
          repr(shown))


def test_the_tally_is_written_at_most_every_five_seconds(tmp: Path) -> None:
    from persona_agent import usage

    book = usage.UsageBook(tmp / usage.USAGE_FILE)
    book.add("m", {"prompt_tokens": 5}, 1000.0)
    check("the first count may be written at once", book.due(1000.0) == 0)
    book.flush(1000.0)
    book.add("m", {"prompt_tokens": 5}, 1001.0)
    check("a later one waits for the rest of the five seconds", book.due(1001.0) == 4.0)
    book.flush(1005.0)
    again = usage.UsageBook(tmp / usage.USAGE_FILE)
    check("a restart goes on from the file",
          again.days[usage.day_of(1000.0)]["m"]["calls"] == 2, repr(again.days))
    (tmp / "broken.json").write_text("{not json", encoding="utf-8")
    check("a damaged file reads as empty", usage.load(tmp / "broken.json") == {})
    old = usage.UsageBook(tmp / "old.json")
    for back in range(12):
        old.add("m", {}, 1_000_000.0 + 86400 * back)
    old.flush(2_000_000.0)
    check("only the last eight days are kept", len(usage.load(tmp / "old.json")) == 8)


def test_the_busy_warning_names_no_switch_without_a_backup(caplog) -> None:
    import logging
    from collections import deque

    with tempfile.TemporaryDirectory() as d:
        a = isolated_agent(Path(d))
        a.model = a.llm_fallback_model = "solo"
        a.llm_rate_window_s, a.llm_rate_threshold, a.llm_fallback_duration_s = 60, 5, 300
        a.model_calls = deque([time.time()] * 6)
        with caplog.at_level(logging.WARNING, logger="agent"):
            picked = [a._pick_group_model("followup") for _ in range(3)]
        lines = [r.getMessage() for r in caplog.records]
        check("the same model is used", picked == ["solo"] * 3, repr(picked))
        check("one warning that names no switch and says what to set",
              len(lines) == 1 and "fall back to" not in lines[0]
              and "LLM_FALLBACK_MODEL" in lines[0], repr(lines))


# ---------------------------------------------------------------------------
# The network path, and what a failed call tells its caller
# ---------------------------------------------------------------------------

class _Raw:
    """Fake `agent._http`: every POST gets one answer as raw text, fixed or
    chosen by the payload; `asked` keeps how each client was asked for and
    `models` which model each POST named."""

    def __init__(self, status: int, text) -> None:
        self.status, self.text = status, text
        self.asked, self.models = [], []

    def __call__(self, **kw):
        self.asked.append(kw)
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        self.models.append(json["model"])
        text = self.text(json) if callable(self.text) else self.text
        return httpx.Response(self.status, text=text,
                              request=httpx.Request("POST", url, headers=headers))


_OK_BODY = '{"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}'


async def _failure(agent: Agent, model: str = "m") -> BaseException | None:
    try:
        await agent._call_llm("sys", [{"role": "user", "content": "hi"}],
                              model=model, max_tokens=50, enable_search=False)
    except Exception as error:
        return error
    return None


def test_a_socks_proxy_in_the_environment_still_builds_a_client(tmp: Path, monkeypatch) -> None:
    """The line a proxy app gives its user to paste sets ALL_PROXY to a SOCKS
    address. Without the `socks` extra httpx raised an ImportError at its
    first client, so setup and the doctor (urllib) passed and every chat
    failed. Skipped where the environment predates the extra."""
    import pytest

    pytest.importorskip("socksio")
    for name in ("ALL_PROXY", "all_proxy"):
        monkeypatch.setenv(name, "socks5://127.0.0.1:1")
    agent = isolated_agent(tmp)
    check("a client is built", agent._http(timeout=1) is not None)


def test_the_package_asks_for_httpx_with_socks() -> None:
    import re

    text = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    block = re.search(r"^dependencies = \[(.*?)^\]", text, re.MULTILINE | re.DOTALL).group(1)
    lines = [ln for ln in re.findall(r'^\s*"([^"]+)",', block, re.MULTILINE)
             if ln.startswith("httpx")]
    check("httpx is installed with its socks extra", lines == ["httpx[socks]>=0.27,<1"], repr(lines))


async def test_a_model_on_this_computer_is_asked_without_the_proxy(tmp: Path) -> None:
    """httpx has no localhost bypass, and on macOS and Windows it reads the
    system's proxy too: Ollama behind a proxy app answered setup and the
    doctor, which go direct, and then failed every chat."""
    from persona_agent.endpoints import is_loopback

    for n, (base, direct) in enumerate((
            ("http://localhost:11434/v1", True), ("http://127.0.0.1:1234", True),
            ("http://[::1]:8080/v1", True), ("http://ollama.localhost:11434", True),
            ("https://openrouter.ai/api/v1", False),
            ("https://localhost.example/v1", False), ("http://192.168.1.20:11434", False))):
        check(f"{base} is on this computer: {direct}", is_loopback(base) is direct)
        agent = make_agent(tmp / str(n), base)
        http = _Raw(200, _OK_BODY)
        agent._http = http
        check(f"{base} answers", await _gate(agent) == "ok")
        trusted = [kw.get("trust_env", True) for kw in http.asked]
        check(f"{base}: the environment's proxy is {'left out' if direct else 'kept'}",
              trusted == [not direct], repr(http.asked))
    check("no address is not this computer", not is_loopback("") and not is_loopback("localhost"))


async def test_a_local_embedding_model_is_asked_without_the_proxy(tmp: Path) -> None:
    body = '{"data": [{"index": 0, "embedding": [1.0, 0.0]}]}'
    for n, (base, direct) in enumerate((("http://localhost:11434/v1", True),
                                        ("https://embed.example/v1", False))):
        agent = isolated_agent(tmp / str(n), embedding_model="e", embedding_base_url=base)
        http = _Raw(200, body)
        agent._http = http
        vectors = await agent._embed(["hi"], 5.0)
        check(f"{base} answers", len(vectors) == 1)
        check(f"{base}: asked {'directly' if direct else 'as any host'}",
              [kw.get("trust_env", True) for kw in http.asked] == [not direct], repr(http.asked))


async def test_a_model_on_this_computer_over_https_keeps_the_certificate_settings(
        tmp: Path) -> None:
    """httpx reads SSL_CERT_FILE only with `trust_env`: a gateway at
    https://localhost with a certificate of its own stopped answering."""
    base = "https://localhost:8443/v1"
    agent = make_agent(tmp / "chat", base)
    agent._http = chat_http = _Raw(200, _OK_BODY)
    check("the chat model answers", await _gate(agent) == "ok")
    other = isolated_agent(tmp / "embed", embedding_model="e", embedding_base_url=base)
    other._http = embed_http = _Raw(200, '{"data": [{"index": 0, "embedding": [1.0, 0.0]}]}')
    check("the embedding model answers", len(await other._embed(["hi"], 5.0)) == 1)
    asked = chat_http.asked + embed_http.asked
    check("the environment is read for both",
          [kw.get("trust_env", True) for kw in asked] == [True, True], repr(asked))


async def test_a_wrong_gemini_key_is_said_to_be_the_key(tmp: Path, caplog) -> None:
    """Its 400 is a one-item list, and longer than the start of a body kept
    for the log: it read as a bad request, and no line named LLM_API_KEY."""
    import json
    import logging

    error = {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.",
                       "status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID",
                                                                  "metadata": {"x": "y" * 600}}]}}
    for n, body in enumerate(([error], error)):
        agent = make_agent(tmp / str(n), "https://generativelanguage.googleapis.com/v1beta/openai")
        agent._http = http = _Raw(400, json.dumps(body))
        caplog.clear()
        with caplog.at_level(logging.ERROR, logger="agent"):
            failed = await _failure(agent)
        check("it is the key", Agent._classify_api_error(failed) == "fatal_auth", repr(failed))
        check("asked once", len(http.models) == 1, repr(http.models))
        check("the log names the setting",
              [("LLM_API_KEY" in r.getMessage()) for r in caplog.records] == [True],
              repr([r.getMessage() for r in caplog.records]))
    agent._http = _Raw(400, "[" * 20000)
    check("a body nested too deep to read is a bad request, not a crash",
          Agent._classify_api_error(await _failure(agent)) == "fatal_request")


async def test_a_web_page_where_the_model_should_be_is_named_and_not_asked_again(
        tmp: Path) -> None:
    """A 200 that is a page (LLM_BASE_URL at a website, a network's sign-in
    page, a proxy's notice) was a JSONDecodeError, retried with backoff and
    then shown as "Expecting value: line 1 column 1 (char 0)"."""
    from persona_agent.llm import UnreadableAnswer

    agent = make_agent(tmp, "https://llm.example/v1")
    agent.api_max_retries = 2
    http = _Raw(200, "<!DOCTYPE html>\n<html><body>Sign in to the network</body></html>")
    agent._http = http
    error = await _failure(agent)
    check("the page's model status does not call a web page a reachable model",
          agent.__dict__.get("model_unreachable") is True)
    check("the failure says what answered",
          isinstance(error, UnreadableAnswer) and error.page
          and str(error) == "llm.example answered with a web page, not a model's answer",
          repr(error))
    check("still a ValueError, as the JSON error it replaces was", isinstance(error, ValueError))
    check("a page is asked once: it would answer the same again",
          http.models == ["m"], repr(http.models))
    check("it carries the status it came with", error.status_code == 200)

    two = _two_model_agent(tmp / "two")
    http = _Raw(200, lambda p: "<html></html>" if p["model"] == "primary" else _OK_BODY)
    two._http = http
    out = await two._call_llm("sys", [{"role": "user", "content": "hi"}],
                              model="primary", max_tokens=50, enable_search=False)
    check("a backup model is still asked", out == "ok"
          and http.models == ["primary", "fallback"], repr((out, http.models)))

    blank = make_agent(tmp / "blank", "https://llm.example:443/v1")
    http = _Raw(200, "  \n")
    blank._http = http
    error = await _failure(blank)
    check("a blank answer is named too, without its port read as a status",
          isinstance(error, UnreadableAnswer) and not error.page
          and str(error) == "llm.example answered with text that is not JSON", repr(error))
    check("...and stays worth a retry", Agent._classify_api_error(error) == "transient")


async def test_a_failed_call_carries_the_providers_own_words(tmp: Path) -> None:
    """What the caller prints: the provider's sentence on one line, and the
    status beside it. Never the body itself, never the key."""
    from persona_agent.llm import _status_of, provider_reason

    daily = ('{"error": {"message": "Rate limit exceeded: free-models-per-day. Add 10 credits '
             'to unlock 1000 free model requests per day", "code": 429, "metadata": {"headers": '
             '{"X-RateLimit-Remaining": "0"}, "provider_name": null}}, "user_id": "user_1"}')
    upstream = ('{"error": {"message": "Provider returned error", "code": 429, "metadata": '
                '{"raw": "m:free is temporarily rate-limited upstream.\\nPlease retry shortly.", '
                '"provider_name": "Stub"}}}')
    nested = ('{"error": {"message": "Provider returned error", "code": 400, "metadata": '
              '{"raw": "{\\"error\\": {\\"message\\": \\"Developer instruction is not enabled\\"}}"}}}')
    for status, body, said in (
            (429, daily, "Rate limit exceeded: free-models-per-day. Add 10 credits to unlock "
                         "1000 free model requests per day"),
            (429, upstream, "Provider returned error: m:free is temporarily rate-limited "
                            "upstream. Please retry shortly."),
            (400, nested, "Provider returned error: Developer instruction is not enabled"),
            (402, '{"error": {"message": "Insufficient credits. Add more using '
                  'https://openrouter.ai/settings/credits", "code": 402}}',
             "Insufficient credits. Add more using https://openrouter.ai/settings/credits"),
            (404, '{"error": "model \\"x\\" not found, try pulling it first"}',
             'model "x" not found, try pulling it first'),
            (400, '[{"error": {"code": 400, "message": "API key not valid.", "status": "INVALID_ARGUMENT"}}]',
             "API key not valid."),
            (422, '{"detail": "Unknown field"}', "Unknown field"),
            (404, "<html><body>404 page not found</body></html>", ""),
            (502, "", ""),
            (500, '{"error": {"message": 17}}', "")):
        agent = make_agent(tmp / f"{status}-{len(body)}", "https://llm.example/v1")
        agent._http = _Raw(status, body)
        error = await _failure(agent)
        check(f"{status} {body[:40]!r}: the status", _status_of(error) == status, repr(error))
        check(f"{status} {body[:40]!r}: the provider's words",
              provider_reason(error) == said, repr(provider_reason(error)))

    agent = make_agent(tmp / "key", "https://llm.example/v1")
    agent.api_key = "sk-test-0123456789abcdef"
    agent._http = _Raw(401, '{"error": {"message": "Incorrect API key provided: '
                            'sk-test-0123456789abcdef\\u0007\\u001b[31m. Find yours at the console."}}')
    said = provider_reason(await _failure(agent))
    check("a key the provider echoes is not repeated", "sk-test" not in said and "***" in said, said)
    check("...nor are control characters", said.isprintable() and "\n" not in said, repr(said))

    agent._http = _Raw(200, '{"error": {"code": 402, "message": "Insufficient credits for '
                            'sk-test-0123456789abcdef"}}')
    error = await _failure(agent)
    check("an error inside a 200 is read the same way",
          _status_of(error) == 402 and provider_reason(error) == "Insufficient credits for ***",
          repr((error, provider_reason(error))))
    check("...and the error's own message, which is logged, leaves the key out too",
          str(error) == "provider error 402: Insufficient credits for ***", str(error))

    # A local server is given a stand-in key; it is a letter or a word of the sentence.
    for key in ("x", "ollama"):
        agent.api_key = key
        agent._http = _Raw(404, '{"error": {"message": "model \\"x\\" not found; the ollama '
                                'server has no model of that name"}}')
        said = provider_reason(await _failure(agent))
        check(f"a stand-in key ({key}) leaves the provider's sentence whole",
              said == 'model "x" not found; the ollama server has no model of that name', said)
    agent.api_key = "sk-test-0123456789abcdef"

    agent._http = _Raw(400, '{"error": {"message": "' + "long " * 200 + '"}}')
    said = provider_reason(await _failure(agent))
    check("a long explanation is clipped", len(said) == 300 and said.endswith("..."), str(len(said)))
    check("another kind of failure has no provider's words",
          provider_reason(httpx.ConnectError("refused")) == "" and provider_reason(ValueError("x")) == "")
