"""Safety gate for code changes: every change must pass this before it is merged.

Runs offline with the installed venv (fake LLM, no network) and writes
check-results/<yyyyMMdd-HHmmss>/summary.md with a PASS/FAIL table. Exit code 0 = pass, 1 = fail.

    python scripts/check_change.py                  # standard: everything below except the e2e self-test
    python scripts/check_change.py --mode quick     # pytest + quick stress only (not enough for a merge)
    python scripts/check_change.py --mode full      # standard + end-to-end self-test (fake phase)
    python scripts/check_change.py --save-baseline --reason "pilot done, 60 questions"

Checks (docs/CI_INSIDE.md):
  pytest            the whole test suite (fake LLM)
  ps_lint           PowerShell 5.1 checks: ASCII only, known pitfalls (tests/test_ps_lint.py)
  settings_docs     every setting read and documented, every option in docs/OPTIONS.md
  stress_quick      python -m stress.run --quick with a small corpus
  e2e_fake          tests/windows_selftest.py --phase fake (full mode, or --e2e)
  eval_regression   intelkb eval on the real pilot questions, compared with the frozen baseline;
                    FAIL when hit@10 or MRR of a gated config drops more than [check] max_drop_points
  save_baseline     only with --save-baseline: records this eval as the new baseline (logged)

Nothing is skipped silently: a check that does not run is listed as SKIP with its reason, and gate
settings that differ from the shipped defaults are flagged in the summary.
On Windows use scripts\\check_change.ps1, which finds the venv and calls this file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import tomllib
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from xml.sax.saxutils import escape, quoteattr

REPO = Path(__file__).resolve().parents[1]
EXAMPLE = REPO / "config" / "settings.example.toml"
STEP_TIMEOUT = 3600           # seconds per step; a step that runs longer FAILs
METRICS = (("hit@10", "hit@10"), ("rr", "MRR"))   # per-question score key, label (both shown in points 0-100)

# Fallbacks if settings.example.toml has no [check] table (it should; see docs/OPTIONS.md).
CHECK_DEFAULTS = {"max_drop_points": 2.0, "eval_baseline": "../eval/baseline.json",
                  "eval_questions": "../eval/questions.yaml", "eval_configs": ["fused", "document"],
                  "eval_kb": "", "min_shared_questions": 0.8, "stress_n": 20, "stress_known_failures": []}

HINTS = {
    "pytest": "Open the log; the failing tests are listed at the end (lines starting FAILED or ERROR). Fix the code, not the test.",
    "ps_lint": "A .ps1 file has a non-ASCII character or a PowerShell 5.1 pitfall; the log names file and line.",
    "settings_docs": "A setting is read but not in config/settings.example.toml, or is not explained in docs/OPTIONS.md.",
    "stress_quick": "Read stress/report.md in this folder; it names the check, counts and examples.",
    "e2e_fake": "See e2e-fake/selftest_summary.md in this folder for the failed step.",
    "eval_regression": "Search quality dropped against the baseline. See eval/report.md here ('Compared with' "
                       "table: lost questions). Fix the change; save a new baseline only on purpose, with Nate.",
    "save_baseline": "The baseline was not saved; the note says why.",
}


# ---------------------------------------------------------------------------------------------
# steps

@dataclass
class Step:
    name: str
    cmd: list[str] | None = None                      # a command: PASS when it exits 0
    func: Callable[["Ctx", Path], tuple[str, str]] | None = None   # or a function -> (status, note)
    skip: str = ""                                    # non-empty: not run, listed as SKIP with this reason
    note_from_log: Callable[[str], str] | None = None
    timeout: int = STEP_TIMEOUT
    env: dict | None = None


@dataclass
class Result:
    step: str
    status: str                 # PASS | FAIL | SKIP | INFO
    seconds: float
    note: str
    log: str = ""


@dataclass
class Ctx:
    out: Path
    mode: str
    python: str
    settings_file: Path | None
    check: dict
    check_default: dict
    stamp: str
    save_baseline: bool = False
    reason: str = ""
    results: list[Result] = field(default_factory=list)
    meta: dict = field(default_factory=dict)
    eval_result: Path | None = None     # results.json of this run's eval, for --save-baseline
    known_seen: list[str] = field(default_factory=list)
    t0: float = field(default_factory=time.time)


def child_env(extra: dict | None = None) -> dict:
    """Environment for child processes: the checkout's code first, UTF-8, no settings of this PC."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("INTELKB_SETTINGS", "INTELKB_PROFILE", "INTELKB_LANGUAGE")}
    env["PYTHONPATH"] = str(REPO) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env.setdefault("HF_HUB_OFFLINE", "1")
    env.update(extra or {})
    return env


