"""Core tests. Run: python -m pytest -q   (no network, fake LLM, fake embeddings)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from intelkb import config, facts
from intelkb.answers import verify_answer
from intelkb.cite import Citer
from intelkb.entities import Entity, EntityStore, fact_id
from intelkb.ontology import load as load_onto
from intelkb.parsers import Parsed, Segment, parse
from intelkb.search import rrf
from intelkb.sources import Registry

TEMPLATE = Path(__file__).resolve().parents[1] / "kb-template"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "remote.git")], check=True)
    docs = tmp_path / "docs"; docs.mkdir()
    (docs / "notes.md").write_text("# Core Banking\n\nCore Banking is owned by Finance IT.\n\n## Links\n\n"
                                   "Payments Gateway depends on Core Banking.\n", encoding="utf-8")
    (docs / "other.md").write_text("# Payments\n\nPayments Gateway depends on Core Banking.\n"
                                   "Core Banking is owned by Treasury.\n", encoding="utf-8")
    st = tmp_path / "settings.toml"
    st.write_text(f'''[workspace]
root = "{(tmp_path / 'data').as_posix()}"
inbox = "{(tmp_path / 'inbox').as_posix()}"
[[kb]]
name = "t"
git_remote = "{(tmp_path / 'remote.git').as_posix()}"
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
preset = "strict"
[facts]
change_handling = "dispute"
[wiki]
citation_level = "sentence"   # strict per-sentence rule and inline ids (claim level: test_schema_wiki.py)
render = "inline"
[answers]
citation_level = "sentence"
''', encoding="utf-8")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "intelkb-bot")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "bot@x")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "intelkb-bot")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "bot@x")
    s = config.load(st)
    from intelkb.kb import KB, Shared
    kb = KB("t", Shared(s)).ensure()
    (kb.repo_path / "sources.yaml").write_text(f'folders:\n  - path: "{docs.as_posix()}"\n', encoding="utf-8")
    return s, kb, tmp_path


def test_parsers_docx_pptx(tmp_path):
    from docx import Document
    from pptx import Presentation
    d = Document(); d.add_heading("Review", 1); d.add_paragraph("System A is owned by Team B."); d.save(tmp_path / "a.docx")
    p = Presentation(); sl = p.slides.add_slide(p.slide_layouts[1]); sl.shapes.title.text = "T"
    sl.placeholders[1].text = "Hello slide"; p.save(tmp_path / "b.pptx")
    s = config.load(overrides={"vision": {"mode": "off"}})
    a = parse(tmp_path / "a.docx", s)
    assert a.segments[0].locator == {"section": "Review"} and "Team B" in a.text
    b = parse(tmp_path / "b.pptx", s)
    assert b.segments[0].locator == {"slide": 1}


def test_snapshot_roundtrip_and_cite(tmp_path):
    reg = Registry(tmp_path)
    parsed = Parsed([Segment("The gateway is owned by\nFinance IT.", {"page": 3}),
                     Segment("A diagram with three boxes.", {"page": 3, "image": 1}, "vision")], "pdf")
    snap, new = reg.save({"key": "file:x", "kind": "file"}, parsed, "sha1", "Review")
    assert new and snap.segments[0].anchor == "p3.s1" and snap.segments[1].anchor == "p3.img1.s1"
    _, again = reg.save({"key": "file:x", "kind": "file"}, parsed, "sha1", "Review")
    assert not again                                  # unchanged content -> no new version
    c = Citer(reg, "https://git/{path}#{anchor}")
    ok = c.verify("The gateway is owned by Finance IT", snap.source_id)
    assert ok.ok and ok.key.endswith("#p3.s1") and ok.link.endswith("v1.md#p3.s1")
    assert not c.verify("The gateway belongs to Finance IT", snap.source_id).ok
    vis = c.verify("A diagram with three boxes", snap.source_id)
    assert not vis.ok and "model description" in vis.reason


def test_promote_dedupe_and_dispute(tmp_path):
    (tmp_path / "ontology").mkdir()
    (tmp_path / "ontology" / "core.ttl").write_text((TEMPLATE / "ontology" / "core.ttl").read_text(encoding="utf-8"), encoding="utf-8")
    onto = load_onto(tmp_path / "ontology" / "core.ttl")
    store = EntityStore(tmp_path)
    mk = lambda i, obj, src: {"id": f"c{i}", "subject": "Core Banking", "subject_type": "System",
                              "property": "owned_by", "object": obj, "object_type": "Organization",
                              "quote": "q" * 10, "cite": f"{src}@v1#p1.s1", "quote_sha": "x", "status": "candidate",
                              "flags": []}
    props = facts.promote(store, onto, [mk(1, "Finance IT", "doc-aaa"), mk(2, "finance it", "doc-bbb")])
    kinds = [p.kind for p in props]
    assert kinds.count("new_fact") == 1 and "add_source" in kinds       # same fact, second source
    e = store.get("sys/core-banking")
    f = e.facts[0]
    assert f["status"] == "verified" and len(f["evidence"]) == 2
    props = facts.promote(store, onto, [mk(3, "Treasury", "doc-ccc")])
    assert any(p.kind == "dispute" for p in props)
    assert all(x["status"] == "disputed" for x in store.get("sys/core-banking").facts)


def test_rrf():
    sc = rrf([["a", "b", "c"], ["b", "a"], ["b"]], k=60)
    assert max(sc, key=sc.get) == "b"


def test_entity_resolution(tmp_path):
    store = EntityStore(tmp_path)
    store.upsert(Entity("sys/payments-gateway", "System", "Payments Gateway", ["PayGW"]))
    assert store.resolve("paygw", "System")["match"] == "sys/payments-gateway"
    assert store.resolve("Payments  Gateway", "System")["match"] == "sys/payments-gateway"
    assert store.resolve("Payment Gateways", "System")["match"] in (None, "sys/payments-gateway")
    assert fact_id("a", "p", "Finance IT") == fact_id("a", "p", "finance  it")


def test_nightly_end_to_end(env):
    from intelkb.pipeline import nightly, poll
    s, kb, tmp = env
    log = nightly(kb, ignore_window=True)
    assert len(log.ingested) == 2 and not [f for f in log.failed if f["source"] != "merge request"]
    assert log.merge_requests and log.disputes            # Finance IT vs Treasury
    branch = log.merge_requests[0]["branch"]
    human = tmp / "human"
    subprocess.run(["git", "clone", "-q", str(tmp / "remote.git"), str(human)], check=True)
    run = lambda *a: subprocess.run(["git", *a], cwd=human, check=True, capture_output=True,
                                    env={**__import__("os").environ, "GIT_AUTHOR_NAME": "Nate", "GIT_COMMITTER_NAME": "Nate"})
    run("checkout", "-q", "main"); run("merge", "-q", "--no-ff", f"origin/{branch}", "-m", "approve")
    run("push", "-q", "origin", "main")
    res = poll(kb)
    assert res["changed"] and res["stamped"] > 0
    kb.reload()
    f = next(f for e in kb.store.all() for f in e.facts if f["property"] == "depends_on")
    assert f["verified_by"] == "Nate" and f["status"] == "verified" and len(f["evidence"]) == 2
    out = kb.searcher().search("Payments Gateway depends", 5, include_external=False)
    assert out["results"] and out["results"][0]["layer"] in ("verified", "wiki")
    ans = verify_answer(kb, f"Payments Gateway depends on Core Banking [{f['id']}]. It is fast.")
    assert not ans["ok"] and ans["uncited_sentences"] == ["It is fast."]
    from intelkb import curator
    assert not [i for i in curator.check(kb) if i.get("severity") != "warning"]


def test_images_in_pptx_go_to_vision(tmp_path, monkeypatch):
    import io

    from PIL import Image
    from pptx import Presentation
    from pptx.util import Inches

    from intelkb import ocr
    buf = io.BytesIO(); Image.new("RGB", (400, 300), "white").save(buf, "PNG"); buf.seek(0)
    p = Presentation(); sl = p.slides.add_slide(p.slide_layouts[5]); sl.shapes.title.text = "Diagram"
    sl.shapes.add_picture(buf, Inches(1), Inches(1)); p.save(tmp_path / "d.pptx")
    monkeypatch.setattr(ocr, "describe_image", lambda s, d, m: ("Box A -> Box B", "Two boxes connected by an arrow."))
    s = config.load(overrides={"vision": {"mode": "api"}})
    parsed = parse(tmp_path / "d.pptx", s)
    kinds = {(g.locator.get("image"), g.kind) for g in parsed.segments}
    assert (1, "ocr") in kinds and (1, "vision") in kinds and parsed.images == 1
    reg = Registry(tmp_path / "kb")
    snap, _ = reg.save({"key": "file:d", "kind": "file"}, parsed, "h", "d")
    c = Citer(reg)
    assert c.verify("Box A -> Box B", snap.source_id).ok
    assert not c.verify("Two boxes connected by an arrow", snap.source_id).ok
