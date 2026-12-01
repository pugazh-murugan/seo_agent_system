"""Web tools used by the Research Agent.

Both tools are async (AutoGen awaits them) and never raise: on failure they
return an error string so the agent can recover and keep going.

Search backends
---------------
* Tavily  - used for `web_search` when TAVILY_API_KEY is set.
* DuckDuckGo (ddgs) - free default, no key required.
"""
from __future__ import annotations

import asyncio
import json
import os
import urllib.request

try:  # `ddgs` is the maintained successor of `duckduckgo_search`
    from ddgs import DDGS
except ImportError:  # pragma: no cover
    from duckduckgo_search import DDGS  # type: ignore


def _format(results: list[dict]) -> str:
    if not results:
        return "No results found."
    lines = []
    for i, r in enumerate(results, 1):
        title = r.get("title", "").strip()
        url = r.get("href") or r.get("url") or ""
        snippet = (r.get("body") or r.get("content") or "").strip()
        extra = " | ".join(x for x in (r.get("source"), r.get("date")) if x)
        lines.append(f"{i}. {title}\n   URL: {url}\n   {snippet}" + (f"\n   ({extra})" if extra else ""))
    return "\n".join(lines)


def _ddg_text(query: str, n: int) -> list[dict]:
    return list(DDGS().text(query, max_results=n))


def _ddg_news(query: str, n: int) -> list[dict]:
    return list(DDGS().news(query, max_results=n))


def _tavily_sync(query: str, n: int) -> list[dict]:
    payload = json.dumps(
        {"api_key": os.environ["TAVILY_API_KEY"], "query": query, "max_results": n}
    ).encode()
    req = urllib.request.Request(
        "https://api.tavily.com/search", data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp).get("results", [])


async def _tavily(query: str, n: int) -> list[dict]:
    return await asyncio.to_thread(_tavily_sync, query, n)


async def web_search(query: str, max_results: int = 5) -> str:
    """Search the web and return titles, URLs and snippets.

    Use it to find keywords, popular questions, statistics and facts about a topic.

    Args:
        query: The search query.
        max_results: Number of results to return (1-10).
    """
    n = max(1, min(int(max_results), 10))
    try:
        if os.getenv("TAVILY_API_KEY"):
            try:
                return _format(await _tavily(query, n))
            except Exception:  # fall back to DuckDuckGo
                pass
        return _format(await asyncio.to_thread(_ddg_text, query, n))
    except Exception as exc:
        return f"Search failed: {exc}"


async def trending_news(query: str, max_results: int = 5) -> str:
    """Fetch the most recent news headlines about a topic to spot what is trending now.

    Args:
        query: The topic or keyword to look up.
        max_results: Number of articles to return (1-10).
    """
    n = max(1, min(int(max_results), 10))
    try:
        return _format(await asyncio.to_thread(_ddg_news, query, n))
    except Exception as exc:
        return f"News search failed: {exc}"
