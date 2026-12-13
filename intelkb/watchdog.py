"""Watchdog and Windows service support (research I5).

`intelkb watchdog` checks, without a monitoring stack:
  - last success of each job (data/<kb>/last_success.json, written by nightly, poll and backup)
  - free disk space on the data drive (warn / fail thresholds)
  - the MCP server answers GET /health
  - a test question per KB (canary): a search that must find an expected text or id; at most once
    per [watchdog] canary_every_h
  - auth failures in the audit log during the last day
  - open wrong-fact reports
It writes logs/watchdog.json, prints one row per check, exits 1 on any FAIL and (optional) writes a
Windows Event Log entry. scripts\\register_tasks.ps1 -Watchdog runs it every hour.

`intelkb service-xml` writes the WinSW configuration for running the server as a Windows service
(scripts\\service.ps1 installs it; WinSW is bundled in offline\\tools). Off by default:
[service] mode = "task" keeps the scheduled task.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

JOBS = ("nightly", "poll", "backup")
MAX_AGE = {"nightly": "watchdog.nightly_max_age_h", "poll": "watchdog.poll_max_age_h",
           "backup": "watchdog.backup_max_age_h"}


# ---- last success ----------------------------------------------------------------------------------
def _marks_path(s, kb_name: str) -> Path:
    return s.kb_index(kb_name).parent / "last_success.json"


def mark(s, kb_name: str, job: str, detail: str = "") -> None:
    """Record that `job` finished well for this KB. Never raises."""
    try:
        p = _marks_path(s, kb_name)
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        d[job] = {"at": dt.datetime.now().isoformat(timespec="seconds"), "detail": detail[:200]}
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
        tmp.replace(p)
    except Exception:            # noqa: BLE001
        pass


def marks(s, kb_name: str) -> dict:
    try:
        return json.loads(_marks_path(s, kb_name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# ---- checks ------------------------------------------------------------------------------------------
def _row(state: str, what: str, detail: str) -> dict:
    return {"state": state, "check": what, "detail": detail}


def check_jobs(s, kb_name: str, now: dt.datetime | None = None) -> list[dict]:
    now = now or dt.datetime.now()
    out, m = [], marks(s, kb_name)
    for job in JOBS:
        limit = float(s.get(MAX_AGE[job], 0) or 0)
        if limit <= 0:
            continue
        at = (m.get(job) or {}).get("at")
        if not at:
            out.append(_row("WARN", f"{kb_name} {job}", "no success recorded yet"))
            continue
        age = (now - dt.datetime.fromisoformat(at)).total_seconds() / 3600
        out.append(_row("PASS" if age <= limit else "FAIL", f"{kb_name} {job}",
                        f"last success {at} ({age:.1f} h ago, limit {limit:g} h)"))
    return out


def check_disk(s) -> dict:
    root = s.resolve(s.get("workspace.root", "../data"))
    p = root if root.exists() else root.parent
    while not p.exists() and p != p.parent:
        p = p.parent
    u = shutil.disk_usage(p)
    pct = 100.0 * u.used / u.total if u.total else 0
    warn, fail = float(s.get("watchdog.disk_warn_pct", 70)), float(s.get("watchdog.disk_fail_pct", 85))
    st = "FAIL" if pct >= fail else "WARN" if pct >= warn else "PASS"
    return _row(st, "disk", f"{pct:.0f}% used on {p.anchor or p} ({u.free / 2**30:.1f} GB free; warn {warn:g}%, fail {fail:g}%)")


def check_server(s, get=None) -> dict | None:
    if not s.get("watchdog.check_server", True):
        return None
    url = s.get("watchdog.health_url", "") or f"http://127.0.0.1:{int(s.get('server.port', 8765))}/health"
    try:
        if get is None:
            import httpx
            r = httpx.get(url, timeout=10)
            ok, code = r.status_code == 200, r.status_code
        else:
            ok, code = get(url)
    except Exception as e:       # noqa: BLE001
        return _row("FAIL", "server", f"{url}: {type(e).__name__}: {e}")
    return _row("PASS" if ok else "FAIL", "server", f"{url}: HTTP {code}")


def _state_path(s) -> Path:
    return s.resolve(s.get("watchdog.status_file", "../logs/watchdog.json") or "../logs/watchdog.json")


def check_canary(s, kbs, force: bool = False) -> list[dict]:
    items = s.get("watchdog.canary", []) or []
    if not items:
        return [_row("SKIP", "test question", "none set ([[watchdog.canary]] kb / query / expect)")]
    try:
        prev = json.loads(_state_path(s).read_text(encoding="utf-8")).get("canary_at")
    except (OSError, ValueError):
        prev = None
    every = float(s.get("watchdog.canary_every_h", 24) or 24)
    if prev and not force and (dt.datetime.now() - dt.datetime.fromisoformat(prev)).total_seconds() < every * 3600:
        return [_row("SKIP", "test question", f"last run {prev} (every {every:g} h)")]
    by = {k.name: k for k in kbs}
    out = []
    for c in items:
        k = by.get(c.get("kb") or (kbs[0].name if kbs else ""))
        q, exp = str(c.get("query") or ""), str(c.get("expect") or "")
        if k is None or not q:
            out.append(_row("WARN", "test question", f"bad entry {c}"))
            continue
        try:
            res = k.searcher().search(q, int(c.get("top_k", 10) or 10), None, False)
            text = json.dumps(res.get("results", []), ensure_ascii=False, default=str)
            hit = exp.lower() in text.lower() if exp else bool(res.get("results"))
            out.append(_row("PASS" if hit else "FAIL", f"test question ({k.name})",
                            f"'{q[:60]}' -> {len(res.get('results', []))} hits; expected '{exp[:40]}' {'found' if hit else 'NOT found'}"))
        except Exception as e:   # noqa: BLE001
            out.append(_row("FAIL", f"test question ({k.name})", f"{type(e).__name__}: {e}"))
    out.append({"_canary_ran": True})
    return out


def check_audit(s) -> dict | None:
    from . import audit
    if not audit.enabled(s):
        return None
    r = audit.report(s, 1)
    lim = int(s.get("watchdog.max_auth_failures", 20) or 0)
    n = r["auth_failures"]
    return _row("WARN" if lim and n > lim else "PASS", "auth failures (24 h)",
                f"{n} (warn above {lim}); by client: {r['auth_failures_by_client'] or '-'}")


def check_tokens(s) -> dict | None:
    """WARN when agent tokens expire within 14 days, or were issued but none is active (agents.warnings)."""
    from . import agents
    if not agents.issued(s):
        return None
    w = agents.warnings(s)
    return _row("WARN" if w else "PASS", "agent tokens", "; ".join(w) if w else f"{len(agents.active(s))} active")


def check_reports(kb) -> dict:
    from . import reports
    n = len(reports.listing(kb))
    return _row("WARN" if n else "PASS", f"{kb.name} wrong-fact reports", f"{n} open (intelkb reports list)")


def run(s, kbs, canary: bool = False, get=None) -> dict:
    rows: list[dict] = []
    for k in kbs:
        rows += check_jobs(s, k.name)
    rows.append(check_disk(s))
    r = check_server(s, get)
    if r:
        rows.append(r)
    can = check_canary(s, kbs, force=canary)
    ran = any(x.get("_canary_ran") for x in can)
    rows += [x for x in can if "_canary_ran" not in x]
    r = check_audit(s)
    if r:
        rows.append(r)
    r = check_tokens(s)
    if r:
        rows.append(r)
    for k in kbs:
        rows.append(check_reports(k))
    ok = not any(x["state"] == "FAIL" for x in rows)
    st = {"at": dt.datetime.now().isoformat(timespec="seconds"), "ok": ok, "rows": rows}
    p = _state_path(s)
    try:
        prev = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        prev = {}
    st["canary_at"] = st["at"] if ran else prev.get("canary_at")
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    if not ok and s.get("watchdog.event_log", False):
        event_log("intel-kb watchdog: " + "; ".join(f"{x['check']}: {x['detail']}" for x in rows if x["state"] == "FAIL"))
    return st


def event_log(message: str) -> bool:
    """Windows Application log entry, source 'intel-kb' (registered once by scripts\\service.ps1, as admin)."""
    if not sys.platform.startswith("win"):
        return False
    msg = message.replace("'", "''")[:30000]
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"Write-EventLog -LogName Application -Source 'intel-kb' -EntryType Error -EventId 100 -Message '{msg}'"],
                           capture_output=True, timeout=60)
        return r.returncode == 0
    except Exception:            # noqa: BLE001
        return False


# ---- WinSW service ------------------------------------------------------------------------------------
def service_xml(s, root: Path) -> str:
    """WinSW 2.x configuration for the MCP server (no secrets: those come from env or Credential Manager)."""
    root = Path(root)
    sid = str(s.get("service.name", "intelkb-server") or "intelkb-server")
    py = root / ".venv" / "Scripts" / "python.exe"
    runner = root / "scripts" / "run_hidden.py"
    e = lambda x: escape(str(x))                                 # noqa: E731
    return f"""<!-- Generated by `intelkb service-xml`; installed by scripts\\service.ps1. No secrets in this file. -->
<service>
  <id>{e(sid)}</id>
  <name>intel-kb MCP server ({e(sid)})</name>
  <description>intel-kb knowledge base MCP endpoint for research agents.</description>
  <executable>{e(py)}</executable>
  <arguments>"{e(runner)}" serve</arguments>
  <workingdirectory>{e(root)}</workingdirectory>
  <env name="PYTHONUTF8" value="1"/>
  <env name="HF_HUB_OFFLINE" value="1"/>
  <startmode>Automatic</startmode>
  <delayedAutoStart>true</delayedAutoStart>
  <onfailure action="restart" delay="10 sec"/>
  <onfailure action="restart" delay="30 sec"/>
  <onfailure action="restart" delay="2 min"/>
  <resetfailure>1 hour</resetfailure>
  <stoptimeout>30 sec</stoptimeout>
  <logpath>{e(root / 'logs' / 'service')}</logpath>
  <log mode="roll-by-size">
    <sizeThreshold>10240</sizeThreshold>
    <keepFiles>5</keepFiles>
  </log>
</service>
"""