def run_cmd(cmd: list[str], log: Path, timeout: int, env: dict | None = None) -> int:
    """Run cmd from the repo root, output into log. Returns the exit code (-9 on timeout)."""
    with open(log, "a", encoding="utf-8", errors="replace") as f:
        f.write(f"# command: {' '.join(cmd)}\n# started {dt.datetime.now().isoformat(timespec='seconds')}\n")
        f.flush()
        try:
            p = subprocess.run(cmd, cwd=str(REPO), env=env or child_env(), stdout=f, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, timeout=timeout)
            code = p.returncode
        except subprocess.TimeoutExpired:
            f.write(f"\n# TIMEOUT after {timeout} s\n")
            return -9
        except OSError as e:
            f.write(f"\n# could not start: {e}\n")
            return -1
        f.write(f"\n# finished {dt.datetime.now().isoformat(timespec='seconds')}, exit code {code}\n")
    return code


def _tail(path: Path, n: int = 40) -> str:
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])
    except OSError:
        return ""


def pytest_note(text: str) -> str:
    """'812 passed, 3 skipped in 300.1s' from pytest's last summary line."""
    lines = [ln.strip(" =") for ln in text.splitlines() if re.search(r"\d+ (passed|failed|error)", ln)]
    return re.sub(r"\s+in [\d.]+s.*$", "", lines[-1]) if lines else ""


def run_step(ctx: Ctx, step: Step) -> Result:
    n = len(ctx.results) + 1
    sid = f"{n:02d}-{step.name}"
    log = ctx.out / f"{sid}.log"
    print(f"\n==== {sid} ====", flush=True)
    if step.skip:
        log.write_text(f"SKIPPED: {step.skip}\n", encoding="utf-8")
        res = Result(sid, "SKIP", 0, step.skip, log.name)
        print(f"SKIP: {step.skip}", flush=True)
    else:
        t = time.time()
        try:
            if step.func is not None:
                status, note = step.func(ctx, log)
            else:
                code = run_cmd(step.cmd or [], log, step.timeout, step.env)
                status = "PASS" if code == 0 else "FAIL"
                note = ("timed out after %d s" % step.timeout) if code == -9 else ("" if code == 0 else f"exit code {code}")
                if step.note_from_log:
                    extra = step.note_from_log(log.read_text(encoding="utf-8", errors="replace"))
                    note = "; ".join(x for x in (extra, note) if x)
        except Exception as e:                                       # noqa: BLE001  never let one step stop the gate
            with open(log, "a", encoding="utf-8") as f:
                f.write(traceback.format_exc())
            status, note = "FAIL", f"crashed: {type(e).__name__}: {e}"[:300]
        res = Result(sid, status, round(time.time() - t, 1), note, log.name)
        print(f"{status} ({res.seconds:.0f} s) {note}", flush=True)
        if status == "FAIL":
            print(_tail(log, 25), flush=True)
            hint = HINTS.get(step.name)
            if hint:
                print(f"Hint: {hint}", flush=True)
    ctx.results.append(res)
    write_summary(ctx)
    return res


# ---------------------------------------------------------------------------------------------
# stress: known failures

def stress_failures(out: Path) -> tuple[list[str], list[str]]:
    """(named failing checks, phases that failed without a named check) from a stress.run folder."""
    named, unnamed = [], []
    for f in sorted(out.glob("*.json")):
        if f.name in ("state.json",):
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict) or d.get("status") != "FAIL":
            continue
        items = [r.get("name") for r in d.get("results", []) or [] if isinstance(r, dict) and r.get("status") == "FAIL"]
        items += list(d.get("degraded") or [])
        if items and all(items):
            named += [str(x) for x in items]
        else:
            unnamed.append(f.stem + (": " + str(d.get("error"))[:120] if d.get("error") else ""))
    return sorted(set(named)), unnamed


