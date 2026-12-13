"""Per-agent tokens, scopes, expiry and rate limits for the MCP server (research I1).

Open by default: with no agent tokens and no shared token, every caller is "anonymous" with
[agents] anonymous_scopes (read + propose). Nothing is closed until Nate issues tokens or sets
require_token. Under require_token = "auto" the server checks per request and stays closed once any
agent token was ever issued (also when all are expired or revoked), until require_token = "off".

Tokens file (config/agent_tokens.json by default) holds only SHA-256 hashes, never a token:
  {"tokens": [{"id": "tok-1a2b3c", "agent": "t3-lead", "hash": "<sha256 hex>", "scopes": ["read", "propose"],
               "created": "2026-12-05", "expires": "2027-03-05", "rate_per_minute": 0,
               "clearance": "", "compartments": [], "revoked": false, "note": ""}]}
A token is "ikb_" + 40 random characters; it is shown once by `intelkb agent-token add` and can
not be read back. Tokens are high-entropy random strings, so a plain SHA-256 is enough to store them.

Scopes: read (every read tool) and propose (propose_change, propose_finding, report_wrong_fact,
export_docx, and next_job / submit_job when the agent work queue is on). No tool merges or deletes anything.
"""
from __future__ import annotations

import contextvars
import datetime as dt
import hashlib
import hmac
import json
import secrets as _rand
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

SCOPES = ("read", "propose")
PROPOSE_TOOLS = {"propose_change", "propose_finding", "report_wrong_fact", "export_docx",
                 "next_job", "submit_job"}       # agent work queue (agentjobs.py): only when agent_jobs enabled


@dataclass
class Identity:
    agent: str                       # agent id, "shared" or "anonymous"
    kind: str                        # agent | shared | pointer | anonymous
    scopes: tuple = SCOPES
    token_id: str = ""
    rate_per_minute: float = 0.0
    clearance: str = ""
    compartments: tuple = ()
    client: str = ""
    note: str = ""                   # e.g. "unknown token, treated as anonymous"
    extra: dict = field(default_factory=dict)


CURRENT: contextvars.ContextVar[Identity | None] = contextvars.ContextVar("intelkb_identity", default=None)


def _list(v) -> tuple:
    if isinstance(v, str):
        v = [x.strip() for x in v.split(",")]
    return tuple(x for x in (v or []) if x)


def anonymous(s, client: str = "", note: str = "") -> Identity:
    return Identity("anonymous", "anonymous", _list(s.get("agents.anonymous_scopes", list(SCOPES))),
                    rate_per_minute=float(s.get("agents.anonymous_rate_per_minute", 0) or 0),
                    clearance=str(s.get("access.anonymous_clearance", "") or ""),
                    compartments=_list(s.get("access.anonymous_compartments", [])), client=client, note=note)


def shared(s, client: str = "") -> Identity:
    return Identity("shared", "shared", _list(s.get("agents.shared_token_scopes", list(SCOPES))),
                    rate_per_minute=float(s.get("agents.anonymous_rate_per_minute", 0) or 0),
                    clearance=str(s.get("access.shared_token_clearance", "") or ""),
                    compartments=_list(s.get("access.shared_token_compartments", [])), client=client)


def pointer(s, client: str = "") -> Identity:
    """A pointer-only token (auth.py, [server] pointer_tokens_env, J5): read scope only, no writes."""
    return Identity("pointer", "pointer", ("read",),
                    rate_per_minute=float(s.get("agents.anonymous_rate_per_minute", 0) or 0),
                    clearance=str(s.get("access.anonymous_clearance", "") or ""),
                    compartments=_list(s.get("access.anonymous_compartments", [])), client=client)


def current(s) -> Identity:
    """The caller of the running tool (set by the HTTP middleware); anonymous for stdio and tests."""
    return CURRENT.get() or anonymous(s)


# ---- token store ------------------------------------------------------------------------------
def tokens_path(s) -> Path:
    return s.resolve(s.get("agents.tokens_file", "agent_tokens.json") or "agent_tokens.json")


_cache: dict = {}
_lock = threading.Lock()


def load(s) -> list[dict]:
    p = tokens_path(s)
    try:
        st = p.stat()
    except OSError:
        return []
    key = (str(p), st.st_mtime_ns, st.st_size)
    with _lock:
        if _cache.get("key") != key:
            try:
                d = json.loads(p.read_text(encoding="utf-8") or "{}")
            except (OSError, ValueError):
                d = {}
            _cache.update(key=key, tokens=list(d.get("tokens") or []))
        return list(_cache["tokens"])


