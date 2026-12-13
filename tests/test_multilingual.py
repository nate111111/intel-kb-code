"""Hebrew / Arabic / Persian / mixed text: normalisation, quotes, keyword search, names, embeddings."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from intelkb import textnorm
from intelkb.embed import Embedder, FakeEmbedder, OnnxEmbedder
from intelkb.index import Index
from intelkb.search import rrf

REPO = Path(__file__).resolve().parents[1]


# ---- textnorm ------------------------------------------------------------------------------
def test_hebrew_keys():
    assert textnorm.match_key("שָׁלוֹם") == "שלומ"                 # niqqud gone, final mem regular
    assert textnorm.name_key('צה"ל') == textnorm.name_key("צה״ל") == "צהל"
    assert textnorm.name_key("‏תל אביב‎") == "תל אביב"   # direction marks gone
    lex = textnorm.lex_tokens("ובבית בירושלים")
    assert "בית" in lex and "ירושלימ" in lex and "בירושלימ" in lex


def test_arabic_and_persian_keys():
    assert textnorm.name_key("علي") == textnorm.name_key("علی")       # yeh
    assert textnorm.name_key("كتاب") == textnorm.name_key("کتاب")     # kaf
    assert textnorm.name_key("مدرسة") == textnorm.name_key("مدرسه")   # teh marbuta
    assert textnorm.name_key("أحمد") == textnorm.name_key("احمد")     # alef with hamza
    assert textnorm.name_key("مُحَمَّد") == textnorm.name_key("محمد")  # tashkeel
    assert textnorm.name_key("٢٠٢٦") == textnorm.name_key("۲۰۲۶") == "2026"
    assert "رییس" in textnorm.lex_tokens("والرئيس")                    # wa- + al- stripped
    toks = textnorm.lex_tokens("می‌روم")                               # Persian half-space
    assert "میروم" in toks and "می" in toks and "روم" in toks


def test_original_span_is_returned():
    p = "הוא אמר: “שָׁלוֹם לכולם” היום"
    s, e = textnorm.find_original(p, '"שלום לכולם"')
    assert p[s:e] == "“שָׁלוֹם לכולם”"


# ---- quotes (Citer) --------------------------------------------------------------------------
def test_cite_hebrew_quote_with_niqqud(tmp_path):
    from intelkb.cite import Citer
    from intelkb.parsers import Parsed, Segment
    from intelkb.sources import Registry
    reg = Registry(tmp_path)
    text = "מערכת התשלומים בְּיְרוּשָׁלַיִם שייכת לאגף הכספים של צה״ל."
    parsed = Parsed(segments=[Segment(text=text, locator={"section": "סיכום"})], parser="test")
    snap, _ = reg.save({"key": "file:he", "kind": "file"}, parsed, "h1", "מסמך")
    r = Citer(reg).verify('שייכת לאגף הכספים של צה"ל', snap.source_id)
    assert r.ok and r.quote == "שייכת לאגף הכספים של צה״ל"            # original text returned
    assert not Citer(reg).verify("שייכת לאגף התקציבים", snap.source_id).ok


@pytest.mark.parametrize("text,plain", [("מַעֲרֶכֶת אורן תלויה ב-מערכת ירדן.", "מערכת אורן תלויה ב-מערכת ירדן"),
                                        ("نِظَامُ أورين تابع لـ قسم الأبحاث.", "نظام اورين تابع لـ قسم الابحاث")])
def test_cite_plain_quote_against_pointed_source(tmp_path, text, plain):
    """Load-test finding: a quote typed without niqqud/harakat must verify against pointed text
    (the stress corpus traps), with and without a source, and the pointed form too."""
    from intelkb.cite import Citer
    from intelkb.parsers import Parsed, Segment
    from intelkb.sources import Registry
    reg = Registry(tmp_path)
    snap, _ = reg.save({"key": "file:p", "kind": "file"}, Parsed(segments=[Segment(text=text, locator={})],
                                                                 parser="test"), "h1", "doc")
    for q, src in ((plain, snap.source_id), (plain, None), (text, None)):
        r = Citer(reg).verify(q, src)
        assert r.ok and r.quote.startswith(text[:6]), (q, src)


# ---- keyword search --------------------------------------------------------------------------
def _index(tmp_path, emb: Embedder | None = None) -> Index:
    idx = Index(tmp_path / "idx", emb or FakeEmbedder())
    rows = [
        {"id": "d1", "layer": "document", "title": "דוח", "text": "הישיבה התקיימה בירושלים בשבוע שעבר.", "names": "דוח"},
        {"id": "d2", "layer": "document", "title": "Report", "text": "The meeting was in Tel Aviv.", "names": "Report"},
        {"id": "d3", "layer": "document", "title": "گزارش", "text": "رئيس كتابخانه در تهران گفت.", "names": "گزارش"},
        {"id": "d4", "layer": "document", "title": "تقرير", "text": "وقال الرئيس في المدرسة.", "names": "تقرير"},
        {"id": "e1", "layer": "verified", "title": "צה״ל", "text": "צה״ל (Organization).", "names": "צה״ל IDF"},
    ]
    idx.put_group("g", rows, "x")
    idx.finish()
    return idx


def test_hebrew_prefix_and_variants_found(tmp_path):
    idx = _index(tmp_path)
    ids = lambda q, col: [r["id"] for r in idx.fts(q, 5, col)]
    assert "d1" in ids("ירושלים", "text_lex")                      # בירושלים
    assert "d1" in ids("בירושלים", "text_norm")
    assert "d3" in ids("رییس کتابخانه", "text_norm")               # Persian yeh/kaf vs Arabic forms
    assert "d4" in ids("رئيس", "text_lex")                          # والرئيس -> رئيس
    assert "e1" in ids('צה"ל', "names") or "e1" in ids('צה"ל', "text_norm")


def test_vectors_one_per_window_best_window_wins(tmp_path):
    emb = FakeEmbedder()
    emb.max_tokens = 24                                             # tiny windows (~3 chars per token)
    idx = Index(tmp_path / "idx", emb)
    long = "alpha " * 12 + "zebra crossing unique words here"
    idx.put_group("g", [{"id": "p1", "layer": "document", "title": "T", "text": long, "names": "T"},
                        {"id": "p2", "layer": "document", "title": "U", "text": "nothing relevant", "names": "U"}], "x")
    idx.finish()
    assert idx.vtable().count_rows() > 2                           # several windows for p1
    hits = idx.vector("zebra crossing unique words", 2)
    assert hits and hits[0]["id"] == "p1" and len({h["id"] for h in hits}) == len(hits)


def test_rrf_weights():
    s = rrf([["a", "b"], ["b", "a"]], 60, [2.0, 1.0])
    assert s["a"] > s["b"]


# ---- embeddings ------------------------------------------------------------------------------
class _Enc:
    def __init__(self, ids):
        self.ids = ids


class _FakeTok:
    """Word-level tokenizer: one token per word; ids 0/2 are BOS/EOS like XLM-R."""

    def __init__(self):
        self.vocab, self.inv = {}, {}

    def no_truncation(self): ...

    def no_padding(self): ...

    def encode(self, text, add_special_tokens=True):
        ids = []
        for w in text.split():
            if w not in self.vocab:
                self.vocab[w] = len(self.vocab) + 10
                self.inv[self.vocab[w]] = w
            ids.append(self.vocab[w])
        return _Enc(([0] + ids + [2]) if add_special_tokens else ids)

    def decode(self, ids):
        return " ".join(self.inv.get(i, "") for i in ids)


class _FakeSession:
    class _In:
        def __init__(self, n):
            self.name = n

    def get_inputs(self):
        return [self._In("input_ids"), self._In("attention_mask")]

    def run(self, _, feed):
        import numpy as np
        ids = feed["input_ids"]
        h = np.zeros((ids.shape[0], ids.shape[1], 8), dtype=np.float32)
        for b in range(ids.shape[0]):
            for t in range(ids.shape[1]):
                h[b, t, int(ids[b, t]) % 8] += 1.0
            h[b, 0] = h[b].sum(0)                                   # "CLS" sums the sequence
        return [h]


def test_onnx_embedder_windows_and_pooling():
    e = OnnxEmbedder(session=_FakeSession(), tokenizer=_FakeTok(), max_tokens=12)
    assert e.dim == 8
    words = " ".join(f"w{i}" for i in range(40))
    wins = e.windows(words, "Title | Section")
    assert len(wins) > 1 and all(w.startswith("Title | Section | ") for w in wins)
    assert all(len(e._tokens(w)) + 2 <= 12 for w in wins)          # every window fits the model
    v = e.embed(["a b c"])[0]
    assert abs(sum(x * x for x in v) - 1.0) < 1e-5                 # L2-normalised


@pytest.mark.skipif(not (REPO / "offline" / "models" / "bge-m3" / "tokenizer.json").exists()
                    and not os.environ.get("INTELKB_BGE_M3"), reason="BGE-M3 bundle not present")
def test_real_bge_m3_cross_lingual():
    path = os.environ.get("INTELKB_BGE_M3") or REPO / "offline" / "models" / "bge-m3"
    e = OnnxEmbedder(path=path)
    q, he, en, other = e.embed(["מי אחראי על מערכת התשלומים?", "אגף הכספים אחראי על מערכת התשלומים.",
                                "The finance department owns the payments system.", "מזג האוויר היום נאה."])
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    assert dot(q, he) > dot(q, other) and dot(q, en) > dot(q, other)


# ---- entity names ----------------------------------------------------------------------------
def test_entity_names_across_spellings(tmp_path):
    from intelkb.entities import Entity, EntityStore, fact_id
    store = EntityStore(tmp_path)
    store.upsert(Entity("org/tzahal", "Organization", "צה״ל", ["IDF"]))
    store.upsert(Entity("org/ministry", "Organization", "وزارة الدفاع", []))
    assert store.resolve('צה"ל', "Organization")["match"] == "org/tzahal"
    assert store.resolve("צהל", "Organization")["match"] == "org/tzahal"
    assert store.resolve("وزاره الدفاع", "Organization")["match"] == "org/ministry"     # teh marbuta
    assert fact_id("a", "p", "שָׁלוֹם") == fact_id("a", "p", "שלום")
