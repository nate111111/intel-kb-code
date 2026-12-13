"""Soak test: the same server under repeated load rounds, with the nightly run and the poll in
between, to find leaks and growth. Each round's results are saved as soon as it ends, so a pause
or a stopped session loses at most one round.

    python -m stress.soak --kb-workdir W [--rounds 6] [--round-minutes 20] [--agents 10]

Per round: server RSS / handles / threads, log sizes, LanceDB version count, disk use of the
workdir, and the load summary (stress.load). A leak is flagged when, after the warm-up round,
RSS grows more than 10% per round.
The orchestrator (S4) calls run_soak(cfg) -> dict.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

from .load import Cfg, Server, _cli, check_auth, findings, init_tiny_kb, prime, proc_stats, run_agents

LEAK_PCT = 10.0


def _dir_size(p: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(p):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def _lance_versions(data: Path) -> dict:
    out = {}
    for vd in data.rglob("_versions"):
        out[vd.parent.name] = sum(1 for _ in vd.glob("*.manifest"))
    return out


def _log_sizes(paths: list[Path]) -> dict:
    out = {}
    for base in paths:
        if base.is_file():
            out[base.name] = base.stat().st_size
        elif base.is_dir():
            for f in base.rglob("*.log"):
                out[str(f.relative_to(base))] = f.stat().st_size
            for f in base.rglob("log.md"):
                out[str(f.relative_to(base))] = f.stat().st_size
    return out


def _data_root(settings: Path) -> Path:
    from intelkb import config
    s = config.load(settings)
    return Path(s.kb_repo(s.kb_names()[0])).parents[1]


def measure(server: Server, workdir: Path, data: Path, results: Path) -> dict:
    return {"at": dt.datetime.now().isoformat(timespec="seconds"),
            "server": proc_stats(server.proc.pid) if server.alive() else {"dead": True},
            "disk_mb": round(_dir_size(workdir) / 2**20, 1),
            "data_mb": round(_dir_size(data) / 2**20, 1) if data.exists() else None,
            "lance_versions": _lance_versions(data) if data.exists() else {},
            "logs": _log_sizes([results / "server.log", data])}


def run_soak(cfg: dict | Cfg) -> dict:
    extra = dict(cfg) if isinstance(cfg, dict) else {}
    rounds = int(extra.pop("rounds", 6))
    round_minutes = float(extra.pop("round_minutes", 20))
    c = Cfg.of(extra)
    from . import load as _load
    _load.PROFILE = c.profile
    if c.init or not c.settings.exists():
        c.settings = init_tiny_kb(c.kb_workdir)
    data = _data_root(c.settings)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    outdir = c.results / f"soak-{stamp}"
    outdir.mkdir(parents=True, exist_ok=True)
    srv = Server(c.settings, c.token, outdir / "server.log", c.port).start()
    rows, flags = [], []
    try:
        auth = check_auth(srv.url, c.token)
        base = measure(srv, c.kb_workdir, data, outdir)
        for i in range(1, rounds + 1):
            pool = prime(c.settings, c.corpus, c.seed + i)       # picks up facts added by earlier rounds
            summ = run_agents(srv, c, pool, round_minutes * 60)
            summ["findings"] = findings(summ)
            between = {}
            for kind, args in (("nightly", ["nightly", "--all", "--ignore-window"]), ("poll", ["poll", "--all"])):
                t = time.time()
                r = _cli(c.settings, *args, timeout=3600)
                between[kind] = {"code": r.returncode, "secs": round(time.time() - t, 1),
                                 "tail": (r.stderr or r.stdout)[-300:] if r.returncode else ""}
            m = measure(srv, c.kb_workdir, data, outdir)
            row = {"round": i, "load": {k: summ[k] for k in ("calls", "throughput_per_s", "errors_total",
                                                              "transport_errors", "secs", "proposals", "findings")},
                   "tools_p95_ms": {t: d["p95_ms"] for t, d in summ["tools"].items()},
                   "max_chars": max((d["max_chars"] for d in summ["tools"].values()), default=0),
                   "between": between, "after": m}
            rows.append(row)
            (outdir / f"round-{i:02d}.json").write_text(json.dumps(row, indent=1, ensure_ascii=False, default=str),
                                                        encoding="utf-8")
            if not srv.alive():
                flags.append(f"FAIL server died in round {i} (exit {srv.proc.returncode})")
                break
    finally:
        code = srv.stop()
    flags += leak_flags(rows)
    out = {"rounds": len(rows), "round_minutes": round_minutes, "agents": c.agents, "auth": auth,
           "baseline": base, "rows": rows, "server_exit": code, "findings": flags,
           "ok": not any(f.startswith("FAIL") for f in flags)}
    (outdir / "soak.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    (outdir / "soak.md").write_text(to_md_soak(out), encoding="utf-8")
    out["result_dir"] = str(outdir)
    return out


def leak_flags(rows: list[dict]) -> list[str]:
    """After the warm-up round: >10% RSS growth per round, steadily growing handles/threads."""
    out = []
    rss = [(r["round"], (r["after"]["server"] or {}).get("rss_mb")) for r in rows]
    rss = [(i, v) for i, v in rss if v]
    for (i0, a), (i1, b) in zip(rss[1:], rss[2:]):
        if a and (b - a) / a * 100 > LEAK_PCT:
            out.append(f"WARN possible leak: server RSS {a} -> {b} MB from round {i0} to {i1} (> {LEAK_PCT}%)")
    for key in ("handles", "threads"):
        vals = [(r["after"]["server"] or {}).get(key) for r in rows[1:]]
        vals = [v for v in vals if isinstance(v, int)]
        if len(vals) >= 3 and all(b > a for a, b in zip(vals, vals[1:])) and vals[-1] > vals[0] * 1.5:
            out.append(f"WARN {key} grow every round: {vals}")
    for r in rows:
        for f in r["load"].get("findings") or []:
            if f.startswith("FAIL"):
                out.append(f"FAIL round {r['round']}: {f[5:]}")
        for k, b in r["between"].items():
            if b["code"] != 0:
                out.append(f"WARN round {r['round']}: {k} between rounds exited {b['code']}: {b['tail'][-120:]}")
    return out


def to_md_soak(out: dict) -> str:
    L = ["## Soak", "", f"{out['rounds']} rounds of {out['round_minutes']} min with {out['agents']} agents; "
         f"nightly + poll between rounds.", "",
         "| Round | Calls | Errors | Server RSS MB | Handles | Threads | Data MB | Lance versions | Nightly s |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in out["rows"]:
        s = r["after"]["server"] or {}
        L.append(f"| {r['round']} | {r['load']['calls']} | {r['load']['errors_total']} | {s.get('rss_mb')} | "
                 f"{s.get('handles')} | {s.get('threads')} | {r['after']['data_mb']} | "
                 f"{sum(r['after']['lance_versions'].values())} | {r['between']['nightly']['secs']} |")
    L += ["", "Findings:" if out["findings"] else "Findings: none."] + [f"- {f}" for f in out["findings"]]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m stress.soak")
    ap.add_argument("--kb-workdir", required=True)
    ap.add_argument("--settings")
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--round-minutes", type=float, default=20)
    ap.add_argument("--agents", type=int, default=10)
    ap.add_argument("--token", default="stress-token-0123456789")
    ap.add_argument("--corpus")
    ap.add_argument("--results")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--no-writers", action="store_true", help="no nightly/poll during rounds (only between)")
    ap.add_argument("--profile")
    a = ap.parse_args(argv)
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = run_soak({"kb_workdir": a.kb_workdir, "settings": a.settings, "rounds": a.rounds,
                    "round_minutes": a.round_minutes, "agents": a.agents, "token": a.token, "corpus": a.corpus,
                    "results": a.results, "init": a.init, "writers": not a.no_writers, "profile": a.profile})
    print(to_md_soak(out))
    print("results:", out["result_dir"])
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
