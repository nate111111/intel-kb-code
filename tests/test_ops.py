"""Operations: proposal branches that stay mergeable, write lock, log.md, gap log, wider checks,
original files. Run: python -m pytest -q tests/test_ops.py  (no network, fake LLM/embeddings)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from intelkb import checks, config, curator, gaps, kblog, originals, proposals
from intelkb.locks import LockBusy, kb_lock_path, write_lock

BOT = {"GIT_AUTHOR_NAME": "intelkb-bot", "GIT_AUTHOR_EMAIL": "bot@x",
       "GIT_COMMITTER_NAME": "intelkb-bot", "GIT_COMMITTER_EMAIL": "bot@x"}


def _settings(tmp: Path, extra: str = "") -> Path:
    st = tmp / "settings.toml"
    st.write_text(f'''[workspace]
root = "{(tmp / 'data').as_posix()}"
inbox = "{(tmp / 'inbox').as_posix()}"
[[kb]]
name = "t"
git_remote = "{(tmp / 'remote.git').as_posix()}"
web_file_url = "https://git/x/{{path}}#{{anchor}}"
[git]
provider = "none"
author_name = "intelkb-bot"
[llm]
provider = "fake"
[embeddings]
mode = "fake"
[ocr]
mode = "none"
[vision]
mode = "off"
[confluence]
mode = "off"
[search]
sources = ["kb"]
multi_query = 0
[schedule]
priority = "normal"
[review]
preset = "strict"              # these tests are about branches a person merges
[facts]
change_handling = "dispute"
[sources]
keep_originals = "local"       # these tests check the local store; "both" has its own test (test_safety_undo.py)
{extra}
''', encoding="utf-8")
    return st


@pytest.fixture()
def env(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(tmp_path / "remote.git")], check=True)
    docs = tmp_path / "docs"; docs.mkdir()
    (docs / "base.md").write_text("# Base\n\nCore Banking depends on Ledger Hub.\n", encoding="utf-8")
    for k, v in BOT.items():
        monkeypatch.setenv(k, v)
    s = config.load(_settings(tmp_path))
    from intelkb.kb import KB, Shared
    kb = KB("t", Shared(s)).ensure()
    (kb.repo_path / "sources.yaml").write_text(f'folders:\n  - path: "{docs.as_posix()}"\n', encoding="utf-8")
    return s, kb, tmp_path, docs


class Human:
    """A person working in their own clone of the KB repo (merging merge requests)."""

    def __init__(self, tmp: Path):
        self.dir = tmp / "human"
        if not self.dir.exists():
            subprocess.run(["git", "clone", "-q", str(tmp / "remote.git"), str(self.dir)], check=True)
        self.env = {**os.environ, "GIT_AUTHOR_NAME": "Nate", "GIT_COMMITTER_NAME": "Nate",
                    "GIT_AUTHOR_EMAIL": "n@x", "GIT_COMMITTER_EMAIL": "n@x"}

    def git(self, *a, check=True):
        return subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=self.dir, check=check,
                              capture_output=True, text=True, env=self.env)

    def merge(self, branch: str) -> subprocess.CompletedProcess:
        self.git("fetch", "-q", "origin", "--prune")
        self.git("checkout", "-q", "main")
        self.git("reset", "-q", "--hard", "origin/main")
        r = self.git("merge", "--no-ff", f"origin/{branch}", "-m", f"Merge {branch}", check=False)
        if r.returncode == 0:
            self.git("push", "-q", "origin", "main")
        return r


def _first_round(kb, tmp):
    """Nightly + human merge, so 'Core Banking' exists on main."""
    from intelkb.pipeline import nightly, poll
    log = nightly(kb, ignore_window=True)
    assert log.merge_requests, log.failed
    assert Human(tmp).merge(log.merge_requests[0]["branch"]).returncode == 0
    res = poll(kb)
    assert res["changed"]
    kb.reload()
    return log


def _add_source(kb, docs: Path, name: str, text: str) -> str:
    from intelkb.pipeline import RunLog, ingest_file
    (docs / name).write_text(text, encoding="utf-8")
    log = RunLog(kb.name)
    ingest_file(kb, docs / name, log)
    assert kb.git.commit_all(f"ingest {name}")
    kb.git.push_main()
    kb.reload()
    return log.ingested[0]["source_id"]


def _propose(kb, agent, subject, prop, value, quote, sid):
    res = curator.agent_proposal(kb, agent, subject, "System", prop, value, quote, sid)
    assert res["ok"], res
    out = proposals.submit_agent_proposal(kb, agent, res)
    assert out.get("branch"), out
    return out["branch"]


# ------------------------------------------------------------------ concurrency
def test_two_proposals_same_entity_rebuilt_and_merge_cleanly(env):
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    sid = _add_source(kb, docs, "more.md", "# More\n\nCore Banking depends on Card Switch.\n"
                                            "Core Banking is owned by Finance IT.\n")
    b1 = _propose(kb, "agent-one", "Core Banking", "depends_on", "Card Switch", "Core Banking depends on Card Switch.", sid)
    b2 = _propose(kb, "agent-two", "Core Banking", "owned_by", "Finance IT", "Core Banking is owned by Finance IT.", sid)
    rec2 = next(r for r in proposals.load_records(kb) if r["branch"] == b2)
    assert rec2["base_commit"] and "entities/System/core-banking.md" in rec2["base_blobs"]
    body = (proposals.pending_dir(kb) / f"{b2.replace('/', '_')}.md").read_text(encoding="utf-8")
    assert "base_commit:" in body
    h = Human(tmp)
    assert h.merge(b1).returncode == 0
    res = poll(kb)
    assert b1 in res["branches"]["merged"] and b2 in res["branches"]["rebuilt"], res
    r = h.merge(b2)                                    # rebuilt on the new main: no conflict
    assert r.returncode == 0, r.stdout + r.stderr
    res = poll(kb)
    assert b2 in res["branches"]["merged"]
    kb.reload()
    e = kb.store.get("sys/core-banking")
    props = {f["property"]: f for f in e.facts}
    assert {"depends_on", "owned_by"} <= set(props)
    assert props["owned_by"]["verified_by"] == "Nate"
    log = (kb.repo_path / "log.md").read_text(encoding="utf-8")
    assert f"] merge | {b1} by Nate" in log and f"] rebuild | {b2} rebuilt" in log
    assert "merge |" in kb.git.git("show", "origin/main:log.md")     # committed and pushed


def test_conflicting_value_marked_stale_base(env):
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    sid = _add_source(kb, docs, "own.md", "# Owners\n\nCore Banking is owned by Finance IT.\n"
                                           "Core Banking is owned by Treasury Ops.\n")
    b1 = _propose(kb, "a1", "Core Banking", "owned_by", "Finance IT", "Core Banking is owned by Finance IT.", sid)
    b2 = _propose(kb, "a2", "Core Banking", "owned_by", "Treasury Ops", "Core Banking is owned by Treasury Ops.", sid)
    h = Human(tmp)
    assert h.merge(b1).returncode == 0
    res = poll(kb)
    assert b2 in res["branches"]["stale_base"], res
    rec = next(r for r in proposals.load_records(kb) if r["branch"] == b2)
    assert rec["stale_base"] and any(c["kind"] == "dispute" for c in rec["changes"])
    body = (proposals.pending_dir(kb) / f"{b2.replace('/', '_')}.md").read_text(encoding="utf-8")
    assert body.startswith("**stale-base:**")
    assert h.merge(b2).returncode == 0                 # still merges cleanly, as a dispute
    poll(kb); kb.reload()
    owned = [f for f in kb.store.get("sys/core-banking").facts if f["property"] == "owned_by"]
    assert len(owned) == 2 and all(f["status"] == "disputed" for f in owned)   # nothing overwritten


def test_redundant_proposal_closed(env):
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    sid = _add_source(kb, docs, "dup.md", "# Dup\n\nCore Banking depends on Card Switch.\n")
    q = "Core Banking depends on Card Switch."
    b1 = _propose(kb, "a1", "Core Banking", "depends_on", "Card Switch", q, sid)
    b2 = _propose(kb, "a2", "Core Banking", "depends_on", "Card Switch", q, sid)
    assert Human(tmp).merge(b1).returncode == 0
    res = poll(kb)
    assert b2 in res["branches"]["redundant"], res
    assert kb.git.remote_head(b2) is None                # branch deleted on the server


def test_human_edited_branch_left_alone(env):
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    sid = _add_source(kb, docs, "x.md", "# X\n\nCore Banking depends on Card Switch.\nCore Banking is owned by Finance IT.\n")
    b1 = _propose(kb, "a1", "Core Banking", "depends_on", "Card Switch", "Core Banking depends on Card Switch.", sid)
    b2 = _propose(kb, "a2", "Core Banking", "owned_by", "Finance IT", "Core Banking is owned by Finance IT.", sid)
    h = Human(tmp)
    h.git("fetch", "-q", "origin")
    h.git("checkout", "-q", "-B", "edit", f"origin/{b2}")
    (h.dir / "NOTE.md").write_text("reviewer note\n", encoding="utf-8")
    h.git("add", "NOTE.md"); h.git("commit", "-q", "-m", "note"); h.git("push", "-q", "origin", f"edit:{b2}")
    assert h.merge(b1).returncode == 0
    res = poll(kb)
    assert b2 in res["branches"]["human_edited"]
    assert kb.git.remote_head(b2) == h.git("rev-parse", "edit").stdout.strip()   # not force-pushed


def test_push_main_rebases_and_reapplies(env):
    s, kb, tmp, docs = env
    g = kb.git
    h = Human(tmp)
    (h.dir / "remote.txt").write_text("from the server\n", encoding="utf-8")
    h.git("add", "remote.txt"); h.git("commit", "-q", "-m", "server side"); h.git("push", "-q", "origin", "main")
    (kb.repo_path / "local.txt").write_text("local\n", encoding="utf-8")
    g.commit_all("local commit")
    assert g.push_main()                                 # rejected once, rebased, pushed
    assert "remote.txt" in g.git("ls-tree", "--name-only", "origin/main")
    # conflicting edit of the same file -> reapply on the server's main
    h.git("pull", "-q", "origin", "main")
    (h.dir / "shared.txt").write_text("server version\n", encoding="utf-8")
    h.git("add", "shared.txt"); h.git("commit", "-q", "-m", "server edit"); h.git("push", "-q", "origin", "main")
    (kb.repo_path / "shared.txt").write_text("bot version\n", encoding="utf-8")
    g.commit_all("bot edit")
    kblog.log_event(kb, "check", "uncommitted line survives the reset")
    called = []

    def redo():
        called.append(1)
        (kb.repo_path / "shared2.txt").write_text("redone\n", encoding="utf-8")
        g.commit_all("bot edit, redone")
    assert g.push_main(redo)
    assert called and g.git("show", "origin/main:shared.txt") == "server version"
    assert "uncommitted line survives" in (kb.repo_path / "log.md").read_text(encoding="utf-8")


def test_main_is_never_force_pushed(env):
    s, kb, tmp, docs = env
    with pytest.raises(Exception):
        kb.git.force_push_branch("main")


# ------------------------------------------------------------------ write lock
def test_write_lock_reentrant_and_cross_process(env, tmp_path):
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    lp = kb_lock_path(kb)
    with write_lock(lp, 1):
        with write_lock(lp, 1):                          # same thread: re-entrant
            pass
    holder = subprocess.Popen([sys.executable, "-c", (
        "import sys, time; sys.path.insert(0, %r)\n"
        "from intelkb.locks import write_lock\n"
        "from pathlib import Path\n"
        "with write_lock(Path(%r), 5, 'test holder'):\n"
        "    print('held', flush=True); time.sleep(4)\n") % (str(Path(__file__).resolve().parents[1]), str(lp))],
        stdout=subprocess.PIPE, text=True)
    assert holder.stdout.readline().strip() == "held"
    try:
        with pytest.raises(LockBusy):
            with write_lock(lp, 0):
                pass
        assert "skipped" in poll(kb)                      # poll does not wait for the nightly run
    finally:
        holder.wait(10)
    with write_lock(lp, 2):                              # released when the process ends
        pass


def test_agent_proposal_queued_while_busy(env):
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    sid = _add_source(kb, docs, "q.md", "# Q\n\nCore Banking depends on Card Switch.\n")
    res = curator.agent_proposal(kb, "a1", "Core Banking", "System", "depends_on", "Card Switch",
                                 "Core Banking depends on Card Switch.", sid)
    out = proposals.enqueue(kb, "a1", res)
    assert out["status"] == "queued" and list(proposals.queue_dir(kb).glob("*.json"))
    h = Human(tmp)
    (h.dir / "bump.txt").write_text("x\n", encoding="utf-8")
    h.git("pull", "-q", "origin", "main"); h.git("add", "bump.txt"); h.git("commit", "-q", "-m", "bump")
    h.git("push", "-q", "origin", "main")
    r = poll(kb)
    assert r.get("queued_opened") == 1 and not list(proposals.queue_dir(kb).glob("*.json"))
    assert any(rec["kind"] == "proposal" for rec in proposals.load_records(kb))


# ------------------------------------------------------------------ log.md
def test_log_md_events_are_greppable(env):
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    text = (kb.repo_path / "log.md").read_text(encoding="utf-8")
    lines = [l for l in text.splitlines() if l.startswith("## [")]
    assert all(re.match(r"^## \[\d{4}-\d{2}-\d{2} \d{2}:\d{2}\] \w[\w-]* \| ", l) for l in lines)
    kinds = {e["kind"] for e in kblog.read_events(kb)}
    assert {"ingest", "review", "merge", "check"} <= kinds, kinds
    assert "] ingest | base | doc-" in text
    assert "ingest |" in kb.git.git("show", "origin/main:log.md")


# ------------------------------------------------------------------ gaps
def test_gap_log_and_digest(env):
    from intelkb.pipeline import RunLog, digest, ingest_file
    s, kb, tmp, docs = env
    log = RunLog(kb.name)
    ingest_file(kb, docs / "base.md", log)
    kb.reload(); kb.index.sync(kb.repo_path, kb.store)
    srch = kb.searcher(log_gaps=True)
    srch.search("Ledger Hub", agent="researcher-1")            # documents mention it, no approved facts
    srch.search("ledger hub?", agent="researcher-2")
    srch.search("zebra quantum widget")                         # nothing at all
    kb.searcher().search("zebra quantum widget")                # eval-style search: not logged
    rows = gaps.load(gaps.gaps_path(kb))
    assert len(rows) == 3
    groups = gaps.report(kb)
    top = groups[0]
    assert top["count"] == 2 and top["suggestion"].startswith("facts missing") and "researcher-1" in top["agents"]
    assert any(g["suggestion"].startswith("not covered") for g in groups)
    text = digest(kb, log).read_text(encoding="utf-8")
    assert "## Gaps" in text and "2x" in text


def test_gaps_cli(env, capsys):
    from intelkb.cli import main
    s, kb, tmp, docs = env
    gaps.record(gaps.gaps_path(kb), "who owns the vault", [], "x")
    assert main(["--settings", str(tmp / "settings.toml"), "gaps", "--days", "1"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["groups"][0]["query"] == "who owns the vault"


# ------------------------------------------------------------------ wider checks
def test_wider_checks(env):
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    repo = kb.repo_path
    (repo / "wiki").mkdir(exist_ok=True)
    (repo / "wiki" / "_tree.yaml").write_text(yaml.safe_dump({"topics": [
        {"id": "banking", "title": "Banking", "entities": ["sys/core-banking"]},
        {"id": "hr", "title": "HR", "keywords": ["payroll"]}]}), encoding="utf-8")
    (repo / "wiki" / "old.md").write_text("---\ntopic: old\n---\n# Old\n\nSomething [f-00000000].\n"
                                          "See [x](missing.md) and [[entities/System/nope]].\n", encoding="utf-8")
    from intelkb.entities import Entity
    kb.store.upsert(Entity("sys/core-bankin", "System", "Core Bankin"))      # near duplicate
    kb.store.upsert(Entity("sys/lonely", "System", "Lonely", facts=[{"id": "f-12345678", "property": "depends_on",
                    "value": "sys/core-banking", "status": "verified", "evidence": []}]))
    (docs / "base.md").write_text("# Base\n\nCore Banking now depends on something else.\n", encoding="utf-8")
    from intelkb.pipeline import RunLog, ingest_file
    ingest_file(kb, docs / "base.md", RunLog(kb.name))                         # quote gone in v2
    for c in (repo / "cards").glob("*.md"):
        c.unlink()                                                             # sources without cards
    kb.reload()
    found = {i["check"] for i in checks.run(kb)}
    assert {"orphan_page", "dangling_fact_id", "broken_link", "empty_topic", "uncovered_entity",
            "near_duplicate", "uncarded_source", "outdated_quote"} <= found, found
    assert all(i["severity"] == "warning" for i in checks.run(kb))


# ------------------------------------------------------------------ originals
def test_originals_kept_content_addressed(env):
    from intelkb.pipeline import RunLog, ingest_file
    s, kb, tmp, docs = env
    (docs / "copy.md").write_text((docs / "base.md").read_text(encoding="utf-8"), encoding="utf-8")
    log = RunLog(kb.name)
    ingest_file(kb, docs / "base.md", log)
    ingest_file(kb, docs / "copy.md", log)
    store = originals.local_dir(kb)
    files = list(store.iterdir())
    assert len(files) == 1                                          # same bytes, stored once
    sha = originals.sha256_file(docs / "base.md")
    assert files[0].name == f"{sha}.md"
    for i in log.ingested:
        v = kb.registry.record(i["source_id"])["versions"][-1]
        assert v["original_sha256"] == sha and v["original_store"] == "local" and v["original_size"] > 0
        assert originals.original_path(kb, i["source_id"]) == str(files[0])
    before = files[0].stat().st_mtime_ns
    (docs / "base.md").write_text("# Base\n\nChanged.\n", encoding="utf-8")
    ingest_file(kb, docs / "base.md", RunLog(kb.name))
    assert len(list(store.iterdir())) == 2 and files[0].stat().st_mtime_ns == before   # never overwritten
    rec = kb.registry.record(log.ingested[0]["source_id"])
    assert [v["version"] for v in rec["versions"]] == [1, 2] and rec["versions"][0]["original_sha256"] == sha


def test_originals_none_and_lfs_fallback(env, monkeypatch):
    from intelkb.pipeline import RunLog, ingest_file
    s, kb, tmp, docs = env
    s.data.setdefault("sources", {})["keep_originals"] = "none"
    log = RunLog(kb.name)
    ingest_file(kb, docs / "base.md", log)
    assert not originals.local_dir(kb).exists()
    assert "original_sha256" not in kb.registry.record(log.ingested[0]["source_id"])["versions"][-1]
    s.data["sources"]["keep_originals"] = "git_lfs"
    monkeypatch.setattr(originals, "_lfs_available", lambda repo: False)
    rec = originals.keep_file(kb, docs / "base.md")
    assert rec["original_store"] == "local" and rec["original_warnings"]


def test_doctor_reports_originals(env, capsys):
    from intelkb import doctor
    from intelkb.pipeline import RunLog, ingest_file
    s, kb, tmp, docs = env
    ingest_file(kb, docs / "base.md", RunLog(kb.name))
    doctor.run(s, [kb])
    assert "originals  - local: 1 files" in capsys.readouterr().out


# ------------------------------------------------------------------ review policy x operations (integration)
def _policy(s, preset="balanced", **kinds):
    s.data.setdefault("review", {})["preset"] = preset
    s.data["review"]["kinds"] = dict(kinds)
    s.data["review"]["audit_rate"] = 0.0
    s.data["review"].update(audit_min_per_week=0, audit_new_sources=False, audit_borderline_margin=0,
                            ai_scope="any")      # AI approvals land on main (E3/E6 tested elsewhere)
    s.data.setdefault("facts", {})["change_handling"] = "supersede_if_newer"


def test_balanced_nightly_logs_review_and_pushes_main(env):
    from intelkb.pipeline import nightly
    s, kb, tmp, docs = env
    _policy(s)
    log = nightly(kb, ignore_window=True)
    assert log.ai_approved and not log.merge_requests, (log.failed, log.to_person)
    kb.reload()
    f = next(f for e in kb.store.all() for f in e.facts if f["property"] == "depends_on")
    assert f["status"] == "ai_verified" and str(f["verified_by"]).startswith("ai:")
    assert "depends_on" in kb.git.git("show", "origin/main:entities/System/core-banking.md")   # pushed
    text = (kb.repo_path / "log.md").read_text(encoding="utf-8")
    assert "] review | " in text and "approved without a person" in text
    rows = [json.loads(l) for l in (kb.repo_path / "review" / "decisions.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    assert any(r["by"].startswith("ai:") and r["decision"] == "approve" for r in rows)


def test_agent_proposal_routed_by_policy(env):
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    _policy(s)
    sid = _add_source(kb, docs, "ap.md", "# AP\n\nCore Banking depends on Card Switch.\n")
    res = curator.agent_proposal(kb, "a1", "Core Banking", "System", "depends_on", "Card Switch",
                                 "Core Banking depends on Card Switch.", sid)
    out = proposals.submit_agent_proposal(kb, "a1", res)
    assert out["ok"] and "ai_verified" in out["result"], out          # AI-approved: straight to main
    assert not [r for r in proposals.load_records(kb) if r["kind"] == "proposal"]
    _policy(s, new_fact="human")
    sid2 = _add_source(kb, docs, "ap2.md", "# AP2\n\nCore Banking is owned by Finance IT.\n")
    res2 = curator.agent_proposal(kb, "a2", "Core Banking", "System", "owned_by", "Finance IT",
                                  "Core Banking is owned by Finance IT.", sid2)
    out2 = proposals.submit_agent_proposal(kb, "a2", res2)
    assert out2.get("branch", "").startswith("proposal/a2/"), out2
    rec = next(r for r in proposals.load_records(kb) if r["branch"] == out2["branch"])
    assert rec["kind"] == "proposal" and rec["base_blobs"]


def test_rebuild_replans_when_kind_changes(env):
    """b1 and b2 propose the same new fact; after b1 is merged, b2's change is only an extra source
    (add_source = auto): the policy sends it to main and b2 is closed as redundant."""
    from intelkb.pipeline import poll
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    _policy(s, new_fact="human", add_source="auto")
    sid1 = _add_source(kb, docs, "r1.md", "# R1\n\nCore Banking depends on Card Switch.\n")
    sid2 = _add_source(kb, docs, "r2.md", "# R2\n\nCore Banking depends on Card Switch.\n\nOther text.\n")
    q = "Core Banking depends on Card Switch."
    b1 = _propose(kb, "a1", "Core Banking", "depends_on", "Card Switch", q, sid1)
    b2 = _propose(kb, "a2", "Core Banking", "depends_on", "Card Switch", q, sid2)
    assert Human(tmp).merge(b1).returncode == 0
    res = poll(kb)
    assert b2 in res["branches"]["redundant"], res
    kb.reload()
    f = next(f for f in kb.store.get("sys/core-banking").facts if f["property"] == "depends_on"
             and "card" in str(f["value"]).lower())
    assert {ev["cite"].split("@")[0] for ev in f["evidence"]} >= {sid1, sid2}   # second source added on main
    assert "re-planned (kind changed)" in (kb.repo_path / "log.md").read_text(encoding="utf-8")


def test_checks_stale_finding_and_gap_approval(env):
    from intelkb import mdstore
    s, kb, tmp, docs = env
    _first_round(kb, tmp)
    e = next(e for e in kb.store.all() if e.facts)
    f = e.facts[0]
    meta = {"id": "finding/x", "kind": "finding", "title": "X", "fact_ids": [f["id"]],
            "fact_status": {f["id"]: "single_source_old"}, "citation_keys": [], "status": "accepted"}
    mdstore.write(kb.repo_path / "findings" / "x.md", meta, f"# X\n\nSomething [{f['id']}].\n")
    issues = checks.run(kb)
    assert any(i["check"] == "stale_finding" for i in issues), issues
    assert gaps.is_approved({"layer": "finding", "status": "accepted"})
    assert not gaps.is_approved({"layer": "finding", "status": "stale"})
    assert gaps.is_approved({"layer": "verified", "status": "ai_verified"})
