"""Data format versioning: format.yaml, guards on writes and reads, `intelkb migrate` (migrations/)."""
from __future__ import annotations

import subprocess
import types

import pytest
import yaml

from intelkb import migrations
from intelkb.migrations import FormatError
from test_core import env  # noqa: F401  (shared fixture: KB with two markdown docs, fake LLM/embeddings)


def _git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def _make_old(kb):
    """Turn the KB into one created before versioning: no format.yaml on main, no local sidecar."""
    (kb.repo_path / "format.yaml").unlink()
    _git(kb.repo_path, "commit", "-qam", "drop format.yaml (simulate an old repo)")
    (migrations.local_dir(kb) / migrations.LOCAL_FILE).unlink(missing_ok=True)


def test_new_kb_is_stamped_and_writes_allowed(env):  # noqa: F811
    s, kb, tmp = env
    assert migrations.repo_format(kb.repo_path) == migrations.CURRENT_FORMAT == 1
    st = migrations.check(kb, "write")
    assert st.state == "ok" and migrations.local_format(kb) == 1     # sidecar stamped on first write


def test_old_repo_refuses_writes_allows_reads(env):  # noqa: F811
    from intelkb.locks import kb_write_lock
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    _make_old(kb)
    st = migrations.status(kb)
    assert st.repo == 0 and st.state == "older"
    assert migrations.check(kb, "read").state == "older"             # [format] allow_read_older = true
    with pytest.raises(FormatError, match="intelkb migrate"):
        with kb_write_lock(kb, what="ingest"):
            pass
    log = nightly(kb, ignore_window=True)
    assert log.failed and "intelkb migrate" in log.failed[0]["error"] and not log.ingested
    s.data.setdefault("format", {})["allow_read_older"] = False
    with pytest.raises(FormatError):
        migrations.check(kb, "read")


def test_newer_data_refused_for_reads_and_writes(env):  # noqa: F811
    s, kb, tmp = env
    migrations.stamp(kb.repo_path, migrations.CURRENT_FORMAT + 1)
    for mode in ("read", "write"):
        with pytest.raises(FormatError, match="older than the data"):
            migrations.check(kb, mode)
    with pytest.raises(FormatError):
        migrations.run(kb)


def test_dry_run_then_migrate_old_repo_on_branch(env):  # noqa: F811
    s, kb, tmp = env
    _make_old(kb)
    head = _git(kb.repo_path, "rev-parse", "main")
    plan = migrations.run(kb, dry_run=True)
    assert plan["from"] == 0 and plan["to"] == 1 and [x["step"] for x in plan["steps"]] == ["m0001_baseline"]
    assert plan["changes"]["m0001_baseline"]["files"] == 0 and plan["branch"] is None
    assert _git(kb.repo_path, "rev-parse", "main") == head and not (kb.repo_path / "format.yaml").exists()
    res = migrations.run(kb)
    assert res["branch"].startswith("migrate/0-1-") and res["merge_request"] is None     # provider none
    assert _git(kb.repo_path, "rev-parse", "main") == head                              # never main
    on_branch = yaml.safe_load(_git(kb.repo_path, "show", f"{res['branch']}:format.yaml"))
    assert on_branch["format"] == 1 and on_branch["history"][-1]["steps"] == ["m0001_baseline"]
    with pytest.raises(FormatError):                  # still refused until the branch is merged
        migrations.check(kb, "write")
    _git(kb.repo_path, "merge", "-q", "--ff-only", res["branch"])
    assert migrations.check(kb, "write").state == "ok"
    assert "] migrate | " in (kb.repo_path / "log.md").read_text(encoding="utf-8")


def test_merge_local_for_kb_without_remote(env, tmp_path):  # noqa: F811
    from intelkb.config import load
    from intelkb.kb import KB, Shared
    s, kb, tmp = env
    s2 = load(overrides={"workspace": {"root": (tmp_path / "w").as_posix()},
                         "kb": [{"name": "solo", "git_remote": ""}], "git": {"provider": "none"},
                         "llm": {"provider": "fake"}, "embeddings": {"mode": "fake"}})
    k2 = KB("solo", Shared(s2)).ensure()
    _make_old(k2)
    res = migrations.run(k2, merge_local=True)
    assert res.get("merged_locally") and migrations.check(k2, "write").state == "ok"


def test_sample_v1_to_v2_migration(env, monkeypatch):  # noqa: F811
    """A step defined only here (format 2): renames a fact field on a branch; idempotent."""
    s, kb, tmp = env
    calls = []

    def apply(view, dry_run):
        changed = []
        for p in sorted((view.repo_path / "sources").glob("*/source.yaml")):
            rec = yaml.safe_load(p.read_text(encoding="utf-8"))
            if "title" in rec and "display_title" not in rec:
                changed.append(p.relative_to(view.repo_path).as_posix())
                if not dry_run:
                    rec["display_title"] = rec["title"]
                    p.write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8")
        calls.append((str(view.repo_path), dry_run, len(changed)))
        return {"changed": changed, "notes": []}

    from intelkb.pipeline import nightly
    nightly(kb, ignore_window=True)                 # format 1: ingests the two documents
    n_sources = len(list((kb.repo_path / "sources").glob("*/source.yaml")))
    assert n_sources == 2
    step = types.SimpleNamespace(__name__="intelkb.migrations.m0002_display_title", TO=2,
                                 SUMMARY="add display_title to source.yaml", apply=apply)
    monkeypatch.setattr(migrations, "STEPS", [*migrations.STEPS, step])
    monkeypatch.setattr(migrations, "CURRENT_FORMAT", 2)
    assert migrations.status(kb).state == "older"
    with pytest.raises(FormatError):
        migrations.check(kb, "write")
    dry = migrations.run(kb, dry_run=True)
    assert dry["changes"]["m0002_display_title"]["files"] == n_sources and calls[-1][1] is True
    assert not any("display_title" in p.read_text(encoding="utf-8")
                   for p in (kb.repo_path / "sources").glob("*/source.yaml"))
    res = migrations.run(kb)
    assert res["branch"].startswith("migrate/1-2-") and calls[-1] [1:] == (False, n_sources)
    fy = yaml.safe_load(_git(kb.repo_path, "show", f"{res['branch']}:format.yaml"))
    assert fy["format"] == 2 and fy["history"][-1]["from"] == 1
    sid = sorted((kb.repo_path / "sources").glob("*/source.yaml"))[0].parent.name
    rec = yaml.safe_load(_git(kb.repo_path, "show", f"{res['branch']}:sources/{sid}/source.yaml"))
    assert rec["display_title"] == rec["title"]
    _git(kb.repo_path, "merge", "-q", "--ff-only", res["branch"])
    assert migrations.run(kb, dry_run=True)["steps"] == []          # idempotent: nothing left to do
