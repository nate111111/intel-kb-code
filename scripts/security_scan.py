"""Security checks for the offline bundle. Warnings only: this script always exits 0.

Standard library only (it runs with the build or install Python, before .venv exists).

  python scripts/security_scan.py osv --exe offline/security/osv/osv-scanner.exe --cache offline/security/osv \
      --lock offline/requirements.pins.txt [--sbom offline/security/sbom.cdx.json] [--download] \
      --report offline/security/osv-report.txt [--timeout 300]
  python scripts/security_scan.py audit-table offline/security/pip-audit.json \
      [--exceptions config/security_exceptions.toml] [--out offline/security/pip-audit.txt]

osv: scans exactly the pinned packages, never re-resolving them (re-resolution failed on Windows with
"requirements conflict: onnxruntime"). It tries, in order, the pins with --no-resolve, the CycloneDX SBOM,
and the pins without the flag, and stops at the first form that runs. Exit codes of osv-scanner: 0 = no
vulnerabilities, 1 = vulnerabilities found (both mean the scan ran), 127/128 = error / nothing scanned.
--download (build PC only, needs internet) lets osv-scanner fetch its offline databases into --cache.
Every run has a timeout, so a hanging scanner can never stop an install.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RAN = (0, 1)


def _run(cmd: list[str], env: dict, timeout: int) -> tuple[int | None, str]:
    t0 = time.time()
    try:
        p = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
        return p.returncode, out + f"\n[{time.time() - t0:.0f} s]"
    except subprocess.TimeoutExpired:
        return None, f"timed out after {timeout} s"
    except OSError as e:
        return None, f"could not start: {e}"


def osv(a) -> None:
    exe = Path(a.exe).resolve()
    if not exe.exists():
        print(f"osv-scanner not in the bundle ({exe}); offline scan skipped.")
        return
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY": str(cache)}
    offline = ["--offline-vulnerabilities"] + (["--download-offline-databases"] if a.download else [])
    forms = [("pins, no re-resolution", ["scan", "source", *offline, "--no-resolve", "-L", f"requirements.txt:{a.lock}"])]
    if a.sbom and Path(a.sbom).exists():
        forms.append(("CycloneDX SBOM", ["scan", "source", *offline, "-L", str(a.sbom)]))
    forms.append(("pins (older scanner)", ["scan", *offline, "--lockfile", f"requirements.txt:{a.lock}"]))
    lines, verdict = [], "the scan did not run"
    for label, args in forms:
        code, out = _run([str(exe), *args], env, a.timeout)
        lines += [f"=== {label}: exit {code}", out.strip(), ""]
        bad_db = "no offline version of the OSV database" in out or "could not load db" in out
        if code in RAN and not bad_db:
            verdict = "no known vulnerabilities" if code == 0 else "VULNERABILITIES FOUND (see report)"
            break
        if bad_db:
            verdict = "offline database missing in the bundle"
    db = sorted(str(p.relative_to(cache)) for p in cache.rglob("all.zip"))
    head = [f"osv-scanner offline scan: {verdict}", f"database files: {', '.join(db) or 'none'}", ""]
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text("\n".join(head + lines), encoding="utf-8")
    print("\n".join(head).rstrip())
    tail = [ln for ln in "\n".join(lines).splitlines() if "|" in ln or "vulnerab" in ln.lower()][-25:]
    if tail:
        print("\n".join(tail))
    print(f"Full output: {a.report}")


def _exceptions(path: str | None) -> dict:
    if not path or not Path(path).exists():
        return {}
    import tomllib
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return {e["id"]: e for e in data.get("exception", []) if "id" in e}


def audit_table(a) -> None:
    p = Path(a.json)
    if not p.exists():
        print(f"No pip-audit report at {p}.")
        return
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    deps = data.get("dependencies", data if isinstance(data, list) else [])
    exc = _exceptions(a.exceptions)
    rows = []
    for d in deps:
        for v in d.get("vulns", []):
            vid = v.get("id", "")
            aliases = [vid, *v.get("aliases", [])]
            hit = next((exc[x] for x in aliases if x in exc), None)
            status = "accepted: " + hit.get("reason", "")[:60] if hit else "OPEN"
            rows.append((d.get("name", ""), d.get("version", ""), vid, ", ".join(v.get("fix_versions", [])) or "-", status))
    if not rows:
        text = "pip-audit: no known vulnerabilities in the pinned packages."
    else:
        w = [max(len(str(r[i])) for r in rows + [("Package", "Version", "ID", "Fixed in", "Status")]) for i in range(5)]
        fmt = "  ".join("{:<%d}" % x for x in w)
        out = [fmt.format("Package", "Version", "ID", "Fixed in", "Status"), fmt.format(*["-" * x for x in w])]
        out += [fmt.format(*r) for r in rows]
        open_n = sum(1 for r in rows if r[4] == "OPEN")
        text = (f"pip-audit: {len(rows)} known vulnerabilities in {len({r[0] for r in rows})} package(s); "
                f"{open_n} open, {len(rows) - open_n} accepted (config/security_exceptions.toml).\n" + "\n".join(out))
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("osv")
    o.add_argument("--exe", required=True)
    o.add_argument("--cache", required=True)
    o.add_argument("--lock", required=True)
    o.add_argument("--sbom")
    o.add_argument("--report", required=True)
    o.add_argument("--download", action="store_true")
    o.add_argument("--timeout", type=int, default=300)
    t = sub.add_parser("audit-table")
    t.add_argument("json")
    t.add_argument("--exceptions")
    t.add_argument("--out")
    a = ap.parse_args()
    try:
        osv(a) if a.cmd == "osv" else audit_table(a)
    except Exception as e:  # warnings only: never fail the build or the install
        print(f"WARNING: security_scan {a.cmd} failed: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
