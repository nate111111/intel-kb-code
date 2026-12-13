"""Wraps every MCP tool: scope check, rate limit, optional agent-name binding, permission-label
filtering and one audit line per call (agents.py, access.py, audit.py; research I1 and I4).

Open by default: anonymous callers have read + propose, no rate limit, and access.enforce = false.
"""
from __future__ import annotations

import functools
import time

from . import access, agents, audit

LIMITER = agents.RateLimiter()


def wrap(fn, s, kbs: dict, tool_error=RuntimeError):
    name = fn.__name__
    need = agents.needed_scope(name)

    @functools.wraps(fn)
    def inner(*a, **k):
        ident = agents.current(s)
        t0 = time.monotonic()

        def deny(msg: str):
            audit.tool_event(s, ident, name, k, False, error=msg, ms=(time.monotonic() - t0) * 1000)
            raise tool_error(msg)

        if need not in ident.scopes:
            deny(f"denied: '{ident.agent}' has no '{need}' scope for {name} (scopes: {', '.join(ident.scopes) or 'none'}). "
                 "Ask the KB owner for a token with that scope.")
        ok, wait = LIMITER.allow(f"{ident.agent}|{ident.token_id}", ident.rate_per_minute)
        if not ok:
            deny(f"rate limit: '{ident.agent}' may make {ident.rate_per_minute:g} calls a minute; retry in {wait:.0f} s.")
        if (s.get("agents.bind_agent_name", False) and ident.kind == "agent" and "agent" in k
                and str(k.get("agent")) != ident.agent):
            deny(f"denied: agent='{k.get('agent')}' does not match your token's agent '{ident.agent}'.")
        try:
            res = fn(*a, **k)
            if access.enforced(s):
                names = list(kbs)
                kb = kbs.get(k.get("kb") or (names[0] if names else ""))
                res = access.filter_result(kb, ident, res)
        except access.Restricted as e:
            deny(str(e))
        except Exception as e:       # noqa: BLE001  audited, then raised unchanged
            audit.tool_event(s, ident, name, k, False, error=f"{type(e).__name__}: {e}", ms=(time.monotonic() - t0) * 1000)
            raise
        audit.tool_event(s, ident, name, k, True, result=res, ms=(time.monotonic() - t0) * 1000)
        return res

    return inner