def judge_stress(code: int, out: Path, known: list[str]) -> tuple[str, str, list[str]]:
    """Status, note and the known failures seen. Only failures listed in [check] stress_known_failures
    are accepted, and each one is named in the note."""
    if code == -9:
        return "FAIL", f"timed out after {STEP_TIMEOUT} s", []
    if code not in (0, 1):
        return "FAIL", f"exit code {code} (crashed or killed; out of memory?)", []
    named, unnamed = stress_failures(out)
    if code == 1 and not named and not unnamed:
        return "FAIL", "exit code 1 but no failing phase found in the results", []
    if not (out / "report.md").exists():
        return "FAIL", "the stress run wrote no report.md (stopped early?)", []
    known_seen = [x for x in named if x in known]
    new = [x for x in named if x not in known]
    gone = [k for k in known if k not in named]
    notes = []
    if unnamed:
        notes.append("failed phases: " + "; ".join(unnamed))
    if new:
        notes.append("failed checks: " + "; ".join(new))
    if known_seen:
        notes.append(f"{len(known_seen)} known failure(s) accepted by [check] stress_known_failures: " + "; ".join(known_seen))
    if gone:
        notes.append("known failure(s) now pass, remove from stress_known_failures: " + "; ".join(gone))
    return ("FAIL" if (unnamed or new) else "PASS"), " | ".join(notes), known_seen


def stress_step(n: int, known: list[str], phases: str = "") -> Callable:
    def fn(ctx: Ctx, log: Path) -> tuple[str, str]:
        out = ctx.out / "stress"
        cmd = [ctx.python, "-m", "stress.run", "--out", str(out), "--quick", "--n", str(n),
               "--soak-rounds", "1", "--soak-seconds", "5"]
        if phases:
            cmd += ["--phases", phases]
        code = run_cmd(cmd, log, STEP_TIMEOUT)
        status, note, seen = judge_stress(code, out, known)
        ctx.known_seen = seen
        return status, note
    return fn


# ---------------------------------------------------------------------------------------------
# eval regression

def _scores(result: dict, config: str) -> dict[str, dict]:
    return {r["id"]: r["score"] for r in (result.get("per_question") or {}).get(config, [])
            if isinstance(r, dict) and (r.get("score") or {}).get("scored")}


def eval_gate(baseline: dict, current: dict, configs: list[str], max_drop: float,
              min_shared: float = 0.8) -> tuple[str, list[dict], list[str]]:
    """Compare two `intelkb eval` results.json, paired on the questions scored in both.

    Returns (PASS|FAIL, rows, problems). A row per config and metric: before and after in points
    (0-100), drop = before - after. FAIL when a drop is larger than max_drop, a gated config is
    missing from either run, or fewer than min_shared of the baseline's scored questions are still
    scored (the question set changed: save a new baseline on purpose)."""
    rows, problems = [], []
    for c in configs:
        a, b = _scores(baseline, c), _scores(current, c)
        if not a:
            problems.append(f"baseline has no scored '{c}' results")
            continue
        if not b:
            problems.append(f"this run has no scored '{c}' results")
            continue
        ids = sorted(set(a) & set(b))
        if len(ids) < max(1, min_shared * len(a)):
            problems.append(f"'{c}': only {len(ids)} of the baseline's {len(a)} scored questions are in this run "
                            f"(question set changed?)")
            continue
        for key, label in METRICS:
            before = 100.0 * sum(float(a[i].get(key) or 0) for i in ids) / len(ids)
            after = 100.0 * sum(float(b[i].get(key) or 0) for i in ids) / len(ids)
            drop = round(before - after, 2)
            rows.append({"config": c, "metric": label, "questions": len(ids), "before": round(before, 1),
                         "after": round(after, 1), "drop": drop, "fail": drop > max_drop})
    failed = problems or any(r["fail"] for r in rows)
    return ("FAIL" if failed else "PASS"), rows, problems


def gate_table(rows: list[dict], max_drop: float) -> list[str]:
    L = [f"Margin: a drop of more than {max_drop:g} points fails ([check] max_drop_points).", "",
         "| Config | Metric | Questions | Baseline | Now | Drop (points) | Result |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| {r['config']} | {r['metric']} | {r['questions']} | {r['before']} | {r['after']} | "
                 f"{r['drop']:+g} | {'FAIL' if r['fail'] else 'ok'} |".replace("| +-", "| -"))
    return L


