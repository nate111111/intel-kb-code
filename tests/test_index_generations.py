"""Index generations (indexgen.py): build beside, switch in one step, roll back, resume, delete later."""
from __future__ import annotations

import threading

import pytest

from intelkb import indexgen as gen
from intelkb.embed import FakeEmbedder
from intelkb.index import Index


def _rows(word: str, n: int = 3) -> list[dict]:
    return [{"id": f"{word}-{i}", "layer": "document", "text": f"{word} passage number {i}"} for i in range(n)]


def _build(idx: Index, word: str, n: int = 3) -> None:
    idx.put_group("g1", _rows(word, n), f"d-{word}")
    idx.finish()


def _hits(idx: Index, q: str) -> list[str]:
    return [r["id"] for r in idx.fts(q, 10)]


def test_first_index_is_current_and_searchable(tmp_path):
    root = tmp_path / "index"
    idx = Index(root, FakeEmbedder())
    _build(idx, "alpha")
    cur = gen.read_pointer(root)
    assert cur and cur.startswith(gen.PREFIX) and (root / cur / "items.lance").exists()
    assert not gen.is_building(root / cur)
    assert _hits(idx, "alpha")
    assert idx.stats()["current"] == cur


def test_rebuild_switches_keeps_previous_and_prunes_older(tmp_path):
    root = tmp_path / "index"
    idx = Index(root, FakeEmbedder())
    _build(idx, "alpha")
    first = gen.read_pointer(root)
    idx.reset()                                   # --rebuild: new generation beside the old
    assert idx.building and gen.read_pointer(root) == first
    _build(idx, "bravo")
    second = gen.read_pointer(root)
    assert second != first and gen.read_pointer(root, gen.PREVIOUS) == first
    info = gen.read_json(root / second / gen.GENFILE)
    assert info["complete"] and info["config_id"] == idx.config_id and info["artifacts"]
    assert _hits(idx, "bravo") and not _hits(idx, "alpha")
    idx.reset()
    _build(idx, "charlie")
    assert gen.read_pointer(root, gen.PREVIOUS) == second
    assert not (root / first).exists()            # older than PREVIOUS: deleted


def test_rollback_one_step(tmp_path):
    root = tmp_path / "index"
    idx = Index(root, FakeEmbedder())
    _build(idx, "alpha")
    first = gen.read_pointer(root)
    idx.reset()
    _build(idx, "bravo")
    res = idx.rollback()
    assert res["rolled_back"] and gen.read_pointer(root) == first
    assert _hits(idx, "alpha") and not _hits(idx, "bravo")
    other = Index(root, FakeEmbedder())           # another process opens the rolled-back generation
    assert _hits(other, "alpha")


def test_reader_sees_new_generation_without_errors_during_switch(tmp_path):
    root = tmp_path / "index"
    writer = Index(root, FakeEmbedder())
    _build(writer, "alpha", 20)
    reader = Index(root, FakeEmbedder())          # like the MCP server, a separate Index
    assert _hits(reader, "alpha")
    errors, stop = [], threading.Event()

    def loop():
        while not stop.is_set():
            try:
                reader.fts("alpha", 5)
                reader.fts("bravo", 5)
            except Exception as e:                # any error while the generation switches is a failure
                errors.append(repr(e))

    t = threading.Thread(target=loop)
    t.start()
    try:
        for word in ("bravo", "charlie"):
            writer.reset()
            _build(writer, word, 20)
    finally:
        stop.set()
        t.join(10)
    assert not errors
    assert _hits(reader, "charlie") and not _hits(reader, "alpha")   # reopened on the next search


def test_crashed_build_leaves_current_and_resumes(tmp_path, monkeypatch):
    import intelkb.index as index_mod

    monkeypatch.setattr(index_mod, "FLUSH_ROWS", 2)   # checkpoint after every couple of rows
    root = tmp_path / "index"
    idx = Index(root, FakeEmbedder(), config_tag="model-a")
    _build(idx, "alpha")
    first = gen.read_pointer(root)
    crashed = Index(root, FakeEmbedder(), config_tag="model-b")      # model files changed: new generation
    assert crashed.needs_rebuild and not crashed.building   # opening alone creates nothing
    crashed.put_group("g1", _rows("bravo"), "d-bravo")              # flushed (FLUSH_ROWS=2) and checkpointed
    building = crashed.gen_name
    del crashed                                   # crash before finish(): no switch
    assert gen.read_pointer(root) == first
    assert _hits(Index(root, FakeEmbedder(), config_tag="model-a"), "alpha")
    again = Index(root, FakeEmbedder(), config_tag="model-b")
    assert again.put_group("g1", _rows("bravo"), "d-bravo") is False   # already written before the crash
    assert again.building and again.gen_name == building           # resumed, not restarted
    again.put_group("g2", _rows("delta"), "d-delta")
    again.finish()
    assert gen.read_pointer(root) == building and gen.read_pointer(root, gen.PREVIOUS) == first
    assert _hits(again, "bravo") and _hits(again, "delta")


