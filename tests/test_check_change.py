"""The change gate (scripts/check_change.py) and the CI templates in ci/.

The gate itself is tested with fake steps: the real steps (pytest, stress) would run this suite again.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_change", ROOT / "scripts" / "check_change.py")
cc = importlib.util.module_from_spec(_spec)
sys.modules["check_change"] = cc
_spec.loader.exec_module(cc)


def _ctx(tmp_path, mode="standard", settings_file=None, check=None, **kw):
    eff, shipped = cc.read_check_settings(settings_file)
    if check:
        eff.update(check)
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    return cc.Ctx(out=out, mode=mode, python=sys.executable, settings_file=settings_file, check=eff,
                  check_default=shipped, stamp="20261206-120000", **kw)


def _result(scores: dict[str, list[tuple[bool, float]]], label="run") -> dict:
    """An `intelkb eval` results.json with the given (hit@10, rr) per question per config."""
    per = {c: [{"id": f"q{i}", "q": "x", "type": "single_fact",
                "score": {"scored": True, "hit@10": h, "rr": rr}} for i, (h, rr) in enumerate(rows, 1)]
           for c, rows in scores.items()}
    summary = {c: {"hit@10": f"{sum(h for h, _ in rows)}/{len(rows)}", "mrr": round(sum(r for _, r in rows) / len(rows), 3)}
               for c, rows in scores.items()}
    return {"label": label, "per_question": per, "summary": summary}


GOOD = [(True, 1.0)] * 9 + [(False, 0.0)]          # hit@10 90, MRR 90


# ---- steps, summary, exit code

def test_fake_failing_step_fails_the_gate_and_summary_says_why(tmp_path):
    ctx = _ctx(tmp_path)
    cc.run_step(ctx, cc.Step("ok", [sys.executable, "-c", "print('1 passed in 0.1s')"], note_from_log=cc.pytest_note))
    cc.run_step(ctx, cc.Step("pytest", [sys.executable, "-c", "import sys; print('boom'); sys.exit(3)"]))
    cc.run_step(ctx, cc.Step("later", skip="only with --mode full (-Full)"))
    assert [r.status for r in ctx.results] == ["PASS", "FAIL", "SKIP"]
    assert ctx.results[0].note == "1 passed"
    assert ctx.results[1].note == "exit code 3"
    assert "boom" in (ctx.out / "02-pytest.log").read_text(encoding="utf-8")
    p = cc.write_summary(ctx, final=True)
    md = p.read_text(encoding="utf-8")
    assert md.startswith("# intel-kb change check, 20261206-120000")
    assert "**FAIL (1 failed)**" in md and "Exit code: 1." in md
    assert "| Step | Result | Seconds | Note |" in md
    assert "| 01-ok | PASS |" in md and "| 02-pytest | FAIL |" in md and "| 03-later | SKIP |" in md
    assert "## Not run (and why)" in md and "- **03-later**: only with --mode full (-Full)" in md
    assert "## What to do" in md and "`02-pytest.log`" in md and "Do not merge" in md
    assert "## Gate settings" in md and "| check.max_drop_points | 2 | 2 |  |" in md
    assert cc.verdict(ctx) == ("FAIL (1 failed)", 1)
    js = json.loads((ctx.out / "summary.json").read_text(encoding="utf-8"))
    assert js["exit_code"] == 1 and [s["status"] for s in js["steps"]] == ["PASS", "FAIL", "SKIP"]
    suite = ElementTree.parse(ctx.out / "junit.xml").getroot()
    assert suite.get("failures") == "1" and suite.get("skipped") == "1" and suite.get("tests") == "3"


def test_crashing_step_and_timeout_are_failures(tmp_path):
    ctx = _ctx(tmp_path)

    def boom(ctx, log):
        raise RuntimeError("bad")
    assert cc.run_step(ctx, cc.Step("f", func=boom)).status == "FAIL"
    r = cc.run_step(ctx, cc.Step("slow", [sys.executable, "-c", "import time; time.sleep(5)"], timeout=1))
    assert r.status == "FAIL" and "timed out" in r.note


def test_all_pass_quick_says_not_enough_for_merge(tmp_path):
    ctx = _ctx(tmp_path, mode="quick")
    cc.run_step(ctx, cc.Step("ok", [sys.executable, "-c", "pass"]))
    v, code = cc.verdict(ctx)
    assert code == 0 and v.startswith("PASS") and "not enough for a merge" in v
    md = cc.write_summary(ctx, final=True).read_text(encoding="utf-8")
    assert "Exit code: 0." in md and "Mode: quick" in md


def test_quick_mode_lists_left_out_checks(tmp_path):
    ctx = _ctx(tmp_path, mode="quick")
    a = cc.argparse.Namespace(stress_n=0, stress_phases="", e2e=False)
    steps = {s.name: s for s in cc.build_steps(ctx, a)}
    assert not steps["pytest"].skip and not steps["stress_quick"].skip
    for name in ("ps_lint", "settings_docs", "eval_regression"):
        assert "quick" in steps[name].skip
    assert "full" in steps["e2e_fake"].skip
    ctx.mode = "full"
    steps = {s.name: s for s in cc.build_steps(ctx, a)}
    assert not any(s.skip for s in steps.values())


def test_main_runs_steps_and_returns_exit_code(tmp_path, monkeypatch):
    monkeypatch.delenv("INTELKB_CHECK_SETTINGS", raising=False)
    monkeypatch.delenv("INTELKB_SETTINGS", raising=False)
    monkeypatch.setattr(cc, "find_settings", lambda arg: None)
    monkeypatch.setattr(cc, "build_steps", lambda ctx, a: [cc.Step("one", [sys.executable, "-c", "pass"])])
    assert cc.main(["--out", str(tmp_path / "a")]) == 0
    assert "**PASS**" in (tmp_path / "a" / "summary.md").read_text(encoding="utf-8")
    monkeypatch.setattr(cc, "build_steps", lambda ctx, a: [cc.Step("one", [sys.executable, "-c", "raise SystemExit(1)"])])
    assert cc.main(["--out", str(tmp_path / "b")]) == 1
    with pytest.raises(SystemExit):
        cc.main(["--save-baseline", "--out", str(tmp_path / "c")])          # needs --reason


def test_changed_gate_settings_are_flagged(tmp_path):
    s = tmp_path / "settings.toml"
    s.write_text("[check]\nmax_drop_points = 10\n", encoding="utf-8")
    ctx = _ctx(tmp_path, settings_file=s)
    assert ctx.check["max_drop_points"] == 10 and ctx.check_default["max_drop_points"] == 2
    md = cc.write_summary(ctx, final=True).read_text(encoding="utf-8")
    assert "| check.max_drop_points | 10 | 2 | **CHANGED** |" in md
    assert "Gate settings differ from the shipped defaults" in md


# ---- eval gate

def test_eval_gate_pass_within_margin_and_fail_beyond():
    base = _result({"fused": GOOD, "document": GOOD})
    same = _result({"fused": GOOD, "document": GOOD})
    st, rows, problems = cc.eval_gate(base, same, ["fused", "document"], 2)
    assert st == "PASS" and not problems and len(rows) == 4 and all(r["drop"] == 0 for r in rows)
    # one question lost from rank 1: hit@10 and MRR drop 10 points
    worse = _result({"fused": [(False, 0.0)] + GOOD[1:], "document": GOOD})
    st, rows, _ = cc.eval_gate(base, worse, ["fused", "document"], 2)
    assert st == "FAIL"
    bad = {(r["config"], r["metric"]) for r in rows if r["fail"]}
    assert bad == {("fused", "hit@10"), ("fused", "MRR")}
    assert cc.eval_gate(base, worse, ["fused", "document"], 10)[0] == "PASS"     # drop 10 = margin: not more
    # a small MRR drop (rank 1 -> 2 on one question = 5 points) fails at 2, passes at 5
    slight = _result({"fused": [(True, 0.5)] + GOOD[1:], "document": GOOD})
    assert cc.eval_gate(base, slight, ["fused"], 2)[0] == "FAIL"
    assert cc.eval_gate(base, slight, ["fused"], 5)[0] == "PASS"
    # better is fine
    better = _result({"fused": GOOD[:-1] + [(True, 1.0)], "document": GOOD})
    assert cc.eval_gate(base, better, ["fused"], 0)[0] == "PASS"
    assert "| fused | hit@10 | 10 | 90.0 | 100.0 | -10 | ok |" in "\n".join(cc.gate_table(
        cc.eval_gate(base, better, ["fused"], 0)[1], 0))


def test_eval_gate_fails_on_missing_config_or_changed_questions():
    base = _result({"fused": GOOD})
    st, _, problems = cc.eval_gate(base, _result({"fused": GOOD}), ["fused", "document"], 2)
    assert st == "FAIL" and "baseline has no scored 'document' results" in problems[0]
    st, _, problems = cc.eval_gate(base, _result({"document": GOOD}), ["fused"], 2)
    assert st == "FAIL" and "this run has no scored 'fused'" in problems[0]
    other = _result({"fused": GOOD[:5]})                 # half the questions gone
    st, _, problems = cc.eval_gate(base, other, ["fused"], 2, min_shared=0.8)
    assert st == "FAIL" and "question set changed" in problems[0]


def _fake_eval(monkeypatch, result: dict, code: int = 0, seen: list | None = None):
    def fake_run_cmd(cmd, log, timeout, env=None):
        if seen is not None:
            seen.append(cmd)
        out = Path(cmd[cmd.index("--out") + 1])
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(json.dumps(result), encoding="utf-8")
        return code
    monkeypatch.setattr(cc, "run_cmd", fake_run_cmd)


def _settings(tmp_path, baseline: dict | None, questions=True) -> Path:
    s = tmp_path / "cfg" / "settings.toml"
    s.parent.mkdir(parents=True, exist_ok=True)
    s.write_text("", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir(exist_ok=True)
    if questions:
        (ev / "questions.yaml").write_text("- q: x\n", encoding="utf-8")
    if baseline is not None:
        (ev / "baseline.json").write_text(json.dumps(baseline), encoding="utf-8")
    return s


def test_eval_step_skips_without_baseline_and_fails_when_it_cannot_run(tmp_path, monkeypatch):
    ctx = _ctx(tmp_path, settings_file=_settings(tmp_path, None))
    st, note = cc.eval_step(ctx, tmp_path / "l.log")
    assert st == "SKIP" and "no eval baseline" in note and "SaveBaseline" in note
    ctx = _ctx(tmp_path, settings_file=_settings(tmp_path, _result({"fused": GOOD}), questions=False))
    (tmp_path / "eval" / "questions.yaml").unlink(missing_ok=True)
    st, note = cc.eval_step(ctx, tmp_path / "l.log")
    assert st == "FAIL" and "questions file not found" in note
    (tmp_path / "eval" / "questions.yaml").write_text("- q: x\n", encoding="utf-8")
    _fake_eval(monkeypatch, {}, code=2)
    st, note = cc.eval_step(ctx, tmp_path / "l.log")
    assert st == "FAIL" and "intelkb eval failed" in note


def test_eval_step_compares_with_baseline(tmp_path, monkeypatch):
    base = _result({"fused": GOOD, "document": GOOD})
    seen = []
    ctx = _ctx(tmp_path, settings_file=_settings(tmp_path, base))
    _fake_eval(monkeypatch, _result({"fused": GOOD, "document": GOOD}), seen=seen)
    st, note = cc.eval_step(ctx, tmp_path / "l.log")
    assert st == "PASS", note
    cmd = seen[0]
    assert cmd[1:3] == ["-m", "intelkb.cli"] and "--compare" in cmd and cmd[cmd.index("--configs") + 1] == "fused,document"
    _fake_eval(monkeypatch, _result({"fused": [(False, 0.0)] * 3 + GOOD[3:], "document": GOOD}))
    st, note = cc.eval_step(ctx, tmp_path / "l.log")
    assert st == "FAIL" and "largest drop" in note and "fused" in note
    ctx.results.append(cc.Result("06-eval_regression", st, 1, note, "l.log"))
    md = cc.write_summary(ctx, final=True).read_text(encoding="utf-8")
    assert "## Eval against the baseline" in md and "| fused | hit@10 | 10 | 90.0 | 60.0 | +30 | FAIL |" in md


def test_save_baseline_keeps_old_logs_and_refuses_after_failures(tmp_path, monkeypatch):
    old = _result({"fused": GOOD, "document": GOOD}, label="old")
    s = _settings(tmp_path, old)
    lower = _result({"fused": [(False, 0.0)] * 3 + GOOD[3:], "document": GOOD}, label="new")
    ctx = _ctx(tmp_path, settings_file=s, save_baseline=True, reason="new question set agreed with Nate")
    _fake_eval(monkeypatch, lower)
    st, note = cc.eval_step(ctx, tmp_path / "l.log")
    assert st == "INFO" and "would FAIL" in note and "replaced on purpose" in note
    # another check failed: not saved
    ctx.results.append(cc.Result("01-pytest", "FAIL", 1, "exit code 1", "x.log"))
    st, note = cc.save_baseline_step(ctx, tmp_path / "s.log")
    assert st == "FAIL" and "01-pytest" in note
    assert json.loads((tmp_path / "eval" / "baseline.json").read_text(encoding="utf-8"))["label"] == "old"
    # all green: saved, old one kept beside it, logged
    ctx.results.clear()
    st, note = cc.save_baseline_step(ctx, tmp_path / "s.log")
    assert st == "PASS", note
    saved = json.loads((tmp_path / "eval" / "baseline.json").read_text(encoding="utf-8"))
    assert saved["label"] == "new" and saved["saved_as_baseline"]["reason"] == "new question set agreed with Nate"
    kept = tmp_path / "eval" / "baseline-20261206-120000.json"
    assert json.loads(kept.read_text(encoding="utf-8"))["label"] == "old"
    log = (tmp_path / "eval" / "baseline-log.md").read_text(encoding="utf-8")
    assert "new question set agreed with Nate" in log and "baseline-20261206-120000.json" in log


# ---- stress judging

def _stress_out(tmp_path, phases: dict) -> Path:
    out = tmp_path / "stress"
    out.mkdir(parents=True)
    (out / "report.md").write_text("# report\n", encoding="utf-8")
    for name, d in phases.items():
        (out / f"{name}.json").write_text(json.dumps(d), encoding="utf-8")
    return out


def test_stress_known_failures_are_named_new_ones_fail(tmp_path):
    known = ["must-not-merge pairs stay separate"]
    out = _stress_out(tmp_path, {
        "corpus": {"status": "PASS"},
        "invariants": {"status": "FAIL", "results": [{"name": known[0], "status": "FAIL"}, {"name": "b", "status": "PASS"}]},
        "final": {"status": "FAIL", "results": [{"name": known[0], "status": "FAIL"}], "degraded": []}})
    st, note, seen = cc.judge_stress(1, out, known)
    assert st == "PASS" and seen == known and "known failure" in note
    st, note, _ = cc.judge_stress(1, out, [])
    assert st == "FAIL" and known[0] in note
    assert cc.judge_stress(137, out, known)[0] == "FAIL"           # killed (out of memory)
    st, note, _ = cc.judge_stress(0, _stress_out(tmp_path / "x", {"a": {"status": "PASS"}}), known)
    assert st == "PASS" and "now pass" in note                     # a fixed bug is reported, to be removed


def test_stress_phase_failure_without_named_check_fails(tmp_path):
    out = _stress_out(tmp_path, {"faults": {"status": "FAIL", "error": "boom"}})
    st, note, _ = cc.judge_stress(1, out, ["anything"])
    assert st == "FAIL" and "faults" in note
    clean = _stress_out(tmp_path / "y", {})
    assert cc.judge_stress(0, clean, [])[0] == "PASS"
    (clean / "report.md").unlink()
    assert cc.judge_stress(0, clean, [])[0] == "FAIL"                # stopped before the report


def test_shipped_known_failures_are_listed_in_settings():
    eff, shipped = cc.read_check_settings(None)
    assert shipped["stress_known_failures"] == []   # the same-name bug it once listed is fixed
    assert shipped["max_drop_points"] == 2 and shipped["eval_configs"] == ["fused", "document"]


# ---- CI templates

CI_YAML = ["ci/.gitlab-ci.yml", "ci/.gitea/workflows/check.yml", "ci/azure-pipelines.yml",
           "ci/bamboo-specs/bamboo.yml"]


@pytest.mark.parametrize("rel", CI_YAML)
def test_ci_templates_parse_and_run_the_gate_offline(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    assert isinstance(data, dict) and data
    assert "check_change" in text and "check-results" in text
    code = "\n".join(ln.split("#")[0] for ln in text.splitlines())
    for bad in ("https://", "http://", "image:", "docker", "pip install"):
        assert bad not in code, f"{rel}: '{bad}' (no internet, no container pulls)"


def test_ci_templates_trigger_on_merge_requests_and_nightly():
    gl = yaml.safe_load((ROOT / "ci/.gitlab-ci.yml").read_text(encoding="utf-8"))
    rules = " ".join(r["if"] for r in gl["workflow"]["rules"])
    assert "merge_request_event" in rules and "schedule" in rules
    assert gl["check:windows"]["artifacts"]["reports"]["junit"] == "check-results/*/junit.xml"
    gt = yaml.safe_load((ROOT / "ci/.gitea/workflows/check.yml").read_text(encoding="utf-8"))
    on = gt[True]                                   # YAML 1.1 reads the key `on` as True
    assert "pull_request" in on and on["schedule"][0]["cron"]
    az = yaml.safe_load((ROOT / "ci/azure-pipelines.yml").read_text(encoding="utf-8"))
    assert az["pr"] and az["schedules"][0]["always"] is True
    jf = (ROOT / "ci/Jenkinsfile").read_text(encoding="utf-8")
    assert "cron(" in jf and "check_change.ps1" in jf and "junit" in jf and "archiveArtifacts" in jf
    assert jf.count("{") == jf.count("}")
    sh = (ROOT / "ci/linux_check.sh").read_text(encoding="utf-8")
    assert "--no-index" in sh and "scripts/check_change.py" in sh


def test_ci_files_hold_no_secrets():
    """A secret-looking name may only take its value from the server (${{ ... }}, $(...)), never a literal."""
    import re
    pat = re.compile(r"(password|passwd|token|api_key|secret)\w*\s*[:=]\s*(?!\$\{\{|\$\()[\"']?[A-Za-z0-9_\-]{8,}", re.I)
    for p in [ROOT / r for r in CI_YAML] + [ROOT / "ci/Jenkinsfile", ROOT / "ci/linux_check.sh"]:
        t = p.read_text(encoding="utf-8")
        assert not pat.search(t), f"{p.name}: {pat.search(t).group(0)}"
        assert "glpat-" not in t
