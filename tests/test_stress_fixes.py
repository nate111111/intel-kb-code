"""Bugs found by the stress run (stress/run.py): designator merges, digest overwrite, slow isolated
parsing, superseded facts in search."""
from __future__ import annotations

import os

from intelkb.entities import Entity, EntityStore, designators

from test_review import CLASH, make_env


def _store(tmp_path, names):
    store = EntityStore(tmp_path)
    for eid, name, typ in names:
        store.upsert(Entity(eid, typ, name))
    store.reload()
    return store


def test_designators_differ_never_merge(tmp_path):
    store = _store(tmp_path, [("sys/atlas-ledger", "Atlas Ledger", "System"),
                              ("sys/falcon-mk-2", "Falcon Mk 2", "System"),
                              ("sys/payments-gateway", "Payments Gateway", "System")])
    assert store.resolve("Atlas Ledger 2", "System")["match"] is None
    assert store.resolve("Atlas Ledger 2", "System")["ambiguous"] == []
    assert store.resolve("Falcon Mk 3", "System")["match"] is None
    assert store.resolve("Falcon Mk II", "System")["match"] is None        # unclear: a person decides
    assert store.resolve("Payments  Gateway", "System")["match"] == "sys/payments-gateway"
    assert store.resolve("Falcon Mk 2", "System")["match"] == "sys/falcon-mk-2"
    assert designators("מערכת 3") == designators("מערכת ٣")               # Arabic-Indic digits
    assert designators("Cohen") == designators("Cohn Logistics") == frozenset()
    assert designators("Data Type Service") == designators("Data Type Services") == frozenset()
    assert designators("Radar Type B") != designators("Radar Type C")


def test_spelling_change_inside_a_word_goes_to_review(tmp_path):
    store = _store(tmp_path, [("org/cohen-logistics", "Cohen Logistics", "Organization")])
    res = store.resolve("Cohn Logistics", "Organization")
    assert res["match"] is None and res["ambiguous"] == ["org/cohen-logistics"]


class _Names:
    def __init__(self, d):
        self.d = d

    def get(self, k, default=None):
        return self.d.get(k, default)


def test_designators_block_in_fuzzy_engine_too(tmp_path):
    from intelkb import names

    names.configure(_Names({"names.engine": "fuzzy"}))
    try:
        test_designators_differ_never_merge(tmp_path)
    finally:
        names.configure(None)


def test_fuzzy_merge_records_alias(tmp_path):
    # [names] engine = "fuzzy" merges on name similarity alone; the default (probabilistic) engine
    # sends a name-only near match to a person instead (tests/test_names.py).
    from intelkb import names
    from intelkb.facts import _pick

    names.configure(_Names({"names.engine": "fuzzy"}))
    try:
        store = _store(tmp_path, [("sys/payments-gateway", "Payments Gateway", "System")])
        res = store.resolve("Payment Gateway", "System")
        assert res["match"] == "sys/payments-gateway" and res["score"] < 100
        eid, flags = _pick(store, res, "Payment Gateway", None)
        assert eid == "sys/payments-gateway" and flags and "alias" in flags[0]
        store.reload()
        assert "Payment Gateway" in store.get(eid).aliases
    finally:
        names.configure(None)


def test_second_nightly_same_day_keeps_first_digest(tmp_path, monkeypatch):
    from intelkb import mdstore
    from intelkb.pipeline import RunLog, digest

    s, kb = make_env(tmp_path, monkeypatch, CLASH)
    a = RunLog(kb.name); a.started = "2026-12-05T01:00:00"; a.candidates = 7
    b = RunLog(kb.name); b.started = "2026-12-05T13:30:00"; b.candidates = 3
    p1 = digest(kb, a)
    p2 = digest(kb, b)
    assert p1 == p2
    meta, body = mdstore.read(p2)
    assert meta["runs"] == [a.started, b.started] and meta["run"] == a.started
    assert "Candidate facts extracted: **7**" in body and "Candidate facts extracted: **3**" in body
    assert body.index("**7**") < body.index("Later run")
    b.candidates = 4
    digest(kb, b)                                      # same run again: its own section is replaced
    meta, body = mdstore.read(p2)
    assert body.count("Later run") == 1 and meta["runs"] == [a.started, b.started]
    assert "**4**" in body and "Candidate facts extracted: **3**" not in body and "**7**" in body


def test_superseded_hidden_from_search_unless_history(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly

    s, kb = make_env(tmp_path, monkeypatch, CLASH, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\n"
                     "audit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n"
                     "ai_scope = \"any\"")      # AI approvals land on main (E3/E6 tested elsewhere)
    nightly(kb, ignore_window=True)
    kb.reload()
    old = next(f for f in kb.store.get("sys/core-banking").facts if f["status"] == "superseded")
    out = kb.searcher().search("Core Banking owned by", 10, include_external=False)
    ids = [r["id"] for r in out["results"]]
    assert old["id"] not in ids and old["id"] in out["superseded_hidden"]
    hist = kb.searcher().search("Core Banking owned by", 20, include_external=False, include_history=True)
    rows = hist["results"]
    hids = [r["id"] for r in rows]
    assert old["id"] in hids
    last_current = max(i for i, r in enumerate(rows) if r.get("status") != "superseded")
    assert hids.index(old["id"]) > last_current


def test_parse_worker_is_reused_and_replaced():
    import pytest

    from intelkb.isolate import ParseFailed, run_isolated, shutdown_pool

    shutdown_pool()
    p1 = run_isolated("os:getpid", timeout_s=60)
    p2 = run_isolated("os:getpid", timeout_s=60)
    assert p1 == p2 != os.getpid()                     # one spawned worker, reused
    with pytest.raises(ParseFailed):
        run_isolated("time:sleep", (30,), timeout_s=2)  # broken worker is killed ...
    p3 = run_isolated("os:getpid", timeout_s=60)
    assert p3 != p1                                    # ... and replaced
    with pytest.raises(ParseFailed):
        run_isolated("builtins:int", ("x",), timeout_s=60)  # an exception keeps the worker
    assert run_isolated("os:getpid", timeout_s=60) == p3
    assert run_isolated("os:getpid", timeout_s=60, reuse=False) not in (p3, os.getpid())
    shutdown_pool()


def test_names_engine_blocks_short_designators():
    from intelkb import names

    assert names.designators("Radar Type B") != names.designators("Radar Type C")
    assert names.designators("Falcon Mk 2") != names.designators("Falcon Mk 3")
    assert names.designators("Apollo XI") != names.designators("Apollo XII")
    assert names.designators("Payments Gateway") == names.designators("Payment Gateway") == ()
