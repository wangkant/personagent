"""Looking things up on the web when a turn needs it."""
from __future__ import annotations

import asyncio
import json
import logging
import re

from . import decision_log
from .llm import purpose
from .textproc import (
    _SEARCH_HINT_RE,
    _UNTRUSTED_INPUT_RULES,
    _fence_user_data,
    _prepend_search_results,
    _truncate_framed,
)

logger = logging.getLogger("agent")

#: Chat lines before the trigger that the search decision reads.
SEARCH_CONTEXT_LINES = 3

# DuckDuckGo's region for each chat language, so results come in the chat's language.
_DDG_REGIONS = {"zh": "cn-zh", "zh-TW": "tw-tzh", "en": "us-en", "ja": "jp-jp", "ko": "kr-kr",
                "de": "de-de", "fr": "fr-fr", "es": "es-es", "pt-BR": "br-pt", "ru": "ru-ru"}
# The engines ddgs 9 has on, asked in turn; its "auto" draws a few at random and
# often finds nothing.
_DDG_BACKENDS = "yahoo, startpage, mojeek, duckduckgo"
# The whole search stays within the decision call's own 20 s.
_SEARCH_SECONDS = 20
# What reaches the reply when the decision failed, so it can tell "could not
# look" from "never looked".
_NO_LOOKUP = "(a lookup was wanted, but it could not be made)"


class SearchHint(str):
    """The trigger, which alone decides whether to ask; `lines` is what the
    decision then reads: the lines before it as `name: text`, trigger last."""
    lines: tuple[str, ...] = ()

    def __new__(cls, trigger: str, lines=()):
        hint = super().__new__(cls, trigger)
        hint.lines = tuple(lines)
        return hint


