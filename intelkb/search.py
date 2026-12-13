"""Fused search: multi-query BM25 + n-gram names + vectors (+ learned sparse, J1) + Confluence RAG,
merged with RRF, then graph expansion through verified facts.

Extra keyword lanes: the query translated into the other languages (A5, [search] translate_query)
and curated synonyms from the SCHEMA.md glossary (J6). Optional re-ranker on the fused top
candidates (A3, [search] rerank: off | deep | always). `explain=True` shows what each lane did."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from . import prompts, rag_client
from .config import Settings
from .entities import EntityStore
from .index import Index
from .llm import LLM
from .sources import Registry

_TRANSLATIONS: dict[tuple, list[tuple[str, str]]] = {}     # (query, langs, model) -> translations (A5)
LAYER_WEIGHT = {"wiki": 1.15, "concept": 1.1, "finding": 1.1, "working": 0.95, "verified": 1.2, "candidate": 1.0, "card": 1.0, "document": 1.0, "external": 0.9,
                "imported": 0.9}     # imported: pages of an AI-built KB (importkb.py), unverified


def rrf(lists: list[list[str]], k: int = 60, weights: list[float] | None = None) -> dict[str, float]:
    """Reciprocal rank fusion; ``weights`` (one per list, default 1.0) scale each list's votes."""
    score: dict[str, float] = {}
    for n, lst in enumerate(lists):
        w = weights[n] if weights and n < len(weights) else 1.0
        for rank, key in enumerate(lst):
            score[key] = score.get(key, 0.0) + w / (k + rank + 1)
    return score


