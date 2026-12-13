"""Long documents (intelkb/longdoc.py): a large text with no paragraph breaks is split at sentence
ends (Hebrew, Arabic, Persian, English) or into overlapping windows; citations still verify; the
card is written from a bounded sample; fact extraction runs part by part under
[ingest] max_fact_calls_per_doc_per_night and resumes on the next nights; Word-like documents
with ordinary paragraphs are unchanged."""
from __future__ import annotations

import re

import pytest

from intelkb import facts, longdoc
from intelkb.llm import BudgetExceeded, FakeLLM
from intelkb.parsers import Parsed, Segment
from intelkb.sources import SnapSegment, Snapshot, build_segments

from test_review import make_env

SENTENCES = {
    "en": "The northern relay station was inspected on Monday and found in good order. ",
    "he": "תחנת הממסר הצפונית נבדקה ביום שני ונמצאה תקינה לחלוטין. ",
    "ar": "هل تم فحص محطة الترحيل الشمالية يوم الاثنين ووجدت في حالة جيدة؟ ",
    "fa": "ایستگاه رله شمالی روز دوشنبه بازرسی شد و در وضعیت خوبی بود۔ ",
}
ENDS = (".", "!", "?", "؟", "۔", "׃")


@pytest.mark.parametrize("lang", list(SENTENCES))
def test_split_at_sentence_ends_in_four_languages(lang):
    sent = SENTENCES[lang]
    text = sent * 400                                   # one paragraph, ~25,000 characters, no line breaks
    spans = longdoc.split_spans(text, 2000)
    pieces = [text[a:b] for a, b in spans]
    assert len(pieces) > 5
    assert all(len(p) <= 2000 for p in pieces)
    assert all(p.endswith(ENDS) for p in pieces), [p[-5:] for p in pieces if not p.endswith(ENDS)][:3]
    assert all(p == text[a:b] for p, (a, b) in zip(pieces, spans))      # exact slices
    # nothing lost: the pieces cover the whole text (whitespace between them only)
    assert re.sub(r"\s", "", "".join(pieces)) == re.sub(r"\s", "", text)
    assert longdoc.needs_split(text, 2000)


def test_no_punctuation_falls_back_to_overlapping_windows():
    text = " ".join(f"token{i:05d}" for i in range(3000))       # 30,000 characters, no sentence end
    spans = longdoc.split_spans(text, 4000, overlap=200)
    assert len(spans) >= 8
    assert all(b - a <= 4000 for a, b in spans)
    for (a1, b1), (a2, b2) in zip(spans, spans[1:]):
        assert a2 < b1, "consecutive windows overlap"
        assert b1 - a2 <= 260
    assert spans[0][0] == 0 and spans[-1][1] == len(text)
    solid = "x" * 13000                                         # not even spaces
    sp = longdoc.split_spans(solid, 5000, overlap=200)
    assert [b - a for a, b in sp][:2] == [5000, 5000] and sp[-1][1] == 13000 and sp[1][0] == 4800


def test_paragraph_less_segment_becomes_anchored_parts():
    line = "Routine log line with no facts in it.\n"
    text = "Large log\n\n" + line * 2000 + "Needle Index is owned by Haystack Office.\n" + line * 20
    segs = build_segments(Parsed([Segment(text, {})], "text"), 6000)
    assert len(segs) > 10 and max(len(g.text) for g in segs) <= 6000
    assert [g.anchor for g in segs[:3]] == ["body.s1", "body.s2", "body.s3"]
    assert segs[0].label == f"body, part 1 of {len(segs)}"
    assert longdoc.base_label(segs[5].label) == "body"
    assert sum("Needle Index is owned by Haystack Office." in g.text for g in segs) == 1


def _word_like(tmp_path):
    from docx import Document
    d = Document()
    d.add_heading("Report", 1)
    for i in range(120):                                # one long section (~12,000 chars) of short paragraphs
        d.add_paragraph(f"Paragraph {i}: the system kept working as planned and the team wrote it down.")
    d.add_heading("Annex", 1)
    d.add_paragraph("Archive Vault is owned by Records Office.")
    p = tmp_path / "report.docx"
    d.save(p)
    return p