def eval_step(ctx: Ctx, log: Path) -> tuple[str, str]:
    chk = ctx.check
    base_dir = ctx.settings_file.parent if ctx.settings_file else REPO / "config"
    baseline = (base_dir / str(chk["eval_baseline"])).resolve()
    questions = (base_dir / str(chk["eval_questions"])).resolve()
    configs = [str(c) for c in chk["eval_configs"]]
    max_drop = float(chk["max_drop_points"])
    have_base = baseline.is_file()
    ctx.meta["eval_paths"] = {"baseline": str(baseline), "questions": str(questions),
                              "settings": str(ctx.settings_file) if ctx.settings_file else "(none: shipped defaults)"}
    if not have_base and not ctx.save_baseline:
        return "SKIP", (f"no eval baseline at {baseline}: the eval gate starts after the pilot "
                        f"(save one with -SaveBaseline, docs/CI_INSIDE.md)")
    # From here on the eval must run: a baseline exists (or one is being saved).
    if not questions.is_file():
        return "FAIL", f"questions file not found: {questions} (set [check] eval_questions)"
    if not configs:
        return "FAIL", "[check] eval_configs is empty: nothing to compare"
    eval_out = ctx.out / "eval"
    cmd = [ctx.python, "-m", "intelkb.cli"]
    if ctx.settings_file:
        cmd += ["--settings", str(ctx.settings_file)]
    cmd += ["eval", str(questions), "--label", f"check-{ctx.stamp}", "--configs", ",".join(configs),
            "--out", str(eval_out)]
    if chk.get("eval_kb"):
        cmd += ["--kb", str(chk["eval_kb"])]
    if have_base:
        cmd += ["--compare", str(baseline)]
    code = run_cmd(cmd, log, STEP_TIMEOUT, child_env())
    res_file = eval_out / "results.json"
    if code != 0 or not res_file.is_file():
        return "FAIL", f"intelkb eval failed (exit code {code}); the KB must be installed and indexed on this machine"
    ctx.eval_result = res_file
    current = json.loads(res_file.read_text(encoding="utf-8"))
    if not have_base:
        return "INFO", "no baseline yet; this run will be saved as the first baseline"
    base = json.loads(baseline.read_text(encoding="utf-8"))
    status, rows, problems = eval_gate(base, current, configs, max_drop, float(chk["min_shared_questions"]))
    ctx.meta["eval_gate"] = {"rows": rows, "problems": problems, "max_drop": max_drop, "baseline": str(baseline)}
    worst = max(rows, key=lambda r: r["drop"]) if rows else None
    note = "; ".join(problems) if problems else ""
    if worst:
        note = "; ".join(x for x in (note, f"largest drop {worst['drop']:+g} points ({worst['config']} {worst['metric']}), "
                                             f"margin {max_drop:g}") if x)
    if ctx.save_baseline and status == "FAIL":
        return "INFO", "would FAIL against the old baseline (" + note + "); being replaced on purpose: " + ctx.reason
    return status, note


