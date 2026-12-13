"""Search extras decided Dec 2026: A3 re-ranker, A4 document context, A5 query translation,
J1 learned-sparse lane, J4 page-aware passages, J6 glossary synonyms (offline, fake models)."""
from __future__ import annotations

import dataclasses
import io
import pickle
import sys
import types
import zipfile

import numpy as np
import pytest

from intelkb import config, evaluate, rerank, synonyms
from intelkb.embed import FakeEmbedder, OnnxEmbedder, read_sparse_head
from intelkb.entities import EntityStore
from intelkb.index import Index, card_context, chunk_text, page_of
from intelkb.parsers import Parsed, Segment
from intelkb.search import Searcher, lane_report
from intelkb.sources import Registry
from test_core import env  # noqa: F401  (KB with two markdown docs, fake LLM/embeddings)


@pytest.fixture(autouse=True)
def _no_installed_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("INTELKB_SETTINGS", str(tmp_path / "absent.toml"))   # defaults only (PC may have one)


def _settings(**search):
    return config.load(None, overrides={"embeddings": {"mode": "fake"}, "llm": {"provider": "fake"},
                                        "search": {"sources": ["kb"], "multi_query": 0, **search}})


def _repo(tmp_path, segments, title="Doc", card: dict | None = None):
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    reg = Registry(repo)
    snap, _ = reg.save({"key": f"file:{title}", "kind": "file"}, Parsed(segments=segments, parser="test"), "h-" + title, title)
    if card is not None:
        from intelkb import mdstore
        mdstore.write(repo / "cards" / f"{snap.source_id}.md",
                      {"source_id": snap.source_id, "version": snap.version, "card_status": "draft", **card}, "card")
    return repo, snap


def _searcher(s, idx, repo, llm=None):
    return Searcher(s, idx, EntityStore(repo), Registry(repo), llm)


# ---- J4: page-aware passages ------------------------------------------------------------------
def test_chunk_text_sentences_overlap_tail_and_table_header():
    sents = [f"Sentence number {i} talks about topic {i}." for i in range(60)]
    text = " ".join(sents)
    out = chunk_text(text, size=300, overlap=80, min_tail=120)
    assert len(out) > 3 and all(len(c) <= 300 * 1.25 for c in out)
    for c in out:                                         # cut at sentence ends only
        assert c.rstrip().endswith(".")
        assert c.split()[0] == "Sentence"
    assert out[1].split("\n")[0] in out[0]                # sentence-level overlap
    assert len(out[-1]) >= 120 or len(out) == 1           # no tiny tail
    joined = " ".join(out)
    assert all(s in joined for s in sents)                # nothing lost
    table = "| a | b |\n| --- | --- |\n" + "\n".join(f"| row{i} | value {i} |" for i in range(80))
    parts = chunk_text(table, size=400, overlap=0, min_tail=0)
    assert len(parts) > 2 and all(p.startswith("| a | b |\n| --- | --- |") for p in parts)
    assert chunk_text("short", 100, 10) == ["short"] and chunk_text("", 100, 10) == []
    assert page_of("p12.s4") == {"page": 12} and page_of("slide3.s1") == {"slide": 3} and page_of("sec1.s1") == {}


def test_passages_never_cross_a_page_and_hits_carry_the_page(tmp_path):
    p1 = " ".join(f"Alpha sentence {i} on the first page." for i in range(40))
    p2 = " ".join(f"Bravo sentence {i} on the second page." for i in range(40)) + " Zulufact is here."
    repo, snap = _repo(tmp_path, [Segment(p1, {"page": 1}), Segment(p2, {"page": 2})])
    idx = Index(tmp_path / "idx", FakeEmbedder(), chunk_chars=500, overlap=100)
    idx.sync(repo)
    rows = idx.table().search().where("layer = 'document'").limit(500).to_list()
    assert len(rows) > 4
    for r in rows:
        page = 1 if "#p1." in r["cite"] else 2
        assert ("Alpha" in r["text"]) == (page == 1) and ("Bravo" in r["text"]) == (page == 2)
    res = _searcher(_settings(translate_query=False), idx, repo).search("Zulufact", 3, layers=["document"])
    assert res["results"][0]["page"] == 2 and res["results"][0]["extra"]["page"] == 2


