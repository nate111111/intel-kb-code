"""Profiles ([kb_profile]) and the MCP endpoint token."""
from __future__ import annotations

import asyncio

import httpx
import pytest

from intelkb import auth, config
from test_core import env  # noqa: F401  (shared fixture)


def _load(tmp_path, body: str = ""):
    p = tmp_path / "settings.toml"
    p.write_text(body, encoding="utf-8")
    return config.load(p)


def test_pilot_is_default_and_switches_features_off(tmp_path, monkeypatch):
    monkeypatch.delenv("INTELKB_PROFILE", raising=False)
    s = _load(tmp_path)
    assert s.get("kb_profile.name") == "pilot"
    assert s.get("synthesis.concepts") is False and s.get("synthesis.comparisons") is False
    assert s.get("synthesis.findings") is False and s.get("working_wiki.enabled") is False
    assert s.get("search.multi_query") == 1
    rep = dict(config.feature_report(s))
    assert rep["concept pages"] == "off" and rep["query rewrites"] == "1 per query"


def test_explicit_user_value_beats_profile(tmp_path, monkeypatch):
    monkeypatch.delenv("INTELKB_PROFILE", raising=False)
    s = _load(tmp_path, "[synthesis]\nconcepts = true\n")
    assert s.get("kb_profile.name") == "pilot"
    assert s.get("synthesis.concepts") is True          # set explicitly: wins
    assert s.get("synthesis.comparisons") is False      # not set: profile decides


def test_full_and_custom(tmp_path, monkeypatch):
    monkeypatch.delenv("INTELKB_PROFILE", raising=False)
    s = _load(tmp_path, '[kb_profile]\nname = "full"\n')
    assert s.get("synthesis.concepts") is True and s.get("working_wiki.enabled") is True
    assert s.get("search.multi_query") == 3
    # $INTELKB_PROFILE applies only when settings don't name a profile
    monkeypatch.setenv("INTELKB_PROFILE", "full")
    assert _load(tmp_path).get("kb_profile.name") == "full"
    assert _load(tmp_path, '[kb_profile]\nname = "custom"\n').get("kb_profile.name") == "custom"
    with pytest.raises(ValueError):
        _load(tmp_path, '[kb_profile]\nname = "nope"\n')


def test_findings_disabled_in_pilot(env, monkeypatch):
    from intelkb import synthesis
    s, kb, tmp = env
    kb.s.data.setdefault("synthesis", {})["findings"] = False
    kb.s.data["kb_profile"] = {"name": "pilot"}
    res = synthesis.propose_finding(kb, "agent-1", "T", "Q?", "Core Banking is owned by Finance IT.")
    assert res["ok"] is False and res["status"] == "disabled" and "pilot" in res["reason"]


# ---- MCP token ----------------------------------------------------------------------------

async def _ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
    await send({"type": "http.response.body", "body": b"ok"})


def _get(app, headers=None, client=("10.0.0.5", 1234)):
    async def go():
        t = httpx.ASGITransport(app=app, client=client)
        async with httpx.AsyncClient(transport=t, base_url="http://kb") as c:
            return await c.post("/mcp", headers=headers or {}, json={})
    return asyncio.run(go())


def test_token_required_when_env_set(monkeypatch):
    monkeypatch.setenv("INTELKB_MCP_TOKEN", "s3cret-token")
    s = config.load(overrides={})
    assert auth.token_mode(s)[0] == "on"
    app = auth.wrap(_ok_app, s)
    assert _get(app).status_code == 401
    assert _get(app, {"Authorization": "Bearer wrong"}).status_code == 401
    assert _get(app, {"Authorization": "Bearer s3cret-token"}).status_code == 200
    assert _get(app, {"X-API-Key": "s3cret-token"}).status_code == 200
    assert auth.client_headers(s) == {"Authorization": "Bearer s3cret-token"}


def test_token_off_and_required_without_env(monkeypatch):
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s = config.load(overrides={})
    assert auth.token_mode(s)[0] == "off"
    w = auth.wrap(_ok_app, s)
    assert _get(w).status_code == 200                                    # open: no token needed
    assert _get(w, {"Authorization": "Bearer anything"}).status_code == 200   # unknown token = anonymous
    s2 = config.load(overrides={"server": {"require_token": True}})
    assert auth.token_mode(s2)[0] == "error"
    with pytest.raises(SystemExit):
        auth.wrap(_ok_app, s2)
    monkeypatch.setenv("INTELKB_MCP_TOKEN", "x")
    s3 = config.load(overrides={"server": {"require_token": False}})
    assert auth.token_mode(s3)[0] == "off"


def test_allowed_hosts(monkeypatch):
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s = config.load(overrides={"server": {"allowed_hosts": ["10.0.0."]}})
    app = auth.wrap(_ok_app, s)
    assert _get(app, client=("10.0.0.7", 1)).status_code == 200
    assert _get(app, client=("192.168.1.2", 1)).status_code == 403


def test_real_server_app_needs_token(env, monkeypatch):
    """The actual MCP app (mcp 1.x or 2.x) behind the middleware: 401 without the token."""
    from intelkb import server
    s, kb, tmp = env
    monkeypatch.setenv("INTELKB_MCP_TOKEN", "abc123")
    srv = server.build(s)
    app = auth.wrap(server.http_app(srv, "streamable-http"), s)
    r = _get(app, {"Accept": "application/json, text/event-stream"})
    assert r.status_code == 401
