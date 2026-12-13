"""RESULTS/report.md from the phase files of a stress run. Short and plain: read on a phone.

    python -m stress.report RESULTS
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ORDER = ["corpus", "baseline", "invariants", "balanced", "http", "faults", "load", "soak", "restore", "final"]
WHAT = {"corpus": "documents and truth file", "baseline": "ingest, review merges, poll (shadow preset)",
        "invariants": "guarantees checked on the baseline KB", "balanced": "AI-approval preset",
        "http": "LLM over HTTP (fake server)", "faults": "failure injection", "load": "many agents at once",
        "soak": "long running, in rounds", "restore": "backup and restore", "final": "guarantees after everything"}


def _load(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _cell(x) -> str:
    return str(x).replace("|", "/").replace("\n", " ")[:160]


def _results_of(d: dict) -> list[dict]:
    """Invariant-style results inside any phase file (ours or another module's)."""
    out = []
    for k in ("results", "checks", "scenarios"):
        v = d.get(k)
        if isinstance(v, list):
            out += [r for r in v if isinstance(r, dict)]
    for r in d.get("rounds", []) if isinstance(d.get("rounds"), list) else []:
        out += _results_of(r)
    return out


def _bugs(phases: dict) -> list[str]:
    bugs = []
    for ph, d in phases.items():
        if not d:
            continue
        if d.get("error"):
            bugs.append(f"{ph}: phase crashed: {d['error']}" + (f" ({d['traceback'][-1]})" if d.get("traceback") else ""))
        for r in _results_of(d):
            if str(r.get("status", "")).upper() == "FAIL":
                ex = (r.get("examples") or [r.get("note") or ""])[0]
                bugs.append(f"{ph}: {r.get('name') or r.get('scenario') or r.get('check')}: {_cell(ex)}")
        for b in d.get("bugs", []) if isinstance(d.get("bugs"), list) else []:
            bugs.append(f"{ph}: {_cell(b)}")
    return list(dict.fromkeys(bugs))


def _verdict(phases: dict) -> str:
    st = [str((d or {}).get("status", "?")).upper() for d in phases.values() if d]
    if not st:
        return "NOT RUN"
    if "FAIL" in st:
        return "FAIL"
    return "PASS" if all(s in ("PASS", "SKIP", "INFO", "WARN") for s in st) else "INCOMPLETE"


def build(out: Path) -> str:
    out = Path(out)
    phases = {ph: _load(out / f"{ph}.json") for ph in ORDER}
    L = ["# Stress test report", ""]
    corpus = phases.get("corpus") or {}
    verdict = _verdict(phases)
    bugs = _bugs(phases)
    L += [f"**Verdict: {verdict}.** " + (f"{len(bugs)} problems found." if bugs else "No guarantee broken."), ""]
    if corpus:
        L += [f"Corpus: {corpus.get('files')} files ({_cell(corpus.get('formats'))}), languages {_cell(corpus.get('languages'))}, "
              f"{corpus.get('truth_facts')} planted facts, {corpus.get('questions')} questions. Generator: {corpus.get('generator')}.", ""]
    L += ["## Phases", "", "| Phase | What | Result | Time |", "| --- | --- | --- | --- |"]
    for ph in ORDER:
        d = phases.get(ph)
        if not d:
            L.append(f"| {ph} | {WHAT[ph]} | not run | |")
            continue
        note = d.get("note") or d.get("error") or ""
        L.append(f"| {ph} | {WHAT[ph]} | {d.get('status', '?')}{' - ' + _cell(note) if note else ''} | {d.get('seconds', '')} s |")
    L.append("")

    # invariants
    for ph in ("invariants", "balanced", "final"):
        d = phases.get(ph)
        if not d or not d.get("results"):
            continue
        L += [f"## Guarantees ({ph})", "", "| Check | Result | Numbers |", "| --- | --- | --- |"]
        for r in d["results"]:
            nums = ", ".join(f"{k} {v}" for k, v in list((r.get("counts") or {}).items())[:6])
            L.append(f"| {_cell(r['name'])} | {r['status']} | {_cell(nums)} |")
        bad = [r for r in d["results"] if r["status"] in ("FAIL", "WARN") and (r.get("examples") or r.get("note"))]
        for r in bad:
            L.append("")
            L.append(f"- **{r['name']}** ({r['status']}): " + "; ".join(_cell(x) for x in (r.get("examples") or [])[:3])
                     + (f" {_cell(r['note'])}" if r.get("note") else ""))
        if d.get("degraded"):
            L += ["", f"Degraded after faults/load: {', '.join(d['degraded'])}"]
        L.append("")

    # performance
    b = phases.get("baseline") or {}
    L += ["## Performance", ""]
    if b:
        n1 = b.get("nightly_1") or {}
        L.append(f"- Nightly run 1: {n1.get('ingested_n')} documents in {n1.get('seconds')} s, "
                 f"{n1.get('failed_n')} failed, {n1.get('candidates')} candidate facts.")
        pf = b.get("per_format") or {}
        if pf:
            L.append("- Ingest time per document: " + ", ".join(f"{k} {v['avg_s']} s (max {v['max_s']})" for k, v in pf.items()) + ".")
        iso = b.get("isolation") or {}
        if iso.get("avg_isolated_s") is not None:
            L.append(f"- Parsing in a separate process: {iso['avg_isolated_s']} s per file vs {iso['avg_direct_s']} s "
                     f"in-process (overhead {iso['avg_overhead_s']} s).")
        L.append(f"- Index {b.get('index_mb')} MB, KB repo {b.get('repo_mb')} MB, {b.get('entities')} entities, "
                 f"{b.get('facts_on_main')} facts on main.")
        mem = b.get("memory") or {}
        if mem:
            L.append(f"- Memory during the baseline: peak {mem.get('peak_mb')} MB, end {mem.get('end_mb')} MB.")
    inv = phases.get("invariants") or {}
    for r in inv.get("results", []):
        if r.get("check") == "check_search_quality":
            c = r.get("counts", {})
            L.append(f"- Search: hit@10 overall {c.get('hit@10_overall')}, latency p50 {c.get('latency_p50_ms')} ms, "
                     f"p95 {c.get('latency_p95_ms')} ms.")
            groups = {k: v for k, v in c.items() if k.startswith(("type:", "lang:"))}
            if groups:
                L.append("- hit@10 by group: " + ", ".join(f"{k} {v}" for k, v in groups.items()) + ".")
        if r.get("check") == "check_mcp":
            c = r.get("counts", {})
            L.append("- MCP tools (size, time): " + "; ".join(f"{k} {v}" for k, v in c.items() if k != "cap") + ".")
    for ph in ("load", "soak", "faults"):
        d = phases.get(ph) or {}
        for key in ("latency", "throughput", "summary", "metrics"):
            if isinstance(d.get(key), dict):
                L.append(f"- {ph} {key}: " + ", ".join(f"{k} {_cell(v)}" for k, v in list(d[key].items())[:8]) + ".")
        mem = d.get("memory") or {}
        if mem.get("peak_mb"):
            L.append(f"- Memory during {ph}: peak {mem['peak_mb']} MB, end {mem.get('end_mb')} MB.")
    soak = phases.get("soak") or {}
    if soak.get("rounds"):
        peaks = [r.get("memory", {}).get("peak_mb") for r in soak["rounds"] if isinstance(r, dict)]
        if any(peaks):
            L.append(f"- Soak memory peak per round: {peaks} MB (a steady rise means a leak).")
    L.append("")

    L += ["## Problems found", ""]
    L += [f"{i}. {x}" for i, x in enumerate(bugs, 1)] or ["None."]
    L += ["", "## Recommendations", ""]
    recs = []
    for r in inv.get("results", []):
        if r.get("check") == "check_extraction" and r["status"] != "PASS":
            recs.append("Extraction recall is below target: check which formats or languages lose facts (numbers above).")
        if r.get("check") == "check_search_quality":
            low = [k for k, v in (r.get("counts") or {}).items()
                   if k.startswith(("type:", "lang:")) and isinstance(v, str) and "/" in v
                   and int(v.split("/")[1]) and int(v.split("/")[0]) / int(v.split("/")[1]) < 0.5]
            if low:
                recs.append(f"Search finds less than half the answers for {', '.join(low)}: rerun with the real "
                            "embedding model (BGE-M3) on the KB PC before judging.")
    if b and (b.get("isolation") or {}).get("avg_overhead_s", 0) and b["isolation"]["avg_overhead_s"] > 1:
        recs.append("Parsing in a separate process costs over a second per file; consider a pool of worker processes.")
    if bugs:
        recs.append("Fix the problems above, then rerun: `python -m stress.run --out <same folder> --force`.")
    L += [f"- {x}" for x in recs] or ["- None beyond the problems above."]
    L += ["", f"Files: {out}"]
    return "\n".join(L) + "\n"


def write(out: Path) -> Path:
    p = Path(out) / "report.md"
    p.write_text(build(out), encoding="utf-8", newline="\n")
    return p


if __name__ == "__main__":
    print(write(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