# ---- A4: document context ---------------------------------------------------------------------
def test_card_context_goes_before_passages_but_text_is_unchanged(tmp_path):
    card = {"title": "Quarterly note", "summary": "This note covers the Zanzibar logistics hub. It lists suppliers. "
            "Third sentence. Fourth sentence is cut.", "entities": [{"name": "Kestrel Shipping", "type": "Org"}]}
    ctx, names = card_context(card, 300)
    assert ctx.startswith("Quarterly note: This note covers the Zanzibar") and "Fourth" not in ctx
    assert names == "Kestrel Shipping"
    repo, snap = _repo(tmp_path, [Segment("Deliveries arrive every Tuesday by truck.", {"page": 3})], card=card)
    idx = Index(tmp_path / "idx", FakeEmbedder())
    idx.sync(repo)
    hits = idx.fts("Zanzibar", 5, "text_norm", "layer IN ('document')")
    assert hits and hits[0]["text"] == "Deliveries arrive every Tuesday by truck."      # shown text unchanged
    assert idx.fts("Kestrel", 5, "names", "layer IN ('document')")
    off = Index(tmp_path / "idx2", FakeEmbedder())
    off.doc_context = "off"
    off.sync(repo)
    assert not off.fts("Zanzibar", 5, "text_norm", "layer IN ('document')")


# ---- A5: query translation --------------------------------------------------------------------
def test_query_translation_reaches_arabic_documents(tmp_path):
    from intelkb.llm import FakeLLM
    from intelkb.embed import Embedder
    repo, _ = _repo(tmp_path, [Segment("وصلت الشحنة إلى ميناء العقبة يوم الأحد.", {"page": 1})], title="ar")
    idx = Index(tmp_path / "idx", Embedder())                          # keyword lanes only
    idx.sync(repo)
    llm = FakeLLM()
    llm.translate_reply = {"ar": "ميناء العقبة", "en": "Aqaba port"}
    s = _settings(translate_to=["ar", "en", "he"])
    res = _searcher(s, idx, repo, llm).search("נמל עקבה", 5, layers=["document"], explain=True)
    assert res["results"] and "العقبة" in res["results"][0]["text"]
    assert res["translations_used"] == {"ar": "ميناء العقبة", "en": "Aqaba port"}
    assert any(l["lane"].startswith("translation:ar") for l in res["explain"]["lanes"])
    calls = llm.calls
    _searcher(s, idx, repo, llm).search("נמל עקבה", 5, layers=["document"])
    assert llm.calls == calls                                          # cached: no second call
    off = _searcher(_settings(translate_query=False), idx, repo, llm).search("נמל עקבה", 5, layers=["document"])
    assert not off["results"] and "translations_used" not in off


# ---- J6: glossary synonyms --------------------------------------------------------------------
def test_glossary_synonyms_expand_keyword_search(tmp_path):
    repo, _ = _repo(tmp_path, [Segment("The Payments Gateway was moved to the new datacenter.", {"page": 1})])
    (repo / "SCHEMA.md").write_text("# Schema\n\n## 8. Glossary\n\n<!-- glossary entries below -->\n"
                                    "- **PGW**: Payments Gateway (aliases: PayGW, PG-2)\n"
                                    "- **Opsdesk**: the operations help desk that answers calls at night\n",
                                    encoding="utf-8")
    syn = synonyms.load(_settings(), repo)
    assert syn.count == 1 and syn.groups[0] == ["PGW", "PayGW", "PG-2", "Payments Gateway"]   # long meaning left out
    idx = Index(tmp_path / "idx", FakeEmbedder())
    idx.sync(repo)
    res = _searcher(_settings(translate_query=False), idx, repo).search("PayGW datacenter move", 5,
                                                                         layers=["document"], explain=True)
    assert "PayGW -> Payments Gateway" in res["synonyms_used"]
    assert "1 groups" in res["explain"]["synonyms"]
    lanes = res["results"][0]["lanes"]
    assert any(k.startswith("synonym:Payments Gateway") for k in lanes)
    # an extra file in the KB repo; a missing configured file is an error, not a silent no-op
    (repo / "synonyms.txt").write_text("# local terms\nnorth site = site N = צפון\n", encoding="utf-8")
    syn2 = synonyms.load(_settings(synonyms_file="synonyms.txt"), repo)
    assert syn2.count == 2 and syn2.from_file == 1 and not syn2.error
    bad = _settings(synonyms_file="nope.txt")
    assert "not found" in synonyms.load(bad, repo).error
    res = _searcher(bad, idx, repo).search("PayGW", 3)
    assert any("synonyms" in w for w in res["warnings"])
    assert synonyms.load(_settings(synonyms=False), repo).count == 0


