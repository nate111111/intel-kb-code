"""Smoke test for the stress harness: a tiny --quick run end to end.

The run itself may report FAIL for real bugs it finds; this test only checks that the
harness runs, writes every phase file and the report, and skips phases whose modules
(stress.fake_llm, stress.load, stress.soak, ...) are not present.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(not (ROOT / "stress" / "run.py").exists(), reason="stress harness not present")


def _have(mod: str) -> bool:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    try:
        return importlib.util.find_spec(f"stress.{mod}") is not None
    except Exception:                                             # noqa: BLE001
        return False


def test_stress_quick_run(tmp_path):
    out = tmp_path / "stress"
    env = {k: v for k, v in os.environ.items() if k not in ("INTELKB_PROFILE", "INTELKB_LANGUAGE")}
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    phases = "corpus,baseline,invariants,http,faults,load,soak,restore,final"
    proc = subprocess.run(
        [sys.executable, "-m", "stress.run", "--out", str(out), "--quick", "--n", "10",
         "--soak-rounds", "1", "--soak-seconds", "5", "--phases", phases],
        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=1800)
    assert proc.returncode in (0, 1), proc.stdout[-3000:] + proc.stderr[-3000:]

    for ph in phases.split(","):
        f = out / f"{ph}.json"
        assert f.exists(), f"{ph}.json missing\n{proc.stdout[-2000:]}"
        res = json.loads(f.read_text(encoding="utf-8"))
        assert "error" not in res, f"{ph} crashed: {res.get('error')}\n{res.get('traceback')}"

    assert json.loads((out / "corpus.json").read_text(encoding="utf-8"))["status"] == "PASS"
    assert json.loads((out / "baseline.json").read_text(encoding="utf-8"))["status"] == "PASS"
    inv = json.loads((out / "invariants.json").read_text(encoding="utf-8"))
    assert inv["results"], "no invariant results"
    assert all(r["status"] in ("PASS", "FAIL", "WARN", "INFO", "SKIP") for r in inv["results"])

    for ph, mod in (("http", "fake_llm"), ("load", "load"), ("soak", "soak")):
        if not _have(mod):
            st = json.loads((out / f"{ph}.json").read_text(encoding="utf-8"))["status"]
            assert st == "SKIP", f"{ph} should SKIP without stress.{mod}, got {st}"

    report = (out / "report.md").read_text(encoding="utf-8")
    assert "Verdict" in report or "verdict" in report