def save_baseline_step(ctx: Ctx, log: Path) -> tuple[str, str]:
    failed = [r.step for r in ctx.results if r.status == "FAIL"]
    if failed:
        return "FAIL", "not saved: these checks failed: " + ", ".join(failed)
    if ctx.eval_result is None or not ctx.eval_result.is_file():
        return "FAIL", "not saved: the eval did not run"
    base_dir = ctx.settings_file.parent if ctx.settings_file else REPO / "config"
    baseline = (base_dir / str(ctx.check["eval_baseline"])).resolve()
    baseline.parent.mkdir(parents=True, exist_ok=True)
    kept = ""
    old = None
    if baseline.exists():
        old = json.loads(baseline.read_text(encoding="utf-8"))
        backup = baseline.with_name(f"{baseline.stem}-{ctx.stamp}{baseline.suffix}")
        shutil.copy2(baseline, backup)            # nothing is deleted: the old baseline is kept beside it
        kept = backup.name
    new = json.loads(ctx.eval_result.read_text(encoding="utf-8"))
    new["saved_as_baseline"] = {"at": dt.datetime.now().isoformat(timespec="seconds"), "reason": ctx.reason,
                                "commit": ctx.meta.get("commit", "?"), "check_run": str(ctx.out)}
    baseline.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")

    def nums(r):
        if not r:
            return "-"
        s = r.get("summary") or {}
        return ", ".join(f"{c} hit@10 {s.get(c, {}).get('hit@10', '?')} MRR {s.get(c, {}).get('mrr', '?')}"
                         for c in ctx.check["eval_configs"])
    hist = baseline.with_name("baseline-log.md")
    if not hist.exists():
        hist.write_text("# Eval baseline log\n\nEvery time the eval gate's baseline was replaced "
                        "(scripts/check_change -SaveBaseline). Numbers only.\n\n"
                        "| When | Commit | Reason | Before | After | Old baseline kept as |\n"
                        "| --- | --- | --- | --- | --- | --- |\n", encoding="utf-8")
    with open(hist, "a", encoding="utf-8") as f:
        f.write(f"| {dt.datetime.now().isoformat(timespec='minutes')} | {ctx.meta.get('commit', '?')} | "
                f"{ctx.reason.replace('|', '/')} | {nums(old)} | {nums(new)} | {kept or '-'} |\n")
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"saved {baseline}\nreason: {ctx.reason}\nold kept as: {kept or '-'}\nlog: {hist}\n")
    return "PASS", f"saved {baseline.name} ({ctx.reason}); old kept as {kept or '-'}; logged in {hist.name}"


# ---------------------------------------------------------------------------------------------
# settings

def read_check_settings(settings_file: Path | None) -> tuple[dict, dict]:
    """([check] in effect, [check] as shipped in settings.example.toml)."""
    shipped = dict(CHECK_DEFAULTS)
    try:
        shipped.update(tomllib.loads(EXAMPLE.read_text(encoding="utf-8")).get("check", {}))
    except (OSError, tomllib.TOMLDecodeError):
        pass
    eff = dict(shipped)
    if settings_file:
        eff.update(tomllib.loads(settings_file.read_text(encoding="utf-8")).get("check", {}))
    return eff, shipped


def find_settings(arg: str | None) -> Path | None:
    for c in (arg, os.environ.get("INTELKB_CHECK_SETTINGS"), os.environ.get("INTELKB_SETTINGS")):
        if c:
            p = Path(c)
            if not p.is_file():
                raise SystemExit(f"settings file not found: {p}")
            return p.resolve()
    p = REPO / "config" / "settings.toml"
    return p.resolve() if p.is_file() else None


# ---------------------------------------------------------------------------------------------
# summary

def verdict(ctx: Ctx) -> tuple[str, int]:
    fails = [r for r in ctx.results if r.status == "FAIL"]
    if fails:
        return f"FAIL ({len(fails)} failed)", 1
    v = "PASS"
    if ctx.mode == "quick":
        v += " (quick check only: not enough for a merge; run the standard check before merging)"
    return v, 0