# ---- J1: learned-sparse lane ------------------------------------------------------------------
def _fake_pt(path, w, b, storage="HalfStorage", dtype="<f2"):
    """A file laid out like torch.save(state_dict): zip with data.pkl naming torch.<Storage> + raw data/N."""
    mod = types.ModuleType("torch")
    cls = type(storage, (), {"__module__": "torch"})
    setattr(mod, storage, cls)
    sys.modules["torch"], old = mod, sys.modules.get("torch")
    try:
        pkl = pickle.dumps({"weight": (cls, "0", 1024), "bias": (cls, "1", 1)}, protocol=2)
    finally:
        if old is None:
            del sys.modules["torch"]
        else:
            sys.modules["torch"] = old
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        z.writestr("sparse_linear/data.pkl", pkl)
        z.writestr("sparse_linear/byteorder", "little")
        z.writestr("sparse_linear/data/0", np.asarray(w, dtype=dtype).tobytes())
        z.writestr("sparse_linear/data/1", np.asarray(b, dtype=dtype).tobytes())
        z.writestr("sparse_linear/version", "3\n")
    path.write_bytes(buf.getvalue())


def test_sparse_head_is_read_without_torch(tmp_path):
    w = np.linspace(-1, 1, 1024)
    _fake_pt(tmp_path / "sparse_linear.pt", w, [0.25])
    W, b = read_sparse_head(tmp_path / "sparse_linear.pt")
    assert W.shape == (1024,) and abs(float(W[-1]) - 1.0) < 1e-3 and abs(float(np.asarray(b).reshape(-1)[0]) - 0.25) < 1e-3
    _fake_pt(tmp_path / "f32.pt", w, [0.5], "FloatStorage", "<f4")
    assert abs(float(read_sparse_head(tmp_path / "f32.pt")[0][1]) - float(w[1])) < 1e-6
    np.savez(tmp_path / "h.npz", W=w, b=np.array([0.1]))
    assert read_sparse_head(tmp_path / "h.npz")[0].shape == (1024,)


class _Enc:
    def __init__(self, ids):
        self.ids = ids


class _Tok:
    """Word-level toy tokenizer: <s>=0 </s>=2; words get ids from 10 on."""
    def __init__(self):
        self.vocab: dict[str, int] = {}

    def no_truncation(self): ...

    def no_padding(self): ...

    def encode(self, text, add_special_tokens=True):
        ids = [self.vocab.setdefault(w, 10 + len(self.vocab)) for w in text.split()]
        return _Enc(([0] + ids + [2]) if add_special_tokens else ids)

    def decode(self, ids):
        inv = {v: k for k, v in self.vocab.items()}
        return " ".join(inv.get(i, "") for i in ids)


class _Sess:
    """last_hidden_state with hidden size 2: dim 0 = token id / 100 (so the head weight grows with the id)."""
    class _I:
        def __init__(self, n):
            self.name = n

    class _O:
        name = "last_hidden_state"

    def get_inputs(self):
        return [self._I("input_ids"), self._I("attention_mask")]

    def get_outputs(self):
        return [self._O()]

    def run(self, _names, feed):
        ids = feed["input_ids"].astype(np.float32)
        return [np.stack([ids / 100.0, np.ones_like(ids)], axis=-1)]


def test_onnx_sparse_weights_from_hidden_state():
    emb = OnnxEmbedder(session=_Sess(), tokenizer=_Tok(), sparse_head=([1.0, 0.0], 0.0))
    assert emb.sparse_enabled
    vecs, sps = emb.embed_with_sparse(["alpha beta alpha"])
    assert len(vecs[0]) == 2
    sp = sps[0]
    assert set(sp) == {emb.tok.vocab["alpha"], emb.tok.vocab["beta"]}       # specials dropped, one entry per token
    assert all(v > 0 for v in sp.values())
    assert emb.query_sparse("beta") == {emb.tok.vocab["beta"]: sp[emb.tok.vocab["beta"]]}
    plain = OnnxEmbedder(session=_Sess(), tokenizer=_Tok())
    assert not plain.sparse_enabled and plain.query_sparse("alpha") == {}


def test_sparse_lane_index_and_search(tmp_path):
    repo, _ = _repo(tmp_path, [Segment("kestrel harbour cranes were repaired", {"page": 1}),
                               Segment("nothing about birds or ports here at all", {"page": 2})])
    emb = FakeEmbedder()
    emb.sparse_enabled = True
    idx = Index(tmp_path / "idx", emb)
    idx.sync(repo)
    assert idx.stable().count_rows() >= 2
    hits = idx.sparse("kestrel cranes", 5)
    assert hits and "#p1." in hits[0]["cite"] and hits[0]["_sparse"] > 0
    assert idx.sparse("kestrel", 5, "layer IN ('wiki')") == []
    s = _settings(sparse_lane=True, translate_query=False)
    res = _searcher(s, idx, repo).search("kestrel cranes", 3, explain=True)
    assert any(l["lane"] == "sparse" and l["hits"] for l in res["explain"]["lanes"])
    assert res["explain"]["sparse"] == "on"
    # an embedder without a sparse head: the lane warns instead of silently doing nothing
    idx2 = Index(tmp_path / "idx2", FakeEmbedder())
    idx2.sync(repo)
    res = _searcher(s, idx2, repo).search("kestrel", 3)
    assert any("sparse" in w for w in res["warnings"])
    # switching the sparse lane changes the index fingerprint: a full rebuild in a new generation (J2)
    off = Index(tmp_path / "idx", FakeEmbedder())
    assert off.needs_rebuild
    first = off._current_name()
    off.sync(repo)
    assert off._current_name() != first and not off.needs_rebuild


