"""Stress corpus generator: schema, determinism, quotes present in parsed text, traps never extracted."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("reportlab")
pytest.importorskip("PIL")

from stress import corpus_gen  # noqa: E402

KEYS = {"seed", "documents", "facts", "contradictions", "supersessions", "entities", "must_not_merge",
        "questions", "traps"}


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("corpus")
    truth = corpus_gen.Gen(out, 20, 3, large_mb=1).run()
    return out, truth


def test_schema_and_mix(corpus):
    out, truth = corpus
    assert KEYS <= set(truth)
    assert len(truth["documents"]) >= 20                    # special documents are always written
    for d in truth["documents"]:
        assert (out / d["path"]).exists(), d["path"]
        assert d["lang"] in {"he", "ar", "fa", "en", "mixed"}
        assert d["format"] in {"docx", "pptx", "pdf", "xlsx", "md", "html", "txt"}
        assert d["source_class"] in {"item", "synthesis"}
    langs = {d["lang"] for d in truth["documents"]}
    assert {"he", "ar", "en"} <= langs
    kinds = {t["kind"] for t in truth["traps"]}
    for k in ("hidden_text", "prompt_injection", "corrupt_file", "zero_byte", "duplicate", "long_path",
              "circular_reporting", "scanned", "niqqud", "zero_width_bidi"):
        assert k in kinds, k
    assert truth["supersessions"] and truth["contradictions"] and truth["must_not_merge"]
    types = {q["type"] for q in truth["questions"]}
    assert {"lookup", "change_over_time", "contradiction", "unanswerable"} <= types
    docs = {d["path"] for d in truth["documents"]}
    assert all(f["doc"] in docs for f in truth["facts"])
    assert any(d["item_id"] for d in truth["documents"]) and any(d["source_class"] == "synthesis" for d in truth["documents"])


def test_deterministic(tmp_path):
    a = corpus_gen.Gen(tmp_path / "a", 20, 5, large_mb=1).run()
    b = corpus_gen.Gen(tmp_path / "b", 20, 5, large_mb=1).run()
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_quotes_parse_and_extract(corpus):
    pytest.importorskip("bidi")                             # right-to-left PDFs need visual-order text
    out, _ = corpus
    rep = corpus_gen.verify(out)
    assert not rep["missing_quotes"], rep["missing_quotes"][:3]
    assert not rep["not_extracted"], rep["not_extracted"][:3]
    assert not rep["forbidden_extracted"], rep["forbidden_extracted"]
    assert set(rep["parse_errors"]) <= {"docs/broken/corrupt.docx", "docs/broken/notes.xyz"}