def test_deletion_waits_for_live_reader_and_open_files(tmp_path, monkeypatch):
    root = tmp_path / "index"
    idx = Index(root, FakeEmbedder())
    _build(idx, "alpha")
    first = gen.read_pointer(root)
    holder = gen.Reader(root)                     # another process still searching the first generation
    holder.set(first)
    idx.reset(); _build(idx, "bravo")
    idx.reset(); _build(idx, "charlie")
    assert (root / first).exists()                # protected while read
    assert first in gen.read_json(root / gen.PENDING).get("gens", [])
    holder.close()
    real = gen.shutil.rmtree

    def locked(*a, **k):                          # Windows: a file is still open
        raise PermissionError("file in use")
    monkeypatch.setattr(gen.shutil, "rmtree", locked)
    Index(root, FakeEmbedder())                   # next start tries again, still locked: stays listed
    assert (root / first).exists() and first in gen.read_json(root / gen.PENDING).get("gens", [])
    monkeypatch.setattr(gen.shutil, "rmtree", real)
    Index(root, FakeEmbedder())                   # next start: deleted
    assert not (root / first).exists()
    assert not (root / gen.PENDING).exists()


def test_legacy_index_is_adopted_then_replaced(tmp_path):
    import json

    import lancedb

    root = tmp_path / "index"
    root.mkdir()
    db = lancedb.connect(str(root))               # an index from before generations: tables at the top
    old = Index.__new__(Index)
    emb = FakeEmbedder()
    model = f"{emb.mode}:{emb.model_id}:{emb.dim}:w{emb.max_tokens}"
    import pyarrow as pa
    db.create_table("items", schema=pa.schema([pa.field("id", pa.string())]))
    (root / "state.json").write_text(json.dumps({"embedding_model": model, "index_format": 2, "groups": {}}))
    del old
    idx = Index(root, emb)
    assert idx.gen_name == gen.LEGACY and not idx.building     # adopted, no rebuild needed
    idx.reset()
    _build(idx, "alpha")
    assert gen.read_pointer(root, gen.PREVIOUS) == gen.LEGACY
    idx.reset()
    _build(idx, "bravo")
    assert not (root / "items.lance").exists()    # legacy tables deleted once no longer PREVIOUS


def test_cleanup_keeps_recent_versions_while_others_read(tmp_path):
    root = tmp_path / "index"
    idx = Index(root, FakeEmbedder(), keep_versions_hours=24)
    _build(idx, "alpha")
    holder = gen.Reader(root)
    holder.set(idx.gen_name)
    try:
        assert idx.cleanup(hours=0)["kept_hours"] == 1.0
    finally:
        holder.close()
    assert idx.cleanup(hours=0)["kept_hours"] == 0


@pytest.mark.parametrize("path_kind", ["fresh", "generation"])
def test_backup_verify_finds_current_generation(tmp_path, path_kind):
    root = tmp_path / "index"
    if path_kind == "generation":
        idx = Index(root, FakeEmbedder())
        _build(idx, "alpha")
        assert gen.current_path(root) == root / gen.read_pointer(root)
    else:
        assert gen.current_path(root) is None


def test_opening_creates_nothing_and_writer_follows_rollback(tmp_path):
    root = tmp_path / "index"
    reader = Index(root, FakeEmbedder())          # like the MCP server on an empty KB: read only
    assert gen.read_pointer(root) is None and not gen.generations(root)
    assert reader.fts("alpha", 5) == []
    writer = Index(root, FakeEmbedder())
    _build(writer, "alpha")
    first = gen.read_pointer(root)
    writer.reset()
    _build(writer, "bravo")
    other = Index(root, FakeEmbedder())           # another process rolls back
    assert other.rollback()["current"] == first
    writer.put_group("g2", _rows("delta"), "d-delta")   # the earlier writer now writes into the rolled-back one
    writer.finish()
    assert writer.gen_name == first and _hits(Index(root, FakeEmbedder()), "delta")


def test_old_cleanup_days_setting_is_honoured(tmp_path):
    from intelkb.kb import KB

    class S:
        def __init__(self, d):
            self.d = d

        def get(self, k, default=None):
            return self.d.get(k, default)

    class Shared:
        settings = S({"index.cleanup_days": 2, "index.keep_versions_hours": 24})

    kb = KB.__new__(KB)
    kb.shared = Shared()
    assert kb._keep_versions_hours() == 48
    kb.shared.settings = S({"index.keep_versions_hours": 6})
    assert kb._keep_versions_hours() == 6