def save(s, tokens: list[dict]) -> None:
    p = tokens_path(s)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps({"tokens": tokens}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(p)
    with _lock:
        _cache.clear()


def _hash(token: str) -> str:
    return hashlib.sha256(token.strip().encode("utf-8")).hexdigest()


def _expired(rec: dict, today: dt.date | None = None) -> bool:
    exp = str(rec.get("expires") or "")
    if not exp:
        return False
    try:
        return (today or dt.date.today()) > dt.date.fromisoformat(exp[:10])
    except ValueError:
        return True


def active(s) -> list[dict]:
    return [t for t in load(s) if not t.get("revoked") and not _expired(t)]


def issued(s) -> int:
    """How many agent tokens were ever issued (active, expired or revoked). Under require_token = "auto"
    the server stays closed once this is above 0, until the owner sets require_token = "off"."""
    return len(load(s))


def warnings(s, days: int = 14, today: dt.date | None = None) -> list[str]:
    """Token problems for doctor and the watchdog: tokens expiring within `days`, or tokens issued
    but none active (the server is then closed to every agent under require_token = "auto")."""
    toks = load(s)
    if not toks:
        return []
    today = today or dt.date.today()
    act = [t for t in toks if not t.get("revoked") and not _expired(t, today)]
    out = []
    if not act:
        out.append(f"{len(toks)} agent token(s) issued but none active: agents get 401 until a new token is "
                   "issued (intelkb agent-token add), or set [server] require_token = \"off\" to reopen")
    limit = today + dt.timedelta(days=days)
    soon = []
    for t in act:
        try:
            if t.get("expires") and dt.date.fromisoformat(str(t["expires"])[:10]) <= limit:
                soon.append(f"{t.get('id')} ({t.get('agent')}, {str(t['expires'])[:10]})")
        except ValueError:
            pass
    if soon:
        out.append(f"agent token(s) expiring within {days} days: {', '.join(soon)}")
    return out


def add(s, agent: str, scopes=None, days: int | None = None, rate_per_minute: float | None = None,
        clearance: str = "", compartments=None, note: str = "") -> tuple[str, dict]:
    """Issue a token; returns (token, record). The token itself is not stored."""
    agent = agent.strip()
    if not agent:
        raise ValueError("agent id is empty")
    sc = _list(scopes) if scopes else _list(s.get("agents.default_scopes", list(SCOPES)))
    bad = [x for x in sc if x not in SCOPES]
    if bad:
        raise ValueError(f"unknown scope(s) {bad}; scopes are {', '.join(SCOPES)}")
    days = int(s.get("agents.default_days", 90) if days is None else days)
    token = "ikb_" + _rand.token_urlsafe(30)
    today = dt.date.today()
    rec = {"id": "tok-" + _rand.token_hex(3), "agent": agent, "hash": _hash(token), "scopes": list(sc),
           "created": today.isoformat(), "expires": (today + dt.timedelta(days=days)).isoformat() if days > 0 else "",
           "rate_per_minute": float(s.get("agents.default_rate_per_minute", 0) if rate_per_minute is None
                                    else rate_per_minute),
           "clearance": clearance or "", "compartments": list(_list(compartments)), "revoked": False, "note": note}
    toks = load(s)
    toks.append(rec)
    save(s, toks)
    return token, rec


def revoke(s, ref: str) -> int:
    """Revoke by token id or agent id (all its tokens). Returns how many were revoked."""
    toks, n = load(s), 0
    for t in toks:
        if not t.get("revoked") and ref in (t.get("id"), t.get("agent")):
            t["revoked"] = True
            t["revoked_at"] = dt.date.today().isoformat()
            n += 1
    if n:
        save(s, toks)
    return n


def listing(s) -> list[dict]:
    out = []
    for t in load(s):
        state = "revoked" if t.get("revoked") else "expired" if _expired(t) else "active"
        out.append({k: t.get(k) for k in ("id", "agent", "scopes", "created", "expires", "rate_per_minute",
                                          "clearance", "compartments", "note")} | {"state": state})
    return out


def lookup(s, token: str) -> dict | None:
    """The record of a presented token (any state), or None."""
    if not token:
        return None
    h = _hash(token)
    for t in load(s):
        if hmac.compare_digest(str(t.get("hash", "")), h):
            return t
    return None


def identify(s, presented: str, shared_token: str | None, client: str = "") -> tuple[Identity | None, str]:
    """(identity, problem). identity None = a token was presented but is wrong, revoked or expired."""
    if not presented:
        return anonymous(s, client), ""
    if shared_token and hmac.compare_digest(presented.encode(), shared_token.encode()):
        return shared(s, client), ""
    rec = lookup(s, presented)
    if rec is None:
        return None, "unknown token"
    if rec.get("revoked"):
        return None, f"token {rec.get('id')} of {rec.get('agent')} is revoked"
    if _expired(rec):
        return None, f"token {rec.get('id')} of {rec.get('agent')} expired on {rec.get('expires')}"
    return Identity(str(rec.get("agent")), "agent", _list(rec.get("scopes") or list(SCOPES)), str(rec.get("id")),
                    float(rec.get("rate_per_minute") or 0), str(rec.get("clearance") or ""),
                    _list(rec.get("compartments")), client), ""


# ---- rate limit (token bucket per agent, in memory) -------------------------------------------
class RateLimiter:
    def __init__(self):
        self._b: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, per_minute: float, now: float | None = None) -> tuple[bool, float]:
        """(allowed, seconds to wait). per_minute <= 0 = unlimited. Bursts up to one minute's worth."""
        if not per_minute or per_minute <= 0:
            return True, 0.0
        now = time.monotonic() if now is None else now
        cap, rate = float(per_minute), float(per_minute) / 60.0
        with self._lock:
            tokens, last = self._b.get(key, (cap, now))
            tokens = min(cap, tokens + (now - last) * rate)
            if tokens >= 1:
                self._b[key] = (tokens - 1, now)
                return True, 0.0
            self._b[key] = (tokens, now)
            return False, (1 - tokens) / rate


def needed_scope(tool: str) -> str:
    return "propose" if tool in PROPOSE_TOOLS else "read"