def test_word_like_document_with_paragraphs_unchanged(tmp_path):
    from intelkb import config
    from intelkb.index import chunk_text
    from intelkb.parsers import parse
    s = config.load(overrides={"ocr": {"mode": "none"}, "vision": {"mode": "off"}})
    parsed = parse(_word_like(tmp_path), s)
    before = build_segments(parsed, None)
    after = build_segments(parsed, longdoc.segment_limit(s))
    assert max(len(g.text) for g in before) > 6000             # a long section ...
    assert [(g.anchor, g.label, g.text) for g in after] == [(g.anchor, g.label, g.text) for g in before]
    assert [chunk_text(g.text) for g in after] == [chunk_text(g.text) for g in before]   # same passages


def test_fact_units_split_an_old_giant_segment():
    giant = "Core Banking is owned by Finance IT. " * 4000          # 148,000 characters in ONE old segment
    snap = Snapshot("doc-x", 1, {"title": "x"}, [SnapSegment("body.s1", "body", giant)])
    groups = facts._groups(snap, 5250)
    assert len(groups) > 20 and max(len(g) for g in groups) <= 5250 + 120
    assert all(g.startswith("[body.s1] (body)") for g in groups)
    small = Snapshot("doc-y", 1, {"title": "y"}, [SnapSegment("sec1.s1", "section A", "A short text. " * 300)])
    assert facts._groups(small, 5250) == ["[sec1.s1] (section A)\n" + "A short text. " * 300]


# ------------------------------------------------------------------ the nightly cycle
LINE = "Routine log line with no facts in it, repeated to make a large file.\n"
NEEDLE = "Needle Index is owned by Haystack Office."


def _big_text(lines: int = 4000) -> str:
    return "Large log\n\n" + LINE * lines + NEEDLE + "\n" + LINE * 30


def _env(tmp_path, monkeypatch, cap: int, extra: str = ""):
    docs = {"large_log.txt": (_big_text(), None),
            "small.md": ("# Small\n\nCore Banking is owned by Finance IT.\n", None)}
    return make_env(tmp_path, monkeypatch, docs,
                    f"[ingest]\nmax_segment_chars = 6000\nmax_fact_calls_per_doc_per_night = {cap}\n{extra}")


def _big(kb):
    sid = next(s for s in kb.registry.all_ids() if "large_log" in str(kb.registry.record(s)["origin"]))
    return sid, facts.unfinished(kb.repo_path, sid, kb.registry.record(sid)["current_version"])


def _cands(kb, sid):
    import yaml
    return yaml.safe_load((kb.repo_path / "candidates" / f"{sid}.yaml").read_text(encoding="utf-8"))


