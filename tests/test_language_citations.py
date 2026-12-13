"""Writing language, item/synthesis source classes, citation notes and Word export (fake LLM, offline)."""
from __future__ import annotations

import re
import zipfile

import pytest
import yaml

from intelkb import config, docx_export, language, mdstore, notes, sourceinfo, wiki
from intelkb.entities import Entity, EntityStore
from intelkb.parsers import Parsed, Segment
from intelkb.pipeline import nightly
from intelkb.sources import Registry
from test_review import _call, make_env
from test_synthesis import _fact, _settings, _source

DOCS = {
    "architecture.md": ("# Architecture\n\nPayments Gateway depends on Core Banking.\n\n"
                        "Core Banking is owned by Finance IT.\n", None),
    "payments.md": ("# Payments\n\nPayments Gateway depends on Core Banking.\n"
                    "Ledger Hub is owned by Treasury.\n", None),
}
ITEM_TYPES = [
    {"name": "report", "detect_text": r"^\s*REPORT\s+NO\.?", "id_pattern": r"(?P<id>R-(?P<year>\d{4})-(?P<number>\d+))",
     "note_template": '{item_type} {item_id} ({item_year})[?: "{quote}"?]'},
    {"name": "message", "detect_property": "identifier=^MSG", "id_pattern": r"(?P<id>MSG-\d+)",
     "id_from": "property:identifier"},
]


# ------------------------------------------------------------------ language
def test_detect_and_modes(monkeypatch):
    assert language.detect("שער התשלומים תלוי בבנקאות הליבה") == "he"
    assert language.detect("بوابة الدفع تعتمد على النظام المصرفي") == "ar"
    assert language.detect("درگاه پرداخت به سیستم بانکی وابسته است و گزارش می‌دهد") == "fa"
    assert language.detect("Payments Gateway depends on Core Banking") == "en"
    monkeypatch.delenv("INTELKB_LANGUAGE", raising=False)
    for mode, pages in (("he", ["he"]), ("en", ["en"]), ("both", ["he", "en"]), ("mixed", ["he"])):
        language.configure(config.load(overrides={"language": {"output": mode}}))
        assert language.page_langs() == pages
    assert language.card_langs("Hebrew? no, English text") == ["en"]                 # mixed: the document's own
    assert language.card_langs("טקסט בעברית בלבד") == ["he"]
    language.configure(config.load(overrides={"language": {"output": "both"}}))
    assert language.page_suffix("he") == "" and language.page_suffix("en") == ".en"
    assert language.page_meta("he") == {"lang": "he", "dir": "rtl"} and language.page_meta("en") == {"lang": "en"}
    assert "Hebrew" in language.instruction("he") and "never translate quotes" in language.instruction("he")
    # the pilot profile writes both languages so they can be compared
    monkeypatch.setenv("INTELKB_PROFILE", "pilot")
    # an installed config/settings.toml (copied from the example) sets output explicitly and wins;
    # point at a missing file so only the profile counts
    monkeypatch.setenv("INTELKB_SETTINGS", str(config.REPO_ROOT / "config" / "no-such-settings.toml"))
    assert config.load(overrides={}).get("language.output") == "both"


