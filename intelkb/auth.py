"""Access control for the MCP endpoint: a shared token, per-agent tokens (agents.py), an optional
client IP allowlist, an Origin/Host check and an unauthenticated GET /health.

[server]
token_env = "INTELKB_MCP_TOKEN"   # name of the environment variable that holds the token
require_token = "auto"            # auto: required when the variable is set or any agent token was ever issued
                                  # (checked per request) | true: refuse to start without it | off (false): never
allowed_hosts = []                # optional client IPs or prefixes, e.g. ["10.1.2.", "127.0.0.1"]; empty = any

allowed_origins = []              # browser Origin headers allowed; [] = refuse any request that carries
                                  # an Origin (agents send none; blocks DNS rebinding / web pages); ["*"] = any
allowed_host_headers = []         # Host header values allowed, e.g. ["kb-pc:8765", "10.1.2.3:8765"]; [] = any

pointer_tokens_env = ""            # optional env var with comma-separated pointer-only tokens (research J5)
default_scope = "full"            # level of requests without a pointer token: full | pointers

Agents send `Authorization: Bearer <token>` (or `X-API-Key: <token>`). When a token is required,
requests without a valid one get 401; a disallowed Origin or Host gets 403.

Two access mechanisms, combined here:
- I1 scopes (agents.py, guard.py): who the caller is (shared, agent, pointer or anonymous) and what it
  may call (read, propose). Open by default: no token = anonymous with read + propose.
- J5 access level (agent_access.py): full text or pointers only. A pointer token is accepted like the
  main token, identifies the caller as "pointer" with the read scope only, and marks the request
  pointer-only (header x-intelkb-scope, set here; any client-sent copy is removed first). Shared and
  agent tokens get full; everyone else [server] default_scope. Without pointer tokens and with
  default_scope = full the header is left alone (a client can only lower its own level).
Pure ASGI middleware, so it works in front of any Starlette app (mcp 1.x and 2.x).
"""
from __future__ import annotations

import hmac
import json
import os


def _token(s) -> str | None:
    from . import secrets
    return secrets.get(s, s.get("server.token_env", "INTELKB_MCP_TOKEN"))


def pointer_tokens(s) -> list[str]:
    """Pointer-only tokens from the variable named by [server] pointer_tokens_env (off when empty)."""
    env = s.get("server.pointer_tokens_env", "") or ""
    if not env:
        return []
    from . import secrets
    raw = secrets.get(s, env) or ""
    return [x.strip() for x in raw.split(",") if x.strip()]


def _presented(scope) -> str:
    headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers") or []}
    got = headers.get("x-api-key", "")
    auth = headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        got = auth[7:].strip()
    return got


def _match(got: str, tokens) -> bool:
    return bool(got) and any(hmac.compare_digest(got.encode(), t.encode()) for t in tokens if t)


def _require(s) -> str:
    """'true' | 'false' | 'auto'. "off", "no" and "0" count as false; "on", "yes" and "1" as true."""
    v = s.get("server.require_token", "auto")
    if isinstance(v, bool):
        return "true" if v else "false"
    v = str(v).strip().lower()
    if v in ("false", "off", "no", "0", "never"):
        return "false"
    if v in ("true", "on", "yes", "1", "always"):
        return "true"
    return "auto"


def required_now(s, token: str | None) -> bool:
    """Whether a request must carry a valid token, decided per request (agents.load is cached by the
    tokens file's mtime, so this costs one stat). auto: the shared token is set, or any agent token was
    ever issued, active or not (closed stays closed until the owner sets require_token = "off")."""
    req = _require(s)
    if req == "false":
        return False
    if req == "true":
        return True
    from . import agents
    return bool(token) or agents.issued(s) > 0


def _agent_tokens(s) -> int:
    from . import agents
    return len(agents.active(s))


