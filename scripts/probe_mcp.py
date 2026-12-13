"""Probe an MCP server: list its tools, optionally call one and print the raw result.

Usage (from the repo root):
  .venv\\Scripts\\python.exe scripts\\probe_mcp.py http://localhost:8765/mcp
  .venv\\Scripts\\python.exe scripts\\probe_mcp.py http://localhost:8765/mcp --call list_kbs
  .venv\\Scripts\\python.exe scripts\\probe_mcp.py http://rag.internal/mcp --call search --args "{\\"query\\": \\"payments\\", \\"limit\\": 3}"
  add --header "Authorization=Bearer XYZ" if the server needs a token (repeatable)
  add --sse for servers that only speak SSE
  add --kb-token to send our own KB server's token from $INTELKB_MCP_TOKEN (only for intelkb's server)

Use it to find the Confluence RAG tool name, its argument names and its result fields
(settings: [confluence] rag_tool, rag_query_arg, rag_limit_arg, rag_result_fields).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys


def _get(obj, *names):
    """mcp 2.x uses snake_case attribute names, mcp 1.x camelCase."""
    for n in names:
        v = getattr(obj, n, None)
        if v is not None:
            return v
    return None


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--call", help="tool name to call")
    ap.add_argument("--args", default="{}", help="JSON object of tool arguments")
    ap.add_argument("--header", action="append", default=[], help="Name=Value, repeatable")
    ap.add_argument("--sse", action="store_true", help="use the SSE transport")
    ap.add_argument("--kb-token", action="store_true",
                    help="send Authorization: Bearer $INTELKB_MCP_TOKEN (our KB server only)")
    a = ap.parse_args()
    headers = dict(h.split("=", 1) for h in a.header)
    if a.kb_token:
        import os
        tok = os.environ.get("INTELKB_MCP_TOKEN", "").strip()
        if not tok:
            print("INTELKB_MCP_TOKEN is not set in this window (after setx, open a new PowerShell)", file=sys.stderr)
            return 2
        headers.setdefault("Authorization", f"Bearer {tok}")

    from mcp import ClientSession
    if a.sse:
        from mcp.client.sse import sse_client
        cm = sse_client(a.url, headers=headers or None)
    else:
        try:  # mcp >= 2: headers go on the http client
            from mcp.client.streamable_http import streamable_http_client
            from mcp.shared._httpx_utils import create_mcp_http_client
            cm = streamable_http_client(a.url, http_client=create_mcp_http_client(headers=headers or None))
        except ImportError:  # mcp 1.x
            from mcp.client.streamable_http import streamablehttp_client
            cm = streamablehttp_client(a.url, headers=headers or None)

    async with cm as streams:
        read, write = streams[0], streams[1]
        async with ClientSession(read, write) as s:
            init = await s.initialize()
            info = _get(init, "server_info", "serverInfo")
            print(f"server: {getattr(info, 'name', '?')} {getattr(info, 'version', '')}")
            tools = (await s.list_tools()).tools
            print(f"{len(tools)} tools:")
            for t in tools:
                props = (_get(t, "input_schema", "inputSchema") or {}).get("properties", {})
                print(f"  {t.name}({', '.join(props)})  - {(t.description or '').strip().splitlines()[0][:90] if t.description else ''}")
            if a.call:
                res = await s.call_tool(a.call, json.loads(a.args))
                print(f"\n--- {a.call} result (is_error={_get(res, 'is_error', 'isError')}) ---")
                for c in res.content:
                    text = getattr(c, "text", None)
                    if text is None:
                        print(c)
                        continue
                    try:
                        print(json.dumps(json.loads(text), indent=1, ensure_ascii=False)[:6000])
                    except ValueError:
                        print(text[:6000])
                sc = _get(res, "structured_content", "structuredContent")
                if sc:
                    print("\n--- structuredContent ---")
                    print(json.dumps(sc, indent=1, ensure_ascii=False, default=str)[:6000])
    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(asyncio.run(main()))