def test_both_mode_pages_cards_and_search_language(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS,
                     "[language]\noutput = \"both\"\n[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    monkeypatch.delenv("INTELKB_LANGUAGE", raising=False)
    (kb.repo_path / "wiki").mkdir(exist_ok=True)
    (kb.repo_path / "wiki" / "_tree.yaml").write_text(
        "topics:\n  - id: systems\n    title: Systems\n    types: [System]\n", encoding="utf-8")
    kb.git.commit_all("tree")
    nightly(kb, ignore_window=True)
    kb.reload()
    he_meta, he_body = mdstore.read(kb.repo_path / "wiki" / "systems.md")
    en_meta, en_body = mdstore.read(kb.repo_path / "wiki" / "systems.en.md")
    assert he_meta["lang"] == "he" and he_meta["dir"] == "rtl" and "בעברית:" in he_body
    assert en_meta["lang"] == "en" and "בעברית" not in en_body
    assert "## עובדות בשימוש" in he_body and "## Facts used" in en_body
    assert "[^1]" in he_body and "[^1]" in en_body                    # both cite with notes
    card = next(mdstore.read(p)[0] for p in (kb.repo_path / "cards").glob("*.md"))
    assert card["written_in"] == ["he", "en"] and card.get("summary_en")
    # search: of a page in two languages, keep the version in the query's language
    rows = {"a": {"layer": "wiki", "extra": '{"page": "systems", "lang": "he"}'},
            "b": {"layer": "wiki", "extra": '{"page": "systems.en", "lang": "en"}'},
            "c": {"layer": "verified", "extra": "{}"}}
    assert language.prefer(["a", "b", "c"], rows, "מערכות תשלום") == ["a", "c"]
    assert language.prefer(["a", "b", "c"], rows, "payment systems") == ["b", "c"]
    # get_topic: the English version on request
    from intelkb.server import build
    srv = build(s)
    assert _call(srv, "get_topic", {"topic_id": "systems", "lang": "en"})["lang"] == "en"
    assert _call(srv, "get_topic", {"topic_id": "systems"})["lang"] == "he"
    language.configure(config.load(overrides={"language": {"output": "en"}}))


# ------------------------------------------------------------------ item / synthesis sources
def _item_world(tmp_path):
    reg = Registry(tmp_path)
    report = _source(reg, "file:report", "REPORT NO. R-2026-7\nCore Banking is owned by Finance IT.")
    synth = _source(reg, "file:summary", "Quarterly summary. Based on R-2026-7 and MSG-12, Payments Gateway "
                                         "depends on Core Banking.")
    return reg, report, synth


def test_item_type_detection_ids_and_mentions(tmp_path):
    s = _settings(citations={"item_types": ITEM_TYPES})
    reg, report, synth = _item_world(tmp_path)
    for key in (report, synth):
        sid = key.split("@")[0]
        info = sourceinfo.classify(s, reg.snapshot(sid), {"key": sid, "kind": "file"})
        sourceinfo.record(reg, sid, info)
    rrec = reg.record(report.split("@")[0])
    assert rrec["source_class"] == "item" and rrec["item_type"] == "report" and rrec["item_id"] == "R-2026-7"
    assert rrec["item_fields"] == {"year": "2026", "number": "7"}
    srec = reg.record(synth.split("@")[0])
    assert srec["source_class"] == "synthesis" and srec["item_warning"] == "matched no item type"
    assert {(m["item_type"], m["item_id"]) for m in srec["mentions"]} == {("report", "R-2026-7"), ("message", "MSG-12")}
    links = sourceinfo.links(reg, synth.split("@")[0])                  # synthesis -> items, resolved if ingested
    hit = next(m for m in links["based_on_items"] if m["item_id"] == "R-2026-7")
    assert hit["source_id"] == report.split("@")[0]
    assert len(sourceinfo.unclassified(reg)) == 1
    # a hand-edited source is left alone
    rec = reg.record(synth.split("@")[0]); rec["source_info_manual"] = True; rec["item_id"] = "X"
    (reg.dir(synth.split("@")[0]) / "source.yaml").write_text(yaml.safe_dump(rec), encoding="utf-8")
    assert sourceinfo.record(reg, synth.split("@")[0], {"source_class": "item"}) is False


def test_item_id_from_document_property(tmp_path):
    from docx import Document
    d = Document(); d.add_paragraph("Short message text."); d.core_properties.identifier = "MSG-4711"
    p = tmp_path / "m.docx"; d.save(p)
    props = sourceinfo.doc_props(p)
    assert props["identifier"] == "MSG-4711"
    s = _settings(citations={"item_types": ITEM_TYPES})
    reg = Registry(tmp_path / "kb")
    snap, _ = reg.save({"key": "file:m", "kind": "file", "path": str(p)},
                       Parsed([Segment("Short message text.", {"section": "Main"})], "docx"), "h", "m")
    info = sourceinfo.classify(s, snap, {"key": "file:m", "path": str(p)})
    assert info["source_class"] == "item" and info["item_type"] == "message" and info["item_id"] == "MSG-4711"


# ------------------------------------------------------------------ notes
def _notes_world(tmp_path, **cit):
    s = _settings(citations={"item_types": ITEM_TYPES, **cit}, wiki={"citation_level": "claim", "render": "footnotes"})
    reg, report, synth = _item_world(tmp_path)
    for key in (report, synth):
        sid = key.split("@")[0]
        sourceinfo.record(reg, sid, sourceinfo.classify(s, reg.snapshot(sid), {"key": sid}))
    store = EntityStore(tmp_path)
    core = Entity("sys/core-banking", "System", "Core Banking")
    core.facts.append(_fact(core, "owned_by", "org/finance-it", report, "Core Banking is owned by Finance IT."))
    store.upsert(core); store.reload()
    wiki.configure(s)
    from intelkb.cite import Citer
    return s, reg, store, Citer(reg, "https://git/x/{path}#{anchor}"), core.facts[0]["id"], synth


def test_notes_item_synthesis_and_short(tmp_path):
    s, reg, store, citer, fid, synth = _notes_world(tmp_path)
    body = (f"Core Banking is owned by Finance IT [{fid}]. The summary agrees "
            f"\"Payments Gateway depends on Core Banking.\" [{synth}]. Again [{fid}].\n")
    text, warn = notes.render(body, store, citer, reg, "en", tmp_path)
    assert "[^1]" in text and "[^2]" in text and f"[{fid}]" not in text.split("\n\n")[0]
    defs = notes.notes_of(text)
    assert defs[0]["text"].startswith("report R-2026-7 (2026)") and "Core Banking is owned by Finance IT." in defs[0]["text"]
    assert defs[0]["key"] == fid and defs[0]["short"] == "report R-2026-7, n. 1"
    assert "Quarterly summary" in defs[1]["text"] or "file:summary" in defs[1]["text"]
    assert "based on items: R-2026-7, MSG-12" in defs[1]["text"] and "<https://git/x/" in defs[1]["text"]
    assert notes.footnote_keys(text) == {"1": fid, "2": synth}
    assert text.count("[^1]") == 3                                     # same source, same note number
    assert not warn


def test_notes_paragraph_placement_endnotes_and_required(tmp_path):
    s, reg, store, citer, fid, synth = _notes_world(tmp_path, placement="paragraph", style="endnote",
                                                    fields_required=["item_id"])
    body = f"First claim [{fid}] and more. Second claim [{synth}].\n\n## Facts used\n\n- `{fid}` x\n"
    text, warn = notes.render(body, store, citer, reg, "he", tmp_path)
    first = text.split("\n\n")[0]
    assert first.endswith("[^1][^2]") and "[f-" not in first           # notes together at paragraph end
    assert "## הערות" in text                                          # endnotes under a heading (Hebrew)
    assert warn and "item_id" in warn[0]                               # the synthesis source has no item id
    assert f"- `{fid}` x" in text                                      # fact lists are left alone
    notes.configure(_settings())


def test_page_citation_lists_facts_and_items(tmp_path):
    s, reg, store, citer, fid, synth = _notes_world(tmp_path)
    mdstore.write(tmp_path / "wiki" / "core.md", {"title": "Core systems", "kind": "wiki_page", "fact_ids": [fid]},
                  f"# Core systems\n\nCore Banking is owned by Finance IT [{fid}].\n")
    text, _ = notes.render("See our page [page:core].\n", store, citer, reg, "en", tmp_path)
    note = notes.notes_of(text)[0]["text"]
    assert note.startswith("Core systems (topic page") and fid in note and "R-2026-7" in note


# ------------------------------------------------------------------ Word export
def _docx_xml(path, part):
    with zipfile.ZipFile(path) as z:
        return z.read(part).decode("utf-8")


@pytest.mark.parametrize("style", ["footnote", "endnote"])
def test_docx_real_notes_rtl_and_short_repeats(tmp_path, style):
    s, reg, store, citer, fid, synth = _notes_world(tmp_path)
    body = (f"# דוח מערכות\n\nבנקאות הליבה בבעלות הכספים [{fid}]. שוב [{fid}].\n\n"
            f"Payments Gateway depends on Core Banking [{synth}].\n")
    text, _ = notes.render(body, store, citer, reg, "he", tmp_path)
    out = tmp_path / f"r-{style}.docx"
    res = docx_export.export(text, out, style)
    assert res["ok"], res["problems"]
    assert res[f"{style}s"] == 3                                       # three references -> three Word notes
    doc = _docx_xml(out, "word/document.xml")
    assert f"w:{style}Reference" in doc and "<w:bidi/>" in doc and "<w:rtl/>" in doc
    notes_xml = _docx_xml(out, f"word/{style}s.xml")
    assert 'w:type="separator" w:id="-1"' in notes_xml and 'w:id="0"' in notes_xml
    assert "report R-2026-7 (2026)" in notes_xml and "report R-2026-7, n. 1" in notes_xml   # full, then short
    assert "w:hyperlink" in notes_xml and "https://git/x/" in _docx_xml(out, f"word/_rels/{style}s.xml.rels")
    assert f"w:{style}Pr" in _docx_xml(out, "word/settings.xml")
    import docx
    assert docx.Document(str(out)).paragraphs                         # opens again


def test_docx_reference_template_and_cli_input(tmp_path):
    import docx
    from docx.enum.style import WD_STYLE_TYPE
    ref = docx.Document()
    ref.styles.add_style("Org Body", WD_STYLE_TYPE.PARAGRAPH)
    ref.add_paragraph("template text that must not survive")
    rp = tmp_path / "org.docx"; ref.save(rp)
    out = tmp_path / "a.docx"
    res = docx_export.export("# Answer\n\nPlain text, no notes.\n", out, "footnote", rp, "Answer")
    assert res["ok"]
    d = docx.Document(str(out))
    assert "Org Body" in [st.name for st in d.styles]
    assert all("template text" not in p.text for p in d.paragraphs)
    # an answer file on disk is read as is
    f = tmp_path / "answer.md"; f.write_text("Text [^1].\n\n[^1]: A note <!-- id:f-00000000 -->\n", encoding="utf-8")
    md, title = docx_export.load_input(None, str(f))
    assert "[^1]: A note" in md and title is None


def test_verify_answer_and_export_tool(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nightly(kb, ignore_window=True)
    kb.reload()
    f = next(f for e in kb.store.all() for f in e.facts if f["property"] == "depends_on")
    from intelkb.server import build
    srv = build(s)
    ans = f"Payments Gateway depends on Core Banking [{f['id']}]."
    v = _call(srv, "verify_answer", {"answer": ans})
    assert v["ok"] and "[^1]" in v["answer_with_notes"] and "Payments Gateway depends on Core Banking." in v["answer_with_notes"]
    res = _call(srv, "export_docx", {"answer": ans, "title": "Answer"})
    assert res["ok"] and res["path"].endswith(".docx") and res["footnotes"] == 1
    assert re.search(r"exports[\\/]answer-\d{8}-\d{6}\.docx$", res["path"])