def write_summary(ctx: Ctx, final: bool = False) -> Path:
    v, code = verdict(ctx)
    if not final:
        v = f"NOT FINISHED ({len(ctx.results)} steps so far); so far: {v}"
    secs = int(time.time() - ctx.t0)
    m = ctx.meta
    L = [f"# intel-kb change check, {ctx.stamp}", "",
         f"**{v}**", "",
         f"Exit code: {code if final else '(running)'}. Mode: {ctx.mode}. Total time: {secs // 3600:02d}:{secs % 3600 // 60:02d}:{secs % 60:02d}.", "",
         f"Commit: {m.get('commit', '?')} on {m.get('branch', '?')}; uncommitted files: {m.get('dirty', '?')}. "
         f"Python {m.get('python_version', '?')} ({ctx.python}). Machine: {m.get('machine', '?')}.", "",
         "| Step | Result | Seconds | Note |", "| --- | --- | --- | --- |"]
    L += [f"| {r.step} | {r.status} | {r.seconds:.0f} | {r.note.replace('|', '/')} |" for r in ctx.results]
    skipped = [r for r in ctx.results if r.status == "SKIP"]
    if skipped:
        L += ["", "## Not run (and why)", ""] + [f"- **{r.step}**: {r.note}" for r in skipped]
    gate = m.get("eval_gate")
    if gate and gate.get("rows"):
        L += ["", "## Eval against the baseline", "", f"Baseline: `{gate['baseline']}`", ""] + gate_table(gate["rows"], gate["max_drop"])
    if ctx.known_seen:
        L += ["", "## Known failures accepted", "",
              "Listed in `[check] stress_known_failures`; each is an open bug, not a pass:", ""]
        L += [f"- {k}" for k in ctx.known_seen]
    L += ["", "## Gate settings", "", f"Settings file: {ctx.settings_file or '(none: shipped defaults)'}", "",
          "| Setting | In effect | Shipped default | |", "| --- | --- | --- | --- |"]
    for k in sorted(set(ctx.check) | set(ctx.check_default)):
        a, b = ctx.check.get(k), ctx.check_default.get(k)
        L.append(f"| check.{k} | {json.dumps(a, ensure_ascii=False)} | {json.dumps(b, ensure_ascii=False)} | "
                 f"{'**CHANGED**' if a != b else ''} |")
    for line in m.get("overrides", []):
        L.append(f"| {line} |")
    if any(ctx.check.get(k) != ctx.check_default.get(k) for k in ctx.check_default) or m.get("overrides"):
        L += ["", "**Gate settings differ from the shipped defaults.** Only Nate may loosen the gate; check "
                  "that this change was agreed."]
    fails = [r for r in ctx.results if r.status == "FAIL"]
    if fails:
        L += ["", "## What to do", ""]
        for r in fails:
            name = r.step[3:]
            L.append(f"- **{r.step}**: log `{r.log}`. {HINTS.get(name, '')}")
        L += ["", "Do not merge. Fix the cause and run the check again. Never weaken a test or a gate "
                  "setting to make it pass (docs/CI_INSIDE.md, 'When it fails')."]
    L += ["", "Logs: one file per step in this folder. They hold test output only, no document text.", ""]
    p = ctx.out / "summary.md"
    p.write_text("\n".join(L), encoding="utf-8", newline="\n")
    (ctx.out / "summary.json").write_text(json.dumps(
        {"stamp": ctx.stamp, "mode": ctx.mode, "verdict": v, "exit_code": code if final else None,
         "finished": final, "steps": [r.__dict__ for r in ctx.results], "meta": m,
         "check_settings": ctx.check}, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    write_junit(ctx)
    return p


def write_junit(ctx: Ctx) -> None:
    """junit.xml for CI test reports (GitLab, Azure DevOps, Jenkins, Gitea)."""
    fails = sum(r.status == "FAIL" for r in ctx.results)
    skips = sum(r.status == "SKIP" for r in ctx.results)
    X = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<testsuite name="intel-kb change check" tests="{len(ctx.results)}" failures="{fails}" skipped="{skips}" '
         f'time="{time.time() - ctx.t0:.1f}">']
    for r in ctx.results:
        X.append(f'  <testcase classname="check_change" name={quoteattr(r.step)} time="{r.seconds:.1f}">')
        if r.status == "FAIL":
            X.append(f'    <failure message={quoteattr(r.note[:500])}>{escape(_tail(ctx.out / r.log, 40))}</failure>')
        elif r.status == "SKIP":
            X.append(f'    <skipped message={quoteattr(r.note[:500])}/>')
        elif r.note:
            X.append(f'    <system-out>{escape(r.status + ": " + r.note)}</system-out>')
        X.append('  </testcase>')
    X.append('</testsuite>')
    (ctx.out / "junit.xml").write_text("\n".join(X) + "\n", encoding="utf-8")


def git_meta() -> dict:
    def g(*a):
        try:
            p = subprocess.run(["git", *a], cwd=str(REPO), capture_output=True, text=True, timeout=30)
            return p.stdout.strip() if p.returncode == 0 else "?"
        except (OSError, subprocess.SubprocessError):
            return "?"
    st = g("status", "--porcelain")
    return {"commit": g("rev-parse", "--short", "HEAD"), "branch": g("rev-parse", "--abbrev-ref", "HEAD"),
            "dirty": "?" if st == "?" else len([x for x in st.splitlines() if x.strip()])}


# ---------------------------------------------------------------------------------------------
# main

def build_steps(ctx: Ctx, a: argparse.Namespace) -> list[Step]:
    py = ctx.python
    quick = ctx.mode == "quick"
    q_skip = "left out by --mode quick (-Quick); the standard check runs it"
    steps = [
        Step("pytest", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE"], note_from_log=pytest_note),
        Step("ps_lint", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", "tests/test_ps_lint.py"],
             skip=q_skip if quick else "", note_from_log=pytest_note),
        Step("settings_docs", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", "tests/test_settings_audit.py",
                               "tests/test_agent_tools.py::test_new_settings_are_documented_in_options_md"],
             skip=q_skip if quick else "", note_from_log=pytest_note),
        Step("stress_quick", func=stress_step(int(a.stress_n or ctx.check["stress_n"]),
                                              [str(x) for x in ctx.check["stress_known_failures"]], a.stress_phases or "")),
        Step("e2e_fake", [py, "tests/windows_selftest.py", "--out", str(ctx.out / "e2e-fake"), "--phase", "fake"],
             skip="" if (ctx.mode == "full" or a.e2e) else "only with --mode full (-Full) or --e2e (-E2E)"),
        Step("eval_regression", func=eval_step, skip=q_skip if quick else ""),
    ]
    if ctx.save_baseline:
        steps.append(Step("save_baseline", func=save_baseline_step))
    return steps


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="check_change", description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=["quick", "standard", "full"], default="standard")
    ap.add_argument("--e2e", action="store_true", help="also run the end-to-end self-test (fake phase)")
    ap.add_argument("--save-baseline", action="store_true", help="record this eval as the new baseline (needs --reason)")
    ap.add_argument("--reason", default="", help="why the baseline is replaced (logged in baseline-log.md)")
    ap.add_argument("--settings", help="settings.toml with [check] and the KB for the eval "
                                       "(default: $INTELKB_CHECK_SETTINGS, $INTELKB_SETTINGS, config/settings.toml)")
    ap.add_argument("--python", default=sys.executable, help="python of the venv (default: this one)")
    ap.add_argument("--out", help="results folder (default check-results/<yyyyMMdd-HHmmss>)")
    ap.add_argument("--stress-n", type=int, default=0, help="stress corpus size (default [check] stress_n)")
    ap.add_argument("--stress-phases", default="", help="debugging only: run only these stress phases (flagged in the summary)")
    a = ap.parse_args(argv)
    if a.save_baseline and not a.reason.strip():
        ap.error("--save-baseline needs --reason \"why\" (it is logged)")
    if a.save_baseline and a.mode == "quick":
        ap.error("--save-baseline needs the eval, which --mode quick leaves out")
    settings_file = find_settings(a.settings)
    check, shipped = read_check_settings(settings_file)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = Path(a.out) if a.out else REPO / "check-results" / stamp
    out.mkdir(parents=True, exist_ok=True)
    ctx = Ctx(out=out.resolve(), mode=a.mode, python=a.python, settings_file=settings_file, check=check,
              check_default=shipped, stamp=stamp, save_baseline=a.save_baseline, reason=a.reason.strip())
    ctx.meta.update(git_meta())
    ctx.meta["machine"] = f"{platform.system()} {platform.release()}"
    try:
        ctx.meta["python_version"] = subprocess.run([a.python, "-c", "import sys; print(sys.version.split()[0])"],
                                                    capture_output=True, text=True, timeout=60).stdout.strip() or "?"
    except (OSError, subprocess.SubprocessError) as e:
        ctx.meta["python_version"] = f"cannot run: {e}"
    over = []
    if a.stress_n and a.stress_n != int(check["stress_n"]):
        over.append(f"--stress-n | {a.stress_n} | {check['stress_n']} | **CHANGED**")
    if a.stress_phases:
        over.append(f"--stress-phases | {a.stress_phases} | all | **CHANGED**")
    ctx.meta["overrides"] = over
    print(f"intel-kb change check ({a.mode}); results in {ctx.out}", flush=True)
    try:
        for step in build_steps(ctx, a):
            run_step(ctx, step)
    finally:
        p = write_summary(ctx, final=True)
    v, code = verdict(ctx)
    print(f"\n{v}. Summary: {p}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
