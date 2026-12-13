"""Client for the existing Confluence RAG service, reached over MCP (streamable HTTP or SSE).

Tool name, argument names and result field names are configurable in [confluence]; a login token
is read from the env var named by rag_token_env and sent in rag_auth_header (see auth_headers).
Results are external and unverified; they carry page ids/URLs so they can be checked.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from .config import Settings


def auth_headers(s: Settings) -> dict[str, str]:
    """Headers for the RAG service: [confluence] rag_headers plus the token from rag_token_env,
    sent as '<rag_auth_header>: <rag_auth_scheme> <token>' (empty scheme: the raw token)."""
    c = s["confluence"]
    h = {str(k): str(v) for k, v in (c.get("rag_headers") or {}).items()}
    token = s.secret("confluence.rag_token_env")
    if token:
        scheme = str(c.get("rag_auth_scheme", "Bearer") or "").strip()
        h[str(c.get("rag_auth_header", "Authorization") or "Authorization")] = f"{scheme} {token}" if scheme else token
    return h


def _client(url: str, headers: dict[str, str], transport: str = "streamable-http"):
    """MCP client context manager for mcp 1.x and 2.x, streamable HTTP or SSE, with headers."""
    if transport == "sse":
        from mcp.client.sse import sse_client
        return sse_client(url, headers=headers or None)
    try:  # mcp >= 2: headers go on the http client
        from mcp.client.streamable_http import streamable_http_client
    except ImportError:  # mcp 1.x
        from mcp.client.streamable_http import streamablehttp_client
        return streamablehttp_client(url, headers=headers or None)
    if not headers:
        return streamable_http_client(url)
    from mcp.shared._httpx_utils import create_mcp_http_client
    return streamable_http_client(url, http_client=create_mcp_http_client(headers=headers))


async def _call(url: str, tool: str, args: dict, headers: dict[str, str] | None = None,
                transport: str = "streamable-http") -> Any:
    from mcp import ClientSession

    async with _client(url, headers or {}, transport) as streams:
        read, write = streams[0], streams[1]
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool(tool, args)
    structured = getattr(res, "structured_content", None) or getattr(res, "structuredContent", None)
    if structured:
        return structured
    texts = [c.text for c in getattr(res, "content", []) if getattr(c, "type", "") == "text"]
    joined = "\n".join(texts)
    try:
        return json.loads(joined)
    except json.JSONDecodeError:
        return [{"text": t} for t in texts]


def _items(payload: Any) -> list[dict]:
    if isinstance(payload, dict):
        for k in ("results", "items", "documents", "hits", "data", "result"):
            if isinstance(payload.get(k), list):
                return payload[k]
        return [payload]
    return payload if isinstance(payload, list) else []


def search(s: Settings, query: str, limit: int = 10) -> list[dict]:
    c = s["confluence"]
    if c.get("mode") not in ("rag_mcp", "both") or not c.get("rag_mcp_url"):
        return []
    args = {c.get("rag_query_arg", "query"): query}
    if c.get("rag_limit_arg"):
        args[c["rag_limit_arg"]] = limit
    payload = asyncio.run(_call(c["rag_mcp_url"], c.get("rag_tool", "search"), args, auth_headers(s),
                                c.get("rag_transport", "streamable-http")))
    f = c.get("rag_result_fields", {})
    out = []
    for it in _items(payload)[:limit]:
        if not isinstance(it, dict):
            continue
        out.append({"text": str(it.get(f.get("text", "text"), ""))[:2000],
                    "title": it.get(f.get("title", "title")), "url": it.get(f.get("url", "url")),
                    "page_id": str(it.get(f.get("page_id", "page_id")) or "")})
    return out