def token_mode(s) -> tuple[str, str]:
    """('on' | 'off' | 'error', detail) for doctor and for server start.
    auto: a token is required when the shared token is set or any agent token was ever issued (agents.py),
    also when every issued token has expired or was revoked; only require_token = "off" reopens."""
    env = s.get("server.token_env", "INTELKB_MCP_TOKEN")
    tok, req, n = _token(s), _require(s), _agent_tokens(s)
    hosts = s.get("server.allowed_hosts", []) or []
    extra = f"; allowed hosts: {', '.join(hosts)}" if hosts else ""
    agents_txt = f"; {n} agent token(s) active" if n else ""
    if req == "false":
        return "off", f"not required (require_token = off){agents_txt}{extra}"
    ptr = pointer_tokens(s)
    if ptr:
        extra += f"; {len(ptr)} pointer-only token(s) from {s.get('server.pointer_tokens_env')}"
    if str(s.get("server.default_scope", "full")).lower() == "pointers":
        extra += "; default access level: pointers only"
    if tok or n:
        src = f"shared token from {env} ({len(tok)} chars)" if tok else "no shared token"
        return "on", f"required; {src}{agents_txt}{extra}"
    if req == "true":
        return "error", f"require_token = true but {env} is not set and no agent token is active"
    from . import agents
    issued = agents.issued(s)
    if issued:
        return "on", (f"required; no shared token and none of the {issued} issued agent token(s) is active: "
                      f"every caller gets 401 until a token is issued (intelkb agent-token add) or "
                      f"require_token = \"off\"{extra}")
    return "off", f"not required: {env} is not set and no agent tokens (anyone who reaches the port can use the server){extra}"


class TokenMiddleware:
    """Client allowlist, then who is calling: the shared token, a pointer-only token (J5), an agent
    token (agents.py) or nobody. required (None = decided per request by required_now, so issuing the
    first agent token closes a running server): refuse callers without a valid token (401). Not required:
    no token or an unknown one = anonymous (audited). The caller is put in agents.CURRENT for the
    tools (guard.py). When the pointer level is configured (pointer tokens or default_scope =
    pointers), the access-level header is set here from the caller (client-sent copies removed):
    pointer token -> pointers; shared or agent token -> full; anyone else -> [server] default_scope."""

    def __init__(self, app, token: str | None, allowed_hosts: list[str] | None = None, settings=None,
                 required: bool | None = None, pointer: list[str] | None = None, default_level: str | None = None):
        self.app, self.token, self.s = app, token, settings
        self.allowed = [h for h in (allowed_hosts or []) if h]
        self.fixed_required = required           # None = per request from the settings and tokens file
        self.pointer = list(pointer or [])
        self.default_level = default_level           # None = pointer level not configured: header untouched

    @property
    def required(self) -> bool:
        if self.fixed_required is not None:
            return bool(self.fixed_required)
        if self.s is None:
            return bool(self.token)
        return required_now(self.s, self.token)

    async def __call__(self, scope, receive, send):
        if scope.get("type") not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        client = (scope.get("client") or ("", 0))[0] or ""
        if self.allowed:
            if not any(client == h or client.startswith(h) for h in self.allowed):
                self._fail(client, "client not in allowed_hosts", scope)
                return await _deny(send, 403, f"client {client} not in [server] allowed_hosts")
        got = _presented(scope)
        is_ptr = _match(got, self.pointer)
        if self.s is None:                       # bare use without settings: shared or pointer token only
            if self.token and not (is_ptr or _match(got, [self.token])):
                return await _deny(send, 401, "missing or wrong token: send 'Authorization: Bearer <token>'")
            if self.default_level is not None:
                lvl = "pointers" if is_ptr else ("full" if self.token and _match(got, [self.token]) else self.default_level)
                scope = _with_level(scope, lvl)
            return await self.app(scope, receive, send)
        from . import agents
        if is_ptr:                               # J5: a valid token, but pointers only and read only
            ident, problem = agents.pointer(self.s, client), ""
        else:
            ident, problem = agents.identify(self.s, got, self.token, client)
        if self.required and (ident is None or ident.kind == "anonymous"):
            why = problem or "no token"
            self._fail(client, why, scope)
            return await _deny(send, 401, f"missing or wrong token ({why}): send 'Authorization: Bearer <token>'")
        if ident is None:
            ident = agents.anonymous(self.s, client, f"{problem}; treated as anonymous (no token required)")
        if self.default_level is not None:
            lvl = {"pointer": "pointers", "shared": "full", "agent": "full"}.get(ident.kind, self.default_level)
            scope = _with_level(scope, lvl)
        tok = agents.CURRENT.set(ident)
        try:
            return await self.app(scope, receive, send)
        finally:
            agents.CURRENT.reset(tok)

    def _fail(self, client: str, why: str, scope) -> None:
        if self.s is not None:
            from . import audit
            audit.auth_failure(self.s, client, why, str(scope.get("path") or ""))


