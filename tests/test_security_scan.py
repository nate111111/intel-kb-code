"""scripts/security_scan.py: never fails the build or install; scans pins without re-resolution; readable audit table."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "security_scan.py"


def run(*args, cwd=None):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return p.returncode, p.stdout + p.stderr


def test_audit_table_marks_accepted_and_open(tmp_path):
    rep = {"dependencies": [{"name": "transformers", "version": "4.57.6", "vulns": [
        {"id": "PYSEC-2026-2289", "fix_versions": ["5.3.0"], "aliases": []},
        {"id": "PYSEC-9999-1", "fix_versions": [], "aliases": []}]},
        {"name": "pypdf", "version": "6.21.2", "vulns": []}]}
    j = tmp_path / "pip-audit.json"
    j.write_text(json.dumps(rep), encoding="utf-8")
    out = tmp_path / "pip-audit.txt"
    exc = tmp_path / "exceptions.toml"
    exc.write_text('[[exception]]\nid = "PYSEC-2026-2289"\npackage = "transformers"\nreason = "test"\n'
                   'review_by = "2027-03-01"\n', encoding="utf-8")
    code, text = run("audit-table", j, "--exceptions", exc, "--out", out)
    assert code == 0
    assert "2 known vulnerabilities in 1 package(s); 1 open, 1 accepted" in text
    assert "PYSEC-9999-1" in out.read_text(encoding="utf-8")


def test_missing_inputs_only_warn(tmp_path):
    assert run("audit-table", tmp_path / "nope.json")[0] == 0
    code, text = run("osv", "--exe", tmp_path / "nope.exe", "--cache", tmp_path / "c", "--lock", tmp_path / "p.txt",
                     "--report", tmp_path / "r.txt")
    assert code == 0 and "skipped" in text


@pytest.mark.skipif(sys.platform == "win32", reason="fake scanner is a shell script")
def test_osv_falls_back_to_sbom_and_never_fails(tmp_path):
    fake = tmp_path / "osv-scanner"
    fake.write_text("#!/bin/sh\ncase \"$*\" in *--no-resolve*) echo 'unknown flag' >&2; exit 127;; esac\n"
                    "case \"$*\" in *sbom.cdx.json*) echo 'found 151 packages'; exit 0;; esac\nexit 127\n")
    fake.chmod(0o755)
    (tmp_path / "p.txt").write_text("x==1\n")
    (tmp_path / "sbom.cdx.json").write_text("{}")
    code, text = run("osv", "--exe", fake, "--cache", tmp_path / "c", "--lock", tmp_path / "p.txt",
                     "--sbom", tmp_path / "sbom.cdx.json", "--report", tmp_path / "r.txt", "--timeout", "10")
    assert code == 0 and "no known vulnerabilities" in text
    report = (tmp_path / "r.txt").read_text(encoding="utf-8")
    assert "pins, no re-resolution: exit 127" in report and "CycloneDX SBOM: exit 0" in report


@pytest.mark.skipif(sys.platform == "win32", reason="fake scanner is a shell script")
def test_osv_hang_is_cut_by_timeout(tmp_path):
    fake = tmp_path / "osv-scanner"
    fake.write_text("#!/bin/sh\nsleep 30\n")
    fake.chmod(0o755)
    (tmp_path / "p.txt").write_text("x==1\n")
    code, text = run("osv", "--exe", fake, "--cache", tmp_path / "c", "--lock", tmp_path / "p.txt",
                     "--report", tmp_path / "r.txt", "--timeout", "1")
    assert code == 0 and "did not run" in text
    assert "timed out" in (tmp_path / "r.txt").read_text(encoding="utf-8")
