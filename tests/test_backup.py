"""Backup, restore and the restore drill (intelkb/backup.py)."""
from __future__ import annotations

import zipfile

from intelkb import backup as bk
from intelkb.pipeline import nightly
from test_core import env  # noqa: F401  (shared fixture)


def test_backup_restore_verify(env, tmp_path):
    s, kb, tmp = env
    nightly(kb, ignore_window=True)
    zips = bk.backup(s, ["t"], tmp_path / "bk")
    assert len(zips) == 1
    names = zipfile.ZipFile(zips[0]).namelist()
    assert bk.MANIFEST in names and any(n.startswith("index/") for n in names)
    assert not any(n.startswith("repo/") for n in names)            # has git_remote: repo comes from Git
    r = bk.restore(zips[0], tmp_path / "restored")
    assert r["bad"] == [] and r["files"] > 0
    rows = bk.verify(s, "t", r["dir"], s.kb_repo("t"))
    assert not [x for x in rows if x[0] is False], rows
    assert any(x[1] == "search index opens" and x[0] for x in rows)


def test_drill_passes_and_detects_corruption(env, tmp_path):
    s, kb, tmp = env
    nightly(kb, ignore_window=True)
    ok, lines = bk.drill(s, ["t"])
    assert ok and lines[-1] == "PASS restore drill"
    # corrupt one file inside a backup: restore must report the mismatch
    z = bk.backup(s, ["t"], tmp_path / "bk")[0]
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(z) as src, zipfile.ZipFile(bad, "w") as dst:
        victim = next(n for n in src.namelist() if n.startswith("index/") and n.endswith(".json"))
        for n in src.namelist():
            dst.writestr(n, b"corrupt" if n == victim else src.read(n))
    r = bk.restore(bad, tmp_path / "r2")
    assert victim in r["bad"]


def test_local_only_kb_includes_repo(env, tmp_path):
    s, kb, tmp = env
    s.kb("t")["git_remote"] = ""
    z = bk.backup(s, ["t"], tmp_path / "bk", include_originals=False)[0]
    names = zipfile.ZipFile(z).namelist()
    assert any(n.startswith("repo/") for n in names) and not any(n.startswith("originals/") for n in names)