def test_chunking_settings_start_a_new_generation(tmp_path):
    """J4 x J2: the passage split mode is part of the index fingerprint; a change rebuilds beside CURRENT."""
    repo, _ = _repo(tmp_path, [Segment("Alpha one. Alpha two. Alpha three.", {"page": 1})])
    idx = Index(tmp_path / "idx", FakeEmbedder())
    idx.sync(repo)
    first = idx._current_name()
    assert not Index(tmp_path / "idx", FakeEmbedder(), chunk_split="sentence").needs_rebuild
    chars = Index(tmp_path / "idx", FakeEmbedder(), chunk_split="chars")
    assert chars.needs_rebuild
    chars.sync(repo)
    assert chars._current_name() != first and idx.fts("Alpha", 3)
    tail = Index(tmp_path / "idx", FakeEmbedder(), chunk_split="chars")
    tail.min_tail = 50                                        # set after opening: re-fingerprinted too
    assert tail.needs_rebuild


# ---- A3: re-ranker ----------------------------------------------------------------------------
def test_reranker_reads_whole_passage_best_window():
    class Sess:
        def get_inputs(self):
            return [types.SimpleNamespace(name="input_ids"), types.SimpleNamespace(name="attention_mask")]

        def run(self, _n, feed):            # logit high when the window holds token id of "needle"
            hit = (feed["input_ids"] == tok.vocab["needle"]).any(axis=1)
            return [np.where(hit, 4.0, -4.0).reshape(-1, 1)]
    tok = _Tok()
    tok.encode("needle")
    r = rerank.Reranker(session=Sess(), tokenizer=tok, max_tokens=24, max_windows=8)
    long = " ".join(["filler"] * 60 + ["needle"])          # the match is far past the first window
    sc = r.score("where is it", [long, "filler " * 10])
    assert sc[0] > 0.95 and sc[1] < 0.05


def test_rerank_modes_deep_flag_and_low_relevance(env):  # noqa: F811
    from intelkb.pipeline import nightly
    s, kb, _ = env
    nightly(kb, ignore_window=True)
    base = kb.searcher()
    res = base.search("Core Banking owner", 5, deep=True)
    assert "reranked" not in res and any("switched off" in w for w in res["warnings"])   # default: off
    deep = dataclasses.replace(base, settings=evaluate._override(
        evaluate._override(s, "search.rerank", "deep"), "search.rerank_model", "fake"))
    plain = deep.search("Core Banking owner", 5)
    assert "reranked" not in plain and "warnings" not in plain
    res = deep.search("Core Banking owned", 5, deep=True, explain=True)
    assert res["reranked"] and all("rerank_score" in r for r in res["results"])
    sc = [r["rerank_score"] for r in res["results"]]
    assert sc == sorted(sc, reverse=True) and res["explain"]["rerank"]["used"]
    strict = dataclasses.replace(deep, settings=evaluate._override(deep.settings, "search.rerank_min_score", 0.99))
    low = strict.search("cafeteria menu Core", 5, deep=True)
    assert low.get("low_relevance") is True
    assert evaluate.configs_for(kb, ["fused+rerank"]) == {}        # no bundled model in tests: skipped


def test_eval_configs_and_lane_report(env, monkeypatch):  # noqa: F811
    s, kb, _ = env
    names = set(evaluate.configs_for(kb, ["fused-no-translate", "fused-no-synonyms", "fused-no-sparse"]))
    assert names == {"fused-no-translate", "fused-no-synonyms"}          # sparse lane off: nothing to compare
    monkeypatch.setattr(kb.shared, "settings", evaluate._override(s, "search.rerank_model", "fake"))
    assert "fused+rerank" in evaluate.configs_for(kb, ["fused+rerank"])
    rows = {what: (ok, d) for ok, what, d in lane_report(s, [kb])}
    assert rows["re-ranker (deep search)"][0] is None                   # off by default
    assert rows["learned-sparse lane"][0] is None
    assert rows["query translation"][0] is True
    assert rows["KB 't' synonyms"][0] is True and "groups" in rows["KB 't' synonyms"][1]


@pytest.mark.parametrize("key", ["rerank", "sparse_lane"])
def test_optional_search_extras_are_off_by_default(key):
    s = config.load(None)
    assert s.get(f"search.{key}") in ("off", False)
