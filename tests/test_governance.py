"""Governance, security and operations (research I1-I7): per-agent tokens and scopes, audit log,
permission labels, two-tier deletion and holds, retention, wrong-fact reports, watchdog, service
config and the secrets store. Everything is open by default."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import subprocess
import sys
import types

import pytest

from intelkb import access, agents, audit, auth, config, guard, lifecycle, reports, secrets, server, watchdog
from test_mcp_limits import _env
from test_profiles import _get, _ok_app
from test_review import _call


def _gov(tmp_path, extra: dict | None = None):
    """Plain settings with tokens and audit under tmp_path."""
    over = {"agents": {"tokens_file": str(tmp_path / "tokens.json")},
            "audit": {"dir": str(tmp_path / "audit")}}
    for k, v in (extra or {}).items():
        over.setdefault(k, {}).update(v)
    return config.load(overrides=over)


GOV = ('[agents]\ntokens_file = "{t}/tokens.json"\n[audit]\ndir = "{t}/audit"\n')


def _kbenv(tmp_path, monkeypatch, extra="", agents_extra=""):
    gov = GOV.format(t=tmp_path.as_posix()).replace("[audit]", agents_extra + "[audit]")
    return _env(tmp_path, monkeypatch, gov + extra)


@pytest.fixture(autouse=True)
def _reset_identity():
    tok = agents.CURRENT.set(None)
    guard.LIMITER._b.clear()
    yield
    agents.CURRENT.reset(tok)


# ---- I1: tokens, scopes, rate limit, audit ---------------------------------------------------------
def test_tokens_hashed_expiry_revoke(tmp_path, monkeypatch):
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s = _gov(tmp_path)
    assert auth.token_mode(s)[0] == "off"                     # open by default
    tok, rec = agents.add(s, "t3-lead", "read", days=30)
    raw = (tmp_path / "tokens.json").read_text(encoding="utf-8")
    assert tok not in raw and rec["hash"] in raw and tok.startswith("ikb_")
    ident, _ = agents.identify(s, tok, None)
    assert ident.agent == "t3-lead" and ident.scopes == ("read",) and ident.kind == "agent"
    assert agents.identify(s, "wrong", None)[0] is None
    assert auth.token_mode(s)[0] == "on"                      # an active agent token: auto requires tokens
    with pytest.raises(ValueError):
        agents.add(s, "x", "delete")
    tok2, rec2 = agents.add(s, "old", days=1)
    data = json.loads((tmp_path / "tokens.json").read_text(encoding="utf-8"))
    for t in data["tokens"]:
        if t["id"] == rec2["id"]:
            t["expires"] = "2020-01-01"
    (tmp_path / "tokens.json").write_text(json.dumps(data), encoding="utf-8")
    ident, why = agents.identify(s, tok2, None)
    assert ident is None and "expired" in why
    assert agents.revoke(s, "t3-lead") == 1
    assert agents.identify(s, tok, None)[0] is None
    assert {t["state"] for t in agents.listing(s)} == {"revoked", "expired"}
    assert auth.token_mode(s)[0] == "on"                      # nothing active, but issued: stays closed
    assert "none of the 2 issued" in auth.token_mode(s)[1]
    s_off = _gov(tmp_path, {"server": {"require_token": "off"}})
    assert auth.token_mode(s_off)[0] == "off"                 # only an explicit "off" reopens


def test_running_server_closes_on_first_token_and_stays_closed(tmp_path, monkeypatch):
    """require_token = auto is decided per request: the first agent token closes a running server, and
    expiring or revoking every token does not reopen it (also not after a restart)."""
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s = _gov(tmp_path)
    w = auth.wrap(_ok_app, s)                                  # started open
    assert _get(w).status_code == 200
    tok, rec = agents.add(s, "analyst-1")
    assert _get(w).status_code == 401                          # same running app, now closed
    assert _get(w, {"Authorization": f"Bearer {tok}"}).status_code == 200
    data = json.loads((tmp_path / "tokens.json").read_text(encoding="utf-8"))
    data["tokens"][0]["expires"] = "2020-01-01"
    (tmp_path / "tokens.json").write_text(json.dumps(data), encoding="utf-8")
    assert _get(w).status_code == 401                          # expired: still closed
    assert _get(w, {"Authorization": f"Bearer {tok}"}).status_code == 401
    assert _get(auth.wrap(_ok_app, s)).status_code == 401      # "restart": still closed
    agents.revoke(s, "analyst-1")
    assert _get(auth.wrap(_ok_app, s)).status_code == 401
    s_off = _gov(tmp_path, {"server": {"require_token": "off"}})
    assert _get(auth.wrap(_ok_app, s_off)).status_code == 200  # owner reopens explicitly
    s_false = _gov(tmp_path, {"server": {"require_token": False}})
    assert _get(auth.wrap(_ok_app, s_false)).status_code == 200


def test_token_warnings_doctor_and_watchdog(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s = _gov(tmp_path)
    assert agents.warnings(s) == [] and watchdog.check_tokens(s) is None
    tok, rec = agents.add(s, "t3-lead", days=90)
    assert agents.warnings(s) == [] and watchdog.check_tokens(s)["state"] == "PASS"
    agents.add(s, "soon", days=10)
    w = agents.warnings(s)
    assert len(w) == 1 and "within 14 days" in w[0] and "soon" in w[0]
    assert watchdog.check_tokens(s)["state"] == "WARN"
    agents.revoke(s, "t3-lead")
    agents.revoke(s, "soon")
    w = agents.warnings(s)
    assert len(w) == 1 and "none active" in w[0]
    assert watchdog.check_tokens(s)["state"] == "WARN"
    from intelkb import doctor
    doctor._governance_rows(s)
    assert "[WARN] agent tokens" in capsys.readouterr().out


def test_middleware_open_default_agent_tokens_and_health(tmp_path, monkeypatch):
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s = _gov(tmp_path)
    seen = []

    async def app(scope, receive, send):
        seen.append(agents.CURRENT.get())
        await _ok_app(scope, receive, send)

    assert _get(auth.wrap(app, s)).status_code == 200 and seen[-1].kind == "anonymous"
    tok, _ = agents.add(s, "analyst-1")
    w = auth.wrap(app, s)
    assert _get(w).status_code == 401                          # now required
    assert _get(w, {"Authorization": f"Bearer {tok}"}).status_code == 200 and seen[-1].agent == "analyst-1"
    assert _get(w, {"X-API-Key": tok}).status_code == 200
    import httpx

    async def health():
        t = httpx.ASGITransport(app=w, client=("10.0.0.5", 1))
        async with httpx.AsyncClient(transport=t, base_url="http://kb") as c:
            return await c.get("/health")
    r = asyncio.run(health())
    assert r.status_code == 200 and r.json()["ok"] is True       # no token needed, no data
    fails = [x for x in audit.read(s) if x["event"] == "auth_failure"]
    assert fails and fails[0]["client"] == "10.0.0.5" and tok not in json.dumps(fails)


def test_scopes_rate_limit_and_audit_on_tools(tmp_path, monkeypatch):
    s, kb = _kbenv(tmp_path, monkeypatch, agents_extra='anonymous_scopes = ["read"]\n')
    srv = server.build(s)
    ff = _call(srv, "find_facts", {"limit": 5})
    fids = [x["id"] for x in ff if "id" in x]
    assert fids
    with pytest.raises(Exception) as ei:                      # read-only anonymous callers cannot propose
        asyncio.run(srv.call_tool("report_wrong_fact", {"agent": "a", "fact_id": fids[0], "problem": "x"}))
    assert "scope" in str(ei.value)
    ident = agents.Identity("t3-lead", "agent", ("read", "propose"), "tok-1", rate_per_minute=2)
    agents.CURRENT.set(ident)
    _call(srv, "list_kbs", {})
    _call(srv, "list_kbs", {})
    with pytest.raises(Exception) as ei:
        asyncio.run(srv.call_tool("list_kbs", {}))
    assert "rate limit" in str(ei.value)
    rows = [r for r in audit.read(s) if r["event"] == "tool"]
    first = next(r for r in rows if r["tool"] == "find_facts")
    assert set(fids) <= set(first["fact_ids"]) and first["agent"] == "anonymous" and "args" not in first
    assert any(r["tool"] == "report_wrong_fact" and not r["ok"] and r["error"].startswith("denied") for r in rows)
    assert any(r["agent"] == "t3-lead" and r["token_id"] == "tok-1" for r in rows)
    v = audit.verify(s)
    assert v["ok"] and v["lines"] >= len(rows)
    rep = audit.report(s, 1)
    assert rep["agents"]["t3-lead"]["denied"] == 1 and rep["agents"]["anonymous"]["denied"] == 1
    # tampering is found
    f = sorted((tmp_path / "audit").glob("audit-*.jsonl"))[-1]
    lines = f.read_text(encoding="utf-8").splitlines()
    f.write_text("\n".join(lines[:1] + lines[2:]) + "\n", encoding="utf-8")
    assert not audit.verify(s)["ok"]


def test_identity_reaches_tools_over_real_http(tmp_path, monkeypatch):
    """The caller set by the middleware is the caller the tool sees (mcp streamable HTTP, uvicorn)."""
    import socket
    import threading
    import time

    import uvicorn
    s, kb = _kbenv(tmp_path, monkeypatch)
    tok, _ = agents.add(s, "http-agent")
    srv = server.build(s)
    sock = socket.socket(); sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]; sock.close()
    app = auth.wrap(server.http_app(srv, "streamable-http", "127.0.0.1", port), s)
    us = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    th = threading.Thread(target=us.run, daemon=True)
    th.start()
    for _ in range(100):
        if us.started:
            break
        time.sleep(0.1)
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client
        from mcp.shared._httpx_utils import create_mcp_http_client

        async def go():
            hc = create_mcp_http_client(headers={"Authorization": f"Bearer {tok}"})
            async with streamable_http_client(f"http://127.0.0.1:{port}/mcp", http_client=hc) as st:
                async with ClientSession(st[0], st[1]) as cs:
                    await cs.initialize()
                    await cs.call_tool("list_kbs", {})
        asyncio.run(go())
    finally:
        us.should_exit = True
        th.join(10)
    rows = [r for r in audit.read(s) if r.get("tool") == "list_kbs"]
    assert rows and rows[-1]["agent"] == "http-agent" and rows[-1]["kind"] == "agent"


# ---- I4: labels -------------------------------------------------------------------------------------
def test_labels_inherit_strictest_and_filter_when_enforced(tmp_path, monkeypatch):
    s, kb = _kbenv(tmp_path, monkeypatch)
    sids = kb.registry.all_ids()
    access.set_label(kb, sids[0], "confidential", ["ops"], "Dana")
    kb.reload()
    hit = None
    for e in kb.store.all():
        for f in e.facts:
            if any(x["cite"].startswith(sids[0]) for x in f.get("evidence") or []):
                hit = f["id"]
    assert hit
    lab = access.fact_label(kb, hit)
    assert lab["classification"] == "confidential" and lab["compartments"] == ["ops"] and "Dana" in lab["owner"]
    srv = server.build(s)                                       # enforce = false: everything visible
    assert hit in json.dumps(_call(srv, "find_facts", {"limit": 50}))
    s2 = config.load(s.base_dir / "settings.toml", overrides={"access": {"enforce": True}})
    srv2 = server.build(s2)
    assert hit not in json.dumps(_call(srv2, "find_facts", {"limit": 50}))
    with pytest.raises(Exception) as ei:
        asyncio.run(srv2.call_tool("explain_fact", {"fact_id": hit}))
    assert "restricted" in str(ei.value)
    agents.CURRENT.set(agents.Identity("boss", "agent", ("read",), clearance="secret", compartments=("ops",)))
    assert hit in json.dumps(_call(srv2, "find_facts", {"limit": 50}))
    agents.CURRENT.set(agents.Identity("no-ops", "agent", ("read",), clearance="secret"))
    assert hit not in json.dumps(_call(srv2, "find_facts", {"limit": 50}))   # missing compartment
    (kb.repo_path / "sources" / sids[1] / "source.yaml").write_text(
        (kb.repo_path / "sources" / sids[1] / "source.yaml").read_text(encoding="utf-8") + "classification: top\n",
        encoding="utf-8")
    assert any(i["item"] == sids[1] for i in access.check(kb))


def test_label_rules_at_ingest(tmp_path):
    s = config.load(overrides={"access": {"label_rules": [{"path_glob": "*/hr/*", "classification": "restricted",
                                                           "compartments": ["hr"]}],
                                          "default_classification": ""}})
    assert access.ingest_labels(s, {"path": "C:\\share\\hr\\a.docx"}) == {"classification": "restricted",
                                                                           "compartments": ["hr"]}
    assert access.ingest_labels(s, {"path": "C:/share/x.docx"}) == {}


# ---- I3: holds, retract, purge, retention --------------------------------------------------------------
def test_hold_retract_purge(tmp_path, monkeypatch):
    s, kb = _kbenv(tmp_path, monkeypatch)
    sid = kb.registry.all_ids()[0]
    h = lifecycle.add_hold(kb, "case 17", "Nate", sources=[sid])
    assert lifecycle.held(kb, sid)["id"] == h["id"]
    assert not lifecycle.plan_purge(kb, sid)["ok"]
    # Tier A as a merge request branch; main unchanged
    res = lifecycle.retract(kb, [sid], "wrong document", "Nate")
    assert res["branch"].startswith("retract/") and res["plan"][0]["facts"]
    assert kb.registry.record(sid).get("status") != "retracted"
    out = subprocess.run(["git", "-C", str(tmp_path / "remote.git"), "show", f"{res['branch']}:sources/{sid}/source.yaml"],
                         capture_output=True, text=True)
    assert "status: retracted" in out.stdout
    # merge it (as a reviewer would) and check search drops it
    g = kb.git
    g.git("fetch", "origin", res["branch"])
    g.git("merge", "--no-edit", f"origin/{res['branch']}")
    kb.reload()
    kb.index.sync(kb.repo_path, kb.store)
    hits = kb.searcher().search("Payments Gateway depends on Core Banking", 20, ["document"], False)["results"]
    assert all(r.get("source_id") != sid for r in hits)
    plan = lifecycle.plan_purge(kb, sid)
    assert not plan["ok"] and "hold" in plan["problems"][0]            # still on hold
    assert lifecycle.remove_hold(kb, h["id"], "Nate")
    plan = lifecycle.purge(kb, sid, "erasure request 5", "Nate", execute=False)
    assert plan["ok"] and not plan["executed"] and f"sources/{sid}/" in plan["repo_paths"]
    assert any("filter-repo" in c for c in plan["history_commands"])
    done = lifecycle.purge(kb, sid, "erasure request 5", "Nate", execute=True)
    assert done["executed"] and not (kb.repo_path / "sources" / sid).exists()
    reg = (kb.repo_path / "governance" / "erasures.jsonl").read_text(encoding="utf-8")
    assert sid in reg and "Payments" not in reg                        # no content in the register
    assert (s.kb_index(kb.name).parent / f"purge-{sid}.txt").exists()


def test_retention_due_skips_holds(tmp_path, monkeypatch):
    s, kb = _kbenv(tmp_path, monkeypatch, '\n[retention]\ndefault_class = "short"\n[retention.classes]\nshort = 1\n')
    ids = kb.registry.all_ids()
    lifecycle.add_hold(kb, "keep", "Nate", sources=[ids[0]])
    later = dt.date.today() + dt.timedelta(days=5)
    rows = lifecycle.due(kb, later)
    assert {r["source"] for r in rows} == set(ids)
    assert next(r for r in rows if r["source"] == ids[0])["hold"]
    assert lifecycle.due(kb) == []                                     # not yet expired today


# ---- I6: wrong-fact reports ------------------------------------------------------------------------------
def test_report_wrong_fact_tool_and_close(tmp_path, monkeypatch):
    s, kb = _kbenv(tmp_path, monkeypatch, '\n[reports]\nmark_needs_recheck = true\n')
    srv = server.build(s)
    fid = next(x["id"] for x in _call(srv, "find_facts", {"limit": 5}) if "id" in x)
    bad = _call(srv, "report_wrong_fact", {"agent": "a1", "fact_id": "f-00000000", "problem": "x"})
    assert not bad["ok"] and "f-1a2b3c4d" in bad["reason"]
    r = _call(srv, "report_wrong_fact", {"agent": "a1", "fact_id": fid, "problem": "owner changed in 2026",
                                          "quote": "Core Banking is owned by Finance IT."})
    assert r["ok"] and r["report"].startswith("r-")
    kb.reload()
    assert kb.store.find_fact(fid)[1]["status"] == "needs_recheck"
    rows = reports.listing(kb)
    assert rows[0]["fact_id"] == fid and rows[0]["evidence"]["quote_ok"]
    assert any("Wrong-fact reports (1 open" in x for x in reports.digest_lines(kb))
    assert reports.close(kb, rows[0]["id"], "checked, still true", "Nate")
    assert reports.listing(kb) == [] and reports.listing(kb, "closed")


# ---- I5: watchdog, service ----------------------------------------------------------------------------------
def test_watchdog_rows(tmp_path, monkeypatch):
    s, kb = _kbenv(tmp_path, monkeypatch, f'''
[watchdog]
status_file = "{tmp_path.as_posix()}/wd.json"
disk_warn_pct = 0
disk_fail_pct = 101
[[watchdog.canary]]
query = "Core Banking owner"
expect = "Finance IT"
''')
    st = watchdog.run(s, [kb], get=lambda url: (False, 503))
    by = {r["check"]: r for r in st["rows"]}
    assert by["t nightly"]["state"] == "WARN" and by["server"]["state"] == "FAIL" and not st["ok"]
    assert by["disk"]["state"] == "WARN"
    assert by["test question (t)"]["state"] == "PASS"
    watchdog.mark(s, "t", "nightly")
    watchdog.mark(s, "t", "poll")
    st = watchdog.run(s, [kb], get=lambda url: (True, 200))
    by = {r["check"]: r for r in st["rows"]}
    assert by["t nightly"]["state"] == "PASS" and st["ok"]
    assert by["test question"]["state"] == "SKIP"                  # ran less than canary_every_h ago
    old = (dt.datetime.now() - dt.timedelta(hours=40)).isoformat(timespec="seconds")
    assert watchdog.check_jobs(s, "t", dt.datetime.fromisoformat(old) + dt.timedelta(hours=80))[0]["state"] == "FAIL"


def test_service_xml(tmp_path):
    s = config.load(overrides={"service": {"name": "kb&svc"}})
    x = watchdog.service_xml(s, tmp_path / "a b")
    import xml.etree.ElementTree as ET
    root = ET.fromstring(x.split("-->", 1)[1])
    assert root.findtext("id") == "kb&svc"
    assert root.findtext("executable").endswith("python.exe") and "serve" in root.findtext("arguments")
    assert root.find("onfailure").get("action") == "restart"
    assert "password" not in x.lower()


# ---- I7: secrets --------------------------------------------------------------------------------------------
def test_secrets_env_and_keyring(monkeypatch):
    vault = {}
    fake = types.SimpleNamespace(get_password=lambda svc, n: vault.get((svc, n)),
                                 set_password=lambda svc, n, v: vault.__setitem__((svc, n), v),
                                 delete_password=lambda svc, n: vault.pop((svc, n)),
                                 get_keyring=lambda: object())
    monkeypatch.setitem(sys.modules, "keyring", fake)
    monkeypatch.setenv("INTELKB_LLM_KEY", "from-env")
    s = config.load(overrides={"llm": {"api_key_env": "INTELKB_LLM_KEY"}})
    assert s.secret("llm.api_key_env") == "from-env" and secrets.where(s, "INTELKB_LLM_KEY") == "env"
    s2 = config.load(overrides={"llm": {"api_key_env": "INTELKB_LLM_KEY"}, "secrets": {"store": "keyring"}})
    assert s2.secret("llm.api_key_env") is None                     # keyring only: env ignored
    secrets.set_secret(s2, "INTELKB_LLM_KEY", "from-vault")
    assert s2.secret("llm.api_key_env") == "from-vault" and secrets.where(s2, "INTELKB_LLM_KEY") == "keyring"
    s3 = config.load(overrides={"secrets": {"store": "keyring_then_env"}})
    assert secrets.get(s3, "INTELKB_LLM_KEY") == "from-vault"
    assert secrets.delete_secret(s3, "INTELKB_LLM_KEY") and secrets.get(s3, "INTELKB_LLM_KEY") == "from-env"


def test_cli_agent_token_shown_once(tmp_path, capsys, monkeypatch):
    from intelkb import cli
    st = tmp_path / "settings.toml"
    st.write_text(GOV.format(t=tmp_path.as_posix()), encoding="utf-8")
    assert cli.main(["--settings", str(st), "agent-token", "add", "t3-lead", "--scopes", "read", "--days", "7"]) == 0
    out = capsys.readouterr().out
    tok = next(w for w in out.split() if w.startswith("ikb_"))
    assert tok not in (tmp_path / "tokens.json").read_text(encoding="utf-8")
    assert cli.main(["--settings", str(st), "agent-token", "revoke", "t3-lead"]) == 0
    assert cli.main(["--settings", str(st), "audit", "verify"]) == 0
    events = [r for r in audit.read(config.load(st)) if r["event"] == "admin"]
    assert [e["what"] for e in events] == ["token_issued", "token_revoked"] and tok not in json.dumps(events)


def test_pointer_tokens_come_from_the_secrets_store(tmp_path, monkeypatch):
    """[server] pointer_tokens_env is read through secrets.get, so the Windows keyring works too."""
    monkeypatch.delenv("PTR_TOKENS", raising=False)
    s = _gov(tmp_path, {"server": {"pointer_tokens_env": "PTR_TOKENS"}, "secrets": {"store": "keyring"}})
    monkeypatch.setattr(secrets, "from_vault", lambda s_, name: "p1, p2" if name == "PTR_TOKENS" else None)
    assert auth.pointer_tokens(s) == ["p1", "p2"]