def test_citations_verify_on_split_passages(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = _env(tmp_path, monkeypatch, cap=0)                 # no cap: done in one night
    log = nightly(kb, ignore_window=True)
    assert not log.failed, log.failed
    sid, unfinished = _big(kb)
    assert unfinished is None
    snap = kb.registry.snapshot(sid)
    assert len(snap.segments) > 10 and max(len(g.text) for g in snap.segments) <= 6000
    d = _cands(kb, sid)
    hit = [c for c in d["candidates"] if c["subject"] == "Needle Index"]
    assert hit and d["parts_done"] == d["parts_total"] > 10
    r = kb.citer.verify(hit[0]["quote"], hit[0]["cite"])
    assert r.ok and r.key == hit[0]["cite"]
    seg = kb.citer.describe(hit[0]["cite"])
    assert NEEDLE in seg["text"] and "part" in seg["label"]
    # index passages: ids and cite keys resolve to the split segments
    kb.reload()
    kb.index.sync(kb.repo_path, kb.store)
    rows = kb.searcher().search("Needle Index Haystack Office", 10, ["document"], include_external=False)["results"]
    top = rows[0]
    assert top["id"].rsplit("~", 1)[0] == hit[0]["cite"] == top["cites"][0]["key"]
    assert NEEDLE in (kb.index.get(top["id"]) or {}).get("text", "")
    assert NEEDLE in kb.citer.describe(top["cites"][0]["key"])["text"]
    # a quote anywhere in another part verifies against that part
    mid = snap.segments[len(snap.segments) // 2]
    q = mid.text[100:160]
    r2 = kb.citer.verify(q, sid)
    assert r2.ok


def test_resume_across_nights_with_cap_and_digest(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = _env(tmp_path, monkeypatch, cap=10)
    calls = []
    real = FakeLLM._fake_json

    def spy(self, task, system, user):
        calls.append((task, len(user)))
        return real(self, task, system, user)

    monkeypatch.setattr(FakeLLM, "_fake_json", spy)
    monkeypatch.setattr(facts, "_today", lambda: "2026-12-01")
    log = nightly(kb, ignore_window=True)
    assert not log.failed, log.failed
    sid, d = _big(kb)
    assert d and d["parts_done"] == 10 and d["parts_total"] > 25
    total = d["parts_total"]
    digest = sorted((kb.repo_path / "digests").glob("*.md"))[-1].read_text(encoding="utf-8")
    assert f"long document in progress: 10 of {total} parts" in digest
    assert log.long_docs and log.long_docs[0]["done"] == 10
    # every prompt is bounded (no giant prompt)
    assert max(n for _, n in calls) < 60000
    card = (kb.repo_path / "cards" / f"{sid}.md").read_text(encoding="utf-8")
    # same day again: the cap is per day, nothing more is extracted
    calls.clear()
    nightly(kb, ignore_window=True)
    assert _big(kb)[1]["parts_done"] == 10
    assert not [t for t, _ in calls if t == "facts"] and _cands(kb, sid)["night_calls"] == 10
    # next nights: continues where it stopped, the card is not rewritten
    nights = 1
    for day in range(2, 10):
        monkeypatch.setattr(facts, "_today", lambda day=day: f"2026-12-{day:02d}")
        calls.clear()
        nightly(kb, ignore_window=True)
        nights += 1
        d = _cands(kb, sid)
        assert d["parts_done"] == min(total, 10 * nights)
        assert len([t for t, _ in calls if t == "facts"]) <= 10
        assert (kb.repo_path / "cards" / f"{sid}.md").read_text(encoding="utf-8") == card
        if d["parts_done"] == total:
            break
    assert d["parts_done"] == total
    assert any(c["subject"] == "Needle Index" for c in d["candidates"])
    assert len({c["id"] for c in d["candidates"]}) == len(d["candidates"])
    digest = sorted((kb.repo_path / "digests").glob("*.md"))[-1].read_text(encoding="utf-8")
    assert "long document in progress" not in digest.split("# Later run:")[-1]


def test_call_budget_keeps_the_parts_done(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = _env(tmp_path, monkeypatch, cap=0)
    real = FakeLLM._fake_json

    def limited(self, task, system, user):
        if self.budget is not None and self.calls >= self.budget:
            raise BudgetExceeded(f"LLM call budget of {self.budget} reached")
        return real(self, task, system, user)

    monkeypatch.setattr(FakeLLM, "_fake_json", limited)
    log = nightly(kb, budget=12, ignore_window=True)
    assert log.stopped_early == "LLM call budget reached"
    sid, d = _big(kb)
    assert d and 0 < d["parts_done"] < d["parts_total"]
    first = d["parts_done"]
    nightly(kb, budget=12, ignore_window=True)
    d2 = _cands(kb, sid)
    assert d2["parts_done"] > first                       # resumed, not started over


def test_huge_document_card_from_bounded_sample(tmp_path, monkeypatch):
    from intelkb import cards as cards_mod
    from intelkb import config
    s = config.load(overrides={"cards": {"sample_over_chars": 50000}})
    llm = FakeLLM(s)
    seen = []
    real = FakeLLM._fake_json
    monkeypatch.setattr(FakeLLM, "_fake_json", lambda self, t, sy, u: (seen.append((t, u)), real(self, t, sy, u))[1])
    segs = build_segments(Parsed([Segment("START marker sentence. " + LINE * 8000 + "END marker sentence.", {})],
                                 "text"), 6000)
    snap = Snapshot("doc-big", 1, {"title": "Big"}, segs)
    card = cards_mod.generate(llm, snap, _onto(), 60000, 40000)
    assert [t for t, _ in seen] == ["card"]                    # one call, no section summaries
    user = seen[0][1]
    assert len(user) < 60000
    assert "START marker" in user and "END marker" in user and "[...]" in user
    assert card["sampled"]["total_chars"] > 500000
    assert card["outline"] == ["body"]


def _onto():
    class O:
        version = "test"

        def prompt_text(self):
            return "classes: System"

        def is_class(self, x):
            return True
    return O()