async def _deny(send, status: int, msg: str):
    body = json.dumps({"error": msg}).encode()
    hdrs = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    if status == 401:
        hdrs.append((b"www-authenticate", b'Bearer realm="intel-kb"'))
    await send({"type": "http.response.start", "status": status, "headers": hdrs})
    await send({"type": "http.response.body", "body": body})


class OriginMiddleware:
    """Refuse requests whose Origin or Host header is not allowed ([server] allowed_origins,
    allowed_host_headers): protects the LAN-bound endpoint from browsers and DNS rebinding."""

    def __init__(self, app, origins: list[str] | None, host_headers: list[str] | None):
        self.app = app
        self.origins = [o.rstrip("/").lower() for o in origins or [] if o]
        self.hosts = [h.lower() for h in host_headers or [] if h]

    async def __call__(self, scope, receive, send):
        if scope.get("type") not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers") or []}
        origin = headers.get("origin", "").rstrip("/").lower()
        if origin and "*" not in self.origins and origin not in self.origins:
            return await _deny(send, 403, f"origin {origin} not in [server] allowed_origins")
        host = headers.get("host", "").lower()
        if self.hosts and host not in self.hosts:
            return await _deny(send, 403, f"host header {host} not in [server] allowed_host_headers")
        return await self.app(scope, receive, send)


def _with_level(scope, level: str):
    """The request with the access-level header set by us (any client-sent copy removed)."""
    from .agent_access import SCOPE_HEADER
    hdrs = [(k, v) for k, v in scope.get("headers") or [] if k.decode("latin-1").lower() != SCOPE_HEADER]
    hdrs.append((SCOPE_HEADER.encode("latin-1"), level.encode("latin-1")))
    return {**scope, "headers": hdrs}


class HealthMiddleware:
    """GET /health answers {"ok": true, "time": ...} without a token (for the watchdog; no data)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http" and scope.get("method") == "GET" and scope.get("path") == "/health":
            import datetime as _dt
            body = json.dumps({"ok": True, "service": "intel-kb",
                               "time": _dt.datetime.now().isoformat(timespec="seconds")}).encode()
            await send({"type": "http.response.start", "status": 200,
                        "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
            await send({"type": "http.response.body", "body": body})
            return
        return await self.app(scope, receive, send)


def wrap(app, s):
    """Wrap an ASGI app with /health, the Origin/Host check and the token/allowlist/caller check.
    Raises if require_token = true and no token exists."""
    mode, detail = token_mode(s)
    if mode == "error":
        raise SystemExit(f"intelkb serve: {detail}")
    tok = _token(s)
    hosts = s.get("server.allowed_hosts", []) or []
    from .agent_access import default_scope
    ptr = pointer_tokens(s)
    level = default_scope(s) if (ptr or default_scope(s) != "full") else None   # J5 configured?
    app = TokenMiddleware(app, tok, hosts, settings=s, required=None, pointer=ptr, default_level=level)
    return HealthMiddleware(OriginMiddleware(app, s.get("server.allowed_origins", []) or [],
                                             s.get("server.allowed_host_headers", []) or []))


def client_headers(s=None, env: str | None = None) -> dict:
    """Headers a client (eval, bench, probe) should send to our own server."""
    name = env or (s.get("server.token_env", "INTELKB_MCP_TOKEN") if s is not None else "INTELKB_MCP_TOKEN")
    if s is not None:
        from . import secrets
        tok = secrets.get(s, name)
    else:
        tok = os.environ.get(name or "")
    return {"Authorization": f"Bearer {tok.strip()}"} if tok and tok.strip() else {}