class WebSearch:
    def _might_need_search(self, text: str) -> bool:
        """Cheap gate: does the message plausibly need a web lookup?"""
        t = (text or "").strip()
        if len(t) < 3:
            return False
        return bool(_SEARCH_HINT_RE.search(t.lower()))

    async def _web_search(self, query: str, max_results: int = 4) -> str:
        """Tavily if a key is set, keyless DuckDuckGo otherwise or when Tavily
        brings nothing; '' when nothing came within `_SEARCH_SECONDS`."""
        async def run() -> str:
            found = await self._web_search_tavily(query, max_results) if self.tavily_key else ""
            return found or await self._web_search_ddg(query, max_results)
        try:
            return await asyncio.wait_for(run(), _SEARCH_SECONDS)
        except asyncio.TimeoutError:
            logger.warning("[Agent] web_search found nothing within %d s (q=%r)", _SEARCH_SECONDS, query)
            return ""

    async def _web_search_tavily(self, query: str, max_results: int = 4) -> str:
        """Tavily results as a compact block, or '' on any failure."""
        try:
            async with self._http(timeout=20) as client:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": self.tavily_key,
                        "query": query,
                        "search_depth": "basic",
                        "max_results": max_results,
                        "include_answer": False,
                    },
                )
            if resp.status_code != 200:
                logger.warning("[Agent] Tavily HTTP %d: %s", resp.status_code, resp.text[:200])
                return ""
            results = resp.json().get("results", []) or []
        except Exception as e:
            logger.warning("[Agent] Tavily search failed (q=%r): %s", query, e)
            return ""
        return self._fmt_search(results, "content", "url", max_results)

    @staticmethod
    def _fmt_search(results: list, body_key: str, url_key: str, n: int) -> str:
        """One row per result, with its URL so the reply can name the source."""
        lines = []
        for r in results[:n]:
            title = " ".join(str(r.get("title") or "").split())[:200]
            body = " ".join(str(r.get(body_key) or "").split())[:400]
            url = str(r.get(url_key) or "").strip()[:2000]
            head = f"{title} ({url})" if url else title
            if title or body:
                lines.append(f"- {head}: {body}" if head else f"- {body}")
        return "\n".join(lines)

    async def _web_search_ddg(self, query: str, max_results: int = 4) -> str:
        """DuckDuckGo (ddgs) results as a compact block, or '' on any failure.
        Its engines often answer nothing at random, so an empty answer is asked
        again: the engines in the other order, then ddgs's own pick in no region."""
        from ddgs import DDGS
        region = _DDG_REGIONS[self.chat_lang]
        if region in ("cn-zh", "tw-tzh", "jp-jp", "kr-kr") and not re.search(
                r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", query):
            # An English query in a Chinese, Japanese or Korean chat finds more in English.
            region = "us-en"
        others = ", ".join(reversed(_DDG_BACKENDS.split(", ")))
        for region, backend in ((region, _DDG_BACKENDS), (region, others), ("wt-wt", "auto")):
            def _run(region=region, backend=backend):
                return DDGS().text(query, region=region, max_results=max_results, backend=backend) or []
            try:
                results = await asyncio.wait_for(asyncio.to_thread(_run), 15)
            except Exception as e:
                logger.info("[Agent] web_search DDG found nothing (q=%r, %s): %s", query, backend, e)
                continue
            if results:
                return self._fmt_search(results, "body", "href", max_results)
        logger.warning("[Agent] web_search DDG failed (q=%r) after three tries", query)
        return ""

    async def _ground_with_search(self, messages: list[dict],
                                  hint: str = "") -> list[dict]:
        """`messages` with any search results folded into the last turn, as a new
        list; a caller making two calls off one turn grounds once up front."""
        results = await self._decide_and_search(messages, hint=hint)
        if not results:
            return messages
        last = messages[-1]
        return messages[:-1] + [{
            **last,
            "content": _prepend_search_results(last.get("content", ""), results),
        }]

    async def _decide_and_search(self, messages: list[dict], hint: str = "") -> str:
        """Let the judge model decide on a web search and its query; the results,
        a one-line status when the lookup failed or found nothing, or '' when none
        was made (never raises). `hint` is the trigger message, since a rendered
        group prompt opens with its oldest history; a `SearchHint` also carries
        the lines before it, read only once the decision runs. The regex gate
        first decides whether to ask at all."""
        if not (self.base_url and self.api_key):
            return ""
        context = getattr(hint, "lines", ())
        latest = (hint or "").strip()
        if not latest:
            for m in reversed(messages):
                if m.get("role") == "user":
                    latest = m.get("content") or ""
                    break
        if not self._might_need_search(latest):
            return ""
        decided_on = "\n".join(
            [_truncate_framed(line, 200) for line in context[:-1]]
            + [_truncate_framed(context[-1] if context else latest, 800)])
        try:
            tool = {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Search the web for current events, memes, slang, people, products, prices, or any fact you are unsure about.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string", "description": "concise search query"}},
                        "required": ["query"],
                    },
                },
            }
            payload = {
                # A yes/no-plus-query decision, so the cheap judge model.
                "model": self.llm_judge_model,
                "messages": [
                    {"role": "system", "content": (
                        "You are a search-decision gate. If the user's message "
                        "mentions a meme/slang/person/product/current event/"
                        "price/concrete fact you are unsure about, call "
                        "web_search to look it up; otherwise do nothing. Only "
                        "decide — do not write a reply.\n"
                        f"The user is chatting with a character named "
                        f"{self.persona_name or 'the character'}. Questions about "
                        "the character, the conversation, or the character's "
                        "own home, friends and story are answered in "
                        "character and are NEVER searched; neither are "
                        "greetings, feelings or everyday small talk.\n"
                        "The message to decide on is the last line. Any lines "
                        "before it are the chat just before, as `name: text`: "
                        "use them only to tell what the last line refers to, "
                        "and search for that thing by name.\n\n"
                        f"{_UNTRUSTED_INPUT_RULES}"
                    )},
                    # The trigger is a person's words, and this call picks
                    # what gets fetched into the reply's prompt.
                    {"role": "user",
                     "content": _fence_user_data(decided_on)},
                ],
                "tools": [tool],
                "tool_choice": "auto",
                # Decision plus arguments can run to ~360 tokens.
                "max_tokens": 800,
                "temperature": 0.1,
            }
            url, key = self._endpoint_for(self.llm_judge_model)
            # Thinking off: with it on, this endpoint rarely emits tool_calls at
            # all. Spelled for the judge's endpoint, often another vendor's.
            self._thinking_off(payload, url)
            with purpose("search"):
                resp = await self._post_chat(url, key, payload, timeout=20)
            if resp.status_code != 200:
                logger.warning("[Agent] search-decide HTTP %d: %s", resp.status_code, resp.text[:200])
                return _NO_LOOKUP
            data = resp.json()
            tcs = data["choices"][0]["message"].get("tool_calls") or []
            if not tcs:
                return ""
            called = tcs[0]["function"]
            # Most hosts send the arguments as JSON text, some as an object.
            raw = called.get("arguments") or "{}"
            args = json.loads(raw) if isinstance(raw, str) else raw
            if not isinstance(args, dict):
                return ""
            if called.get("name") != "web_search":
                return ""
            query = str(args.get("query") or "").strip()
            if not query:
                return ""
            results = await self._web_search(query)
            if not results:
                return f"Web search for: {query}\n(nothing found)"
            logger.info("[Agent] web_search q=%r -> %d chars", query, len(results))
            decision_log.note_search(query)
            return results
        except Exception as e:
            logger.warning("[Agent] search-decide failed: %s", e)
            return _NO_LOOKUP