@dataclass
class Searcher:
    settings: Settings
    index: Index
    store: EntityStore
    registry: Registry
    llm: LLM | None = None
    web_file_url: str = ""
    gap_log: Path | None = None          # gaps.jsonl: searches with no approved answer (see gaps.py)

    def rewrites(self, q: str) -> list[str]:
        n = int(self.settings.get("search.multi_query", 0) or 0)
        if not n or self.llm is None:
            return [q]
        try:
            res = self.llm.json("rewrite", prompts.REWRITE_SYSTEM.format(n=n), f"QUESTION: {q}")
            extra = [x for x in res.get("queries", []) if isinstance(x, str) and x.strip()]
        except Exception:
            extra = []
        return list(dict.fromkeys([q, *extra]))[: n + 1]

    def _link(self, cite: str) -> str | None:
        if not self.web_file_url or not cite or "@v" not in cite or "#" not in cite:
            return None
        sid, rest = cite.split("@v", 1)
        v, anchor = rest.split("#", 1)
        return self.web_file_url.replace("{path}", f"sources/{sid}/v{v}.md").replace("{anchor}", anchor)

    def translations(self, q: str) -> list[tuple[str, str]]:
        """A5: the query in the other languages of [search] translate_to (keyword and name lanes only).
        One short LLM call per new query; cached in memory. [] when off, no LLM, or the call fails."""
        s = self.settings
        if not s.get("search.translate_query", True) or self.llm is None:
            return []
        from .language import query_lang
        own = query_lang(q)
        langs = [str(x) for x in (s.get("search.translate_to") or []) if str(x) and str(x) != own]
        if not langs:
            return []
        key = (q, tuple(langs), getattr(self.llm, "model", ""))
        if key in _TRANSLATIONS:
            return _TRANSLATIONS[key]
        try:
            res = self.llm.json("translate", prompts.TRANSLATE_SYSTEM.format(langs=", ".join(langs)),
                                prompts.as_data("search query", q))
            tr = res.get("translations") if isinstance(res, dict) else None
            out = [(lang, str(tr[lang]).strip()) for lang in langs
                   if isinstance(tr, dict) and isinstance(tr.get(lang), str) and str(tr[lang]).strip()
                   and str(tr[lang]).strip() != q]
        except Exception:
            return []                                    # translation failure must not break search
        if len(_TRANSLATIONS) > 512:
            _TRANSLATIONS.clear()
        _TRANSLATIONS[key] = out
        return out

    def synonyms(self):
        from . import synonyms
        return synonyms.load(self.settings, self.registry.repo)

    def search(self, query: str, top_k: int | None = None, layers: list[str] | None = None,
               include_external: bool = True, agent: str | None = None, deep: bool = False,
               explain: bool = False, include_history: bool = False, pool: int | None = None) -> dict:
        """deep: re-rank the top candidates with the cross-encoder (A3) when [search] rerank allows it.
        explain: add lanes run, weights, counts, timings and what each lane found (J7).
        include_history: also return up to 5 superseded facts, after every current hit.
        pool: candidates per lane (default 3 x top_k); a pager passes a fixed pool so every page
        comes from the same ranking."""
        s = self.settings
        t0 = time.perf_counter()
        lanes: list[dict] = []            # explain: what ran, with which weight, how many hits, how long
        k = top_k or int(s.get("search.top_k", 10))
        pool = max(int(pool or 0), k * 3)
        where = None
        if layers:
            where = "layer IN (" + ",".join(f"'{l}'" for l in layers) + ")"
        rows: dict[str, dict] = {}
        lists: list[list[str]] = []
        weights: list[float] = []
        lane_names: list[str] = []        # parallel to lists: lane of each ranked list (explain positions)
        warnings: list[str] = []
        tq = time.perf_counter()
        queries = self.rewrites(query)
        rewrite_ms = round((time.perf_counter() - tq) * 1000, 1)
        w_orig = float(s.get("search.original_query_weight", 2.0) or 1.0)   # the user's own words count more
        w_lex = float(s.get("search.lex_weight", 0.6) or 0.0)               # prefix/morphology variants

        def keyword(q: str, wq: float, tag: str) -> None:
            for col, wc in (("text_norm", 1.0), ("text_lex", w_lex), ("names", 1.0)):
                if wc <= 0:
                    continue
                tl = time.perf_counter()
                res = self.index.fts(q, pool, col, where)
                lists.append([r["id"] for r in res]); weights.append(wq * wc); lane_names.append(f"{tag}:{col}")
                lanes.append({"lane": f"{tag}:{col}", "query": q, "weight": round(wq * wc, 3), "hits": len(res),
                              "ms": round((time.perf_counter() - tl) * 1000, 1)})
                for r in res:
                    rows.setdefault(r["id"], r)

        for qi, q in enumerate(queries):
            keyword(q, w_orig if qi == 0 else 1.0, "query" if qi == 0 else f"rewrite{qi}")
        trans = self.translations(query)                                      # A5
        w_tr = float(s.get("search.translate_weight", 0.8) or 0.0)
        for lang, q in trans if w_tr > 0 else []:
            keyword(q, w_tr, f"translation:{lang}")
        syn = self.synonyms()                                                 # J6
        if syn.error:
            warnings.append(f"synonyms: {syn.error}")
        w_syn = float(s.get("search.synonym_weight", 0.8) or 0.0)
        expansions = syn.expand(query, int(s.get("search.synonyms_max", 4) or 4)) if w_syn > 0 else []
        for v, term, other in expansions:
            keyword(v, w_syn, f"synonym:{other}")
        tl = time.perf_counter()
        for res in [self.index.vector(query, pool, where)]:
            lists.append([r["id"] for r in res]); weights.append(w_orig); lane_names.append("vector")
            lanes.append({"lane": "vector", "query": query, "weight": round(w_orig, 3), "hits": len(res),
                          "ms": round((time.perf_counter() - tl) * 1000, 1)})
            for r in res:
                rows.setdefault(r["id"], r)
        sparse_on = bool(s.get("search.sparse_lane", False))                 # J1
        if sparse_on and hasattr(self.index, "sparse"):
            tl = time.perf_counter()
            res = self.index.sparse(query, pool, where)
            w_sp = float(s.get("search.sparse_weight", 1.0) or 0.0)
            lists.append([r["id"] for r in res]); weights.append(w_sp)
            lane_names.append("sparse")
            lanes.append({"lane": "sparse", "query": query, "weight": round(w_sp, 3), "hits": len(res),
                          "ms": round((time.perf_counter() - tl) * 1000, 1)})
            for r in res:
                rows.setdefault(r["id"], r)
            if not getattr(self.index.emb, "sparse_enabled", False):
                warnings.append("sparse lane is on in settings but the embedding model has no sparse head "
                                f"({getattr(self.index.emb, 'sparse_error', '') or 'not a BGE-M3 ONNX model'}); see intelkb doctor")
        external = []
        if include_external and "confluence_rag" in s.get("search.sources", []):
            try:
                ingested = self._ingested_pages()
                for i, h in enumerate(rag_client.search(s, query, pool)):
                    if h["page_id"] and h["page_id"] in ingested:
                        continue          # same page is in the KB: show our version only
                    rid = f"rag:{h['page_id'] or h['url'] or i}"
                    rows[rid] = {"id": rid, "layer": "external", "title": h["title"], "text": h["text"],
                                 "cite": h["url"] or h["page_id"], "label": s.get("search.external_label", "unverified"),
                                 "status": "unverified", "extra": json.dumps({"url": h["url"], "page_id": h["page_id"]})}
                    external.append(rid)
                lists.append(external); weights.append(1.0); lane_names.append("confluence_rag")
                lanes.append({"lane": "confluence_rag", "query": query, "weight": 1.0, "hits": len(external)})
            except Exception as e:  # RAG down must not break search
                external = []
                rows["_rag_error"] = {"error": str(e)}
        scores = rrf(lists, int(s.get("search.rrf_k", 60)), weights) if s.get("search.fusion", "rrf") == "rrf" else \
            {rid: 1.0 / (i + 1) for i, rid in enumerate(x for lst in lists for x in lst)}
        for rid in scores:
            scores[rid] *= LAYER_WEIGHT.get(rows.get(rid, {}).get("layer"), 1.0)
        # re-ranker (A3): off | deep (only deep=true searches) | always
        from . import rerank as rr
        rmode = rr.mode(s)
        use_rerank = rmode == "always" or (rmode == "deep" and deep)
        if deep and rmode == "off":
            warnings.append("deep search is switched off on this server ([search] rerank = off); "
                            "results are the normal fused ranking")
        reranker = rr.get_reranker(s) if use_rerank else None
        if use_rerank and reranker is None:
            warnings.append("re-ranker model not loaded (see intelkb doctor); results are the normal fused ranking")
        want = max(k, int(s.get("search.rerank_top", 30) or 30)) if reranker is not None else k
        # one hit per citation for document chunks
        cands, seen_cites = [], set()
        history: list[dict] = []          # superseded facts: labelled, ranked last, hidden unless asked
        from .language import prefer            # [language] both: the version in the query's language
        for rid in prefer(sorted(scores, key=lambda r: -scores[r]), rows, query):
            r = rows.get(rid)
            if not r or "id" not in r:
                continue
            if r["layer"] in ("document", "imported"):
                if r["cite"] in seen_cites:
                    continue
                seen_cites.add(r["cite"])
            if r.get("status") == "superseded":
                if len(history) < 5:
                    history.append(self._format(r, scores[rid]))
                continue
            if len(cands) < want:
                cands.append(rid)
            elif len(history) >= 5:
                break
        rscores: dict[str, float] = {}
        low = False
        if reranker is not None and cands:
            try:
                got = reranker.score(query, [rr.best_text(rows[r]) for r in cands])
                rscores = dict(zip(cands, got))
                cands = sorted(cands, key=lambda r: (-rscores[r], -scores[r]))
                low = max(got) < float(s.get("search.rerank_min_score", 0.2) or 0.0)
            except Exception as e:                   # noqa: BLE001  re-ranker failure: keep fused order
                warnings.append(f"re-ranker failed ({type(e).__name__}); results are the normal fused ranking")
                rscores = {}
        ranked = []
        for rid in cands[:k]:
            d = self._format(rows[rid], scores[rid])
            if rid in rscores:
                d["rerank_score"] = round(rscores[rid], 4)
            ranked.append(d)
        if include_history:               # up to 5 outdated facts, after every current hit, never above one
            ranked += history
        related = self._expand(ranked) if s.get("search.graph_expand", True) else []
        if self.gap_log is not None and not layers:          # gap log (gaps.py)
            from .gaps import record
            record(self.gap_log, query, ranked, agent)
        out = {"query": query, "queries_used": queries, "results": ranked, "related_facts": related,
               "superseded_hidden": ([h["id"] for h in history] if not include_history else []),
               "note": "Layers: wiki, concept, finding and verified are approved knowledge (status ai_verified = "
                       "approved by the AI reviewer, label it 'AI-checked'; superseded = history only; a finding "
                       "with status stale cites facts that changed); candidate and card are AI output "
                       "(unverified); imported is a page of an AI-built KB imported as unverified material (orientation only: "
                       "check the raw sources in its based_on); working is the AI-written working wiki (orientation only: verify with "
                       "facts or sources before stating); document is source text; external is Confluence "
                       "RAG (unverified)."}
        if trans:
            out["translations_used"] = {lang: q for lang, q in trans}
        if expansions:
            out["synonyms_used"] = [f"{term} -> {other}" for _v, term, other in expansions]
        if rscores:
            out["reranked"] = True
            if low:
                out["low_relevance"] = True
                out["note"] += (" low_relevance: the re-ranker found no passage that clearly answers the "
                                "question (best score below [search] rerank_min_score); say so rather than guess.")
        if "_rag_error" in rows:
            warnings.insert(0, f"Confluence RAG unavailable: {rows['_rag_error']['error']}")
        if warnings:
            out["warnings"] = warnings
        if explain:                       # intelkb search --explain / search(explain=true)  (research J7)
            pos: dict[str, dict] = {}
            for name, lst in zip(lane_names, lists):
                for i, rid in enumerate(lst):
                    pos.setdefault(rid, {})[name] = i + 1
            for d in ranked:
                d["lanes"] = pos.get(d["id"], {})
            out["explain"] = {
                "queries": {"original": query, "rewrites": queries[1:], "rewrite_ms": rewrite_ms,
                            "multi_query": int(s.get("search.multi_query", 0) or 0)},
                "layers_filter": layers or "all",
                "lanes": lanes,
                "fusion": {"method": s.get("search.fusion", "rrf"), "rrf_k": int(s.get("search.rrf_k", 60)),
                           "original_query_weight": w_orig, "lex_weight": w_lex,
                           "layer_weights": LAYER_WEIGHT},
                "counts": {"candidates_pooled": len([r for r in rows if not r.startswith("_")]),
                           "scored": len(scores), "returned": len(ranked), "related_facts": len(related),
                           "external": len(external), "pool_per_lane": pool},
                "rerank": {"mode": rmode, "used": bool(rscores), "top": want if reranker is not None else 0,
                           "model": getattr(reranker, "model_id", None)},
                "translation": {"on": bool(s.get("search.translate_query", True)), "llm": self.llm is not None,
                                "used": {lang: q for lang, q in trans}},
                "synonyms": syn.summary() if s.get("search.synonyms", True) else "off",
                "sparse": ("off" if not sparse_on else
                           "on" if getattr(self.index.emb, "sparse_enabled", False) else "on in settings, no sparse head"),
                "doc_context": s.get("search.doc_context", "card"),
                "graph_expand": bool(s.get("search.graph_expand", True)),
                "ms_total": round((time.perf_counter() - t0) * 1000, 1)}
        return out

    def _format(self, r: dict, score: float) -> dict:
        extra = json.loads(r.get("extra") or "{}") if isinstance(r.get("extra"), str) else (r.get("extra") or {})
        cites = [c for c in (r.get("cite") or "").split() if c]
        d = {"layer": r["layer"], "id": r["id"], "title": r.get("title"), "text": (r.get("text") or "")[:1200],
             "status": r.get("status"), "label": r.get("label"), "score": round(score, 5)}
        if r.get("entity_id"):
            d["entity_id"] = r["entity_id"]
        if isinstance(extra, dict):
            for key in ("page", "slide"):                # J4: exact page of a document passage
                if extra.get(key) is not None:
                    d[key] = extra[key]
        if cites:
            d["cites"] = [{"key": c, "link": self._link(c)} for c in cites]
        if extra:
            d["extra"] = extra
        if r["layer"] in ("candidate", "card", "external") or r.get("status") == "model_description":
            d["verification"] = "unverified"
        elif r["layer"] == "imported" or (isinstance(extra, dict) and extra.get("imported_kb")):
            d["verification"] = ("unverified: page of an imported AI-built KB; never approved knowledge; "
                                 "check its based_on sources before stating")
        elif r["layer"] == "working":
            d["verification"] = "AI-written: orientation only; verify with facts or sources before stating"
        return d

    def _expand(self, ranked: list[dict]) -> list[dict]:
        out, seen = [], set()
        for r in ranked[:5]:
            eid = r.get("entity_id")
            if not eid or eid in seen:
                continue
            seen.add(eid)
            for n in self.store.neighbours(eid)[:8]:
                other = self.store.get(n["entity"])
                out.append({"from": eid, "direction": n["direction"], "property": n["property"],
                            "entity": n["entity"], "entity_name": other.name if other else n["entity"],
                            "fact_id": n["fact_id"], "status": n["status"]})
        return out

    def _ingested_pages(self) -> set[str]:
        pages = set()
        for sid in self.registry.all_ids():
            o = (self.registry.record(sid) or {}).get("origin") or {}
            if o.get("page_id"):
                pages.add(str(o["page_id"]))
        return pages


def lane_report(settings, kbs) -> list[tuple[bool | None, str, str]]:
    """What each search lane loaded (J7): (ok, what, detail) rows for server start-up and doctor.
    ok None = switched off on purpose; False = switched on but not working."""
    s = settings
    rows: list[tuple[bool | None, str, str]] = []
    from . import rerank as rr
    ok, d = rr.status(s)
    rows.append((ok, "re-ranker (deep search)", d))
    tr = bool(s.get("search.translate_query", True))
    rows.append((True if tr else None, "query translation",
                 f"on: keyword and name search also in {', '.join(map(str, s.get('search.translate_to') or []))} "
                 "(one LLM call per new query)" if tr else "off ([search] translate_query)"))
    ctx = str(s.get("search.doc_context", "card") or "off")
    rows.append((True if ctx == "card" else None, "document context before passages",
                 "card summary + main names" if ctx == "card" else "off ([search] doc_context)"))
    split = str(s.get("ingest.chunk_split", "sentence") or "sentence")
    rows.append((True, "passage splitting", f"{split}, inside one page/segment, {s.get('ingest.chunk_chars', 1800)} chars"))
    sp = bool(s.get("search.sparse_lane", False))
    if not sp:
        rows.append((None, "learned-sparse lane", "off ([search] sparse_lane)"))
    else:
        emb = None
        for k in kbs:
            emb = k.shared.embedder
            break
        if emb is not None and getattr(emb, "sparse_enabled", False):
            rows.append((True, "learned-sparse lane", f"{getattr(emb, 'model_id', '')} sparse head loaded"))
        else:
            rows.append((False, "learned-sparse lane",
                         f"on in settings but no sparse head: {getattr(emb, 'sparse_error', '') or 'embedding model is not BGE-M3 ONNX'}"))
    from . import synonyms
    for k in kbs:
        if not s.get("search.synonyms", True):
            rows.append((None, f"KB '{k.name}' synonyms", "off ([search] synonyms)"))
            continue
        syn = synonyms.load(s, k.repo_path)
        rows.append((False if syn.error else True, f"KB '{k.name}' synonyms", syn.summary()))
    return rows
