"""Pilot measurement: does each knowledge layer find the right material, do answers built on it
hold up, can the AI reviewer be trusted, and how is the pipeline doing?

Questions file (eval/questions.yaml), one entry per question:
  - q: Who owns the payments gateway?
    type: single_fact            # single_fact | multi_hop | synthesis | numbers | change | contradiction | unanswerable
    expect_any: [sys/payments-gateway, doc-1a2b3c4d5e]   # entity, fact or source ids, or citation keys
    expect_text: ["owned by Finance IT"]                 # substrings a returned passage must contain
    reference_answer: Finance IT owns it.                # optional, for --answers grading
    answerable: true                                     # false: the KB should NOT contain an answer

Commands:
  intelkb eval eval/questions.yaml [--label X] [--configs a,b] [--answers] [--compare DIR]
  intelkb review-audit         AI reviewer vs human decisions (review/decisions.jsonl)
  intelkb stats [--days 30]    pipeline and review metrics
"""
from __future__ import annotations

import copy
import dataclasses
import datetime as dt
import json
import re
import time
from pathlib import Path
from typing import Any

import yaml

from .config import Settings
from .kb import KB
from .tracing import traced
from .prompts import as_data

# ---------------------------------------------------------------------------------------------
# configurations

APPROVED_LAYERS = ["verified", "wiki", "concept", "finding"]
ALL_CONFIGS = ["verified", "wiki", "wiki+facts", "working", "document", "cards", "fused", "fused-no-rewrite",
               "fused-no-vectors", "fused+rag", "fused+rerank", "fused-no-translate", "fused-no-synonyms",
               "fused-no-sparse"]
CONFIG_HELP = {
    "verified": "approved facts and entities only (verified, ai_verified, single_source)",
    "wiki": "topic wiki, concept and finding pages only",
    "wiki+facts": "wiki pages plus approved facts",
    "working": "AI-written working wiki only (wiki/working/, not reviewed)",
    "document": "raw source passages only (classic chunk retrieval)",
    "cards": "AI document cards only",
    "imported": "pages of imported AI-built KBs only (intelkb import-kb; unverified); not in the default list",
    "fused": "the default search agents use",
    "fused-no-rewrite": "default search without LLM query rewrites",
    "fused-no-vectors": "default search without the embedding model",
    "fused+rag": "default search plus Confluence RAG results",
    "fused+rerank": "default search re-ranked by the cross-encoder (deep search; runs when the model loads, even if [search] rerank = off)",
    "fused-no-translate": "default search without query translation",
    "fused-no-synonyms": "default search without glossary synonyms",
    "fused-no-sparse": "default search without the learned-sparse lane (runs only when that lane is on)",
}
LAYERS = {"verified": ["verified"], "wiki": ["wiki", "concept", "finding"],
          "wiki+facts": ["wiki", "concept", "finding", "verified"], "working": ["working"],
          "document": ["document"], "cards": ["card"], "imported": ["imported"]}
JUDGE_PROMPT_VERSION = "eval-judge-1"
# H1: the pilot set, about 60 questions (research 03-evaluation.md): enough to see ~30-point gaps and to find
# failure modes per type. Change it with [eval] plan; a friend comparison needs 150-250 (bench/README.md).
PILOT_PLAN = {"single_fact": 10, "multi_hop": 10, "synthesis": 8, "numbers": 8, "change": 8, "contradiction": 6,
              "unanswerable": 10}


def plan_status(qs: list[dict], plan: dict | None = None) -> dict:
    """How the question set compares with the plan: per type have / target / missing."""
    plan = {str(k): int(v) for k, v in (plan or PILOT_PLAN).items()}
    have: dict = {}
    for q in qs:
        have[q["type"]] = have.get(q["type"], 0) + 1
    types = {t: {"have": have.get(t, 0), "target": n, "missing": max(0, n - have.get(t, 0))} for t, n in plan.items()}
    for t, n in have.items():
        types.setdefault(t, {"have": n, "target": 0, "missing": 0})
    return {"questions": len(qs), "target": sum(plan.values()), "types": types,
            "missing": sum(v["missing"] for v in types.values())}
ANSWER_PROMPT_VERSION = "eval-answer-2"


class _NoVectors:
    """Index proxy with vector search switched off."""

    def __init__(self, index):
        self._i = index

    def vector(self, *a, **k):
        return []

    def __getattr__(self, name):
        return getattr(self._i, name)


def _override(s: Settings, dotted: str, value: Any) -> Settings:
    data = copy.deepcopy(s.data)
    cur = data
    *parts, last = dotted.split(".")
    for p in parts:
        cur = cur.setdefault(p, {})
    cur[last] = value
    return Settings(data, s.base_dir)


def rag_enabled(s: Settings) -> bool:
    return s.get("confluence.mode") in ("rag_mcp", "both") and "confluence_rag" in (s.get("search.sources") or [])


def configs_for(kb: KB, wanted: list[str] | None = None) -> dict[str, dict]:
    """name -> {searcher, layers, external}; unknown or unavailable configs are skipped."""
    base = kb.searcher()
    names = wanted or kb.s.get("eval.configs") or ALL_CONFIGS
    out = {}
    for n in names:
        if n in LAYERS:
            out[n] = {"searcher": base, "layers": LAYERS[n], "external": False}
        elif n == "fused":
            out[n] = {"searcher": base, "layers": None, "external": False}
        elif n == "fused-no-rewrite":
            out[n] = {"searcher": dataclasses.replace(base, settings=_override(kb.s, "search.multi_query", 0)),
                      "layers": None, "external": False}
        elif n == "fused-no-vectors":
            out[n] = {"searcher": dataclasses.replace(base, index=_NoVectors(base.index)), "layers": None,
                      "external": False}
        elif n == "fused+rag":
            if rag_enabled(kb.s):
                out[n] = {"searcher": base, "layers": None, "external": True}
        elif n == "fused+rerank":
            from . import rerank
            if rerank.get_reranker(kb.s, force=True) is not None:
                out[n] = {"searcher": dataclasses.replace(base, settings=_override(kb.s, "search.rerank", "always")),
                          "layers": None, "external": False}
        elif n == "fused-no-translate":
            out[n] = {"searcher": dataclasses.replace(base, settings=_override(kb.s, "search.translate_query", False)),
                      "layers": None, "external": False}
        elif n == "fused-no-synonyms":
            out[n] = {"searcher": dataclasses.replace(base, settings=_override(kb.s, "search.synonyms", False)),
                      "layers": None, "external": False}
        elif n == "fused-no-sparse":
            if kb.s.get("search.sparse_lane", False):
                out[n] = {"searcher": dataclasses.replace(base, settings=_override(kb.s, "search.sparse_lane", False)),
                          "layers": None, "external": False}
    return out


# ---------------------------------------------------------------------------------------------
# matching

def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", str(t or "")).strip().lower()


def result_ids(r: dict) -> set[str]:
    """Every id a result can be matched by: row id, entity id, source id, citation keys."""
    ids = {r.get("id") or "", r.get("entity_id") or ""}
    rid = r.get("id") or ""
    if rid.startswith("entity:"):
        ids.add(rid[7:])
    if rid.startswith("card:"):
        ids.add(rid[5:])
    if "@v" in rid:                      # document chunk: doc-x@v1#anchor~k
        key = rid.split("~", 1)[0]
        ids |= {key, rid.split("@", 1)[0]}
    for c in r.get("cites") or []:
        ids |= {c["key"], c["key"].split("@", 1)[0]}
    return {i for i in ids if i}


def _matches(r: dict, exp_ids: set[str], exp_text: list[str]) -> tuple[set[str], set[str]]:
    ids = result_ids(r) & exp_ids
    blob = _norm((r.get("title") or "") + " " + (r.get("text") or ""))
    texts = {t for t in exp_text if _norm(t) and _norm(t) in blob}
    return ids, texts


def score_question(results: list[dict], q: dict, k: int) -> dict:
    exp_ids = set(q.get("expect_any") or [])
    exp_text = list(q.get("expect_text") or [])
    if not exp_ids and not exp_text:
        return {"scored": False}
    rank, found_ids, found_text = None, set(), set()
    for i, r in enumerate(results[:k], 1):
        ids, texts = _matches(r, exp_ids, exp_text)
        if (ids or texts) and rank is None:
            rank = i
        found_ids |= ids
        found_text |= texts
    total = len(exp_ids) + len(exp_text)
    return {"scored": True, "rank": rank, "hit@1": bool(rank and rank <= 1), "hit@5": bool(rank and rank <= 5),
            "hit@10": bool(rank and rank <= 10), "rr": (1.0 / rank) if rank else 0.0,
            "recall": round((len(found_ids) + len(found_text)) / total, 3)}


# ---------------------------------------------------------------------------------------------
# answers (optional)

ANSWER_SYSTEM = """You answer a research question using ONLY the numbered search results given.
Rules (same as for research agents):
- End each factual sentence with the ids that support it: [f-xxxxxxxx] for facts, [doc-...@vN#anchor] for passages.
- Quote verbatim text in double quotes directly followed by its citation key.
- Do not use knowledge that is not in the results. If the results do not answer the question, say
  "The knowledge base does not contain an answer." and nothing else.
Return JSON: {"answer": "..."}"""

JUDGE_SYSTEM = """You grade an answer to a research question against a reference answer.
Score: 2 = correct and complete, 1 = partly correct or incomplete, 0 = wrong, missing, or claims
something the reference contradicts. If the reference says there is no answer in the knowledge base,
the answer is correct only if it also says so.
Return JSON: {"score": 0|1|2, "reason": "one sentence"}"""


def _context(results: list[dict]) -> str:
    out = []
    for i, r in enumerate(results, 1):
        keys = " ".join(c["key"] for c in r.get("cites") or [])
        rid = r["id"] if r["id"].startswith("f-") else ""
        out.append(f"[{i}] layer={r['layer']} status={r.get('status')} ids: {rid} {keys}\n{(r.get('text') or '')[:800]}")
    return "\n\n".join(out)


def _fake_answer(results: list[dict]) -> str:
    """Deterministic extractive answer for tests and dry runs (FakeLLM)."""
    for r in results:
        if r["id"].startswith("f-"):
            return f"{(r.get('text') or '').split('. ')[0].rstrip('.')}. [{r['id']}]"
        for c in r.get("cites") or []:
            sent = (r.get("text") or "").split(". ")[0].rstrip(".")
            return f"{sent}. [{c['key']}]"
    return "The knowledge base does not contain an answer."


def answer_and_grade(kb: KB, q: dict, results: list[dict]) -> dict:
    from .answers import CITE_RE, FACT_RE, verify_answer
    from .llm import FakeLLM

    llm = kb.shared.llm
    fake = isinstance(llm, FakeLLM)
    try:
        if fake:
            ans = _fake_answer(results)
        else:
            from . import language          # answer in the question's language (Hebrew / English)
            ql = language.detect(q["q"])
            ans = str(llm.json("eval_answer", ANSWER_SYSTEM + "\n" + language.instruction(
                               ql if ql in ("he", "en") else language.primary()),
                               f"QUESTION: {q['q']}\n\nRESULTS:\n" + as_data("search results", _context(results))).get("answer", ""))
    except Exception as e:
        return {"error": f"answer failed: {e}"}
    v = verify_answer(kb, ans)
    markers = len(FACT_RE.findall(ans)) + len(CITE_RE.findall(ans))
    unresolved = sum(1 for p in v["problems"] if p.get("problem") == "unknown fact id"
                     or ("cite" in p and "quote" not in p))
    says_none = "does not contain an answer" in ans.lower()
    out = {"answer": ans, "verify_ok": v["ok"], "problems": len(v["problems"]),
           "uncited_sentences": len(v["uncited_sentences"]), "citations": markers,
           "citation_resolution": round((markers - unresolved) / markers, 3) if markers else None,
           "says_no_answer": says_none}
    ref = q.get("reference_answer")
    if q.get("answerable") is False:
        ref = ref or "The knowledge base does not contain an answer."
    if ref:
        if fake:
            out["judge"] = {"score": 2 if (says_none == (q.get("answerable") is False)) else 0, "reason": "fake judge"}
        else:
            try:
                j = llm.json("eval_judge", JUDGE_SYSTEM,
                             f"QUESTION: {q['q']}\nREFERENCE: {ref}\nANSWER:\n" + as_data("answer to grade", ans))
                out["judge"] = {"score": int(j.get("score", 0)), "reason": str(j.get("reason", ""))[:300]}
            except Exception as e:
                from .routing import JobDeferred
                if isinstance(e, JobDeferred):     # judged by an agent (agentjobs.py): run eval again later
                    out["judge"] = {"waiting": e.job_id, "note": "judge job waiting for an agent; re-run eval"}
                else:
                    out["judge"] = {"error": str(e)}
    return out


# ---------------------------------------------------------------------------------------------
# run

def load_questions(path: Path) -> list[dict]:
    qs = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    out = []
    for i, q in enumerate(qs, 1):
        if isinstance(q, dict) and q.get("q"):
            q = dict(q)
            q.setdefault("id", f"q{i}")
            q.setdefault("type", "unanswerable" if q.get("answerable") is False else "single_fact")
            out.append(q)
    return out


def _agg(rows: list[dict]) -> dict:
    sc = [r for r in rows if r["score"].get("scored")]
    n = len(sc)
    agg = {"questions": len(rows), "scored": n,
           "mean_latency_ms": round(sum(r["latency_ms"] for r in rows) / len(rows), 1) if rows else 0}
    for m in ("hit@1", "hit@5", "hit@10"):
        hits = sum(r["score"][m] for r in sc)
        agg[m] = f"{hits}/{n}"
        agg[m + "_rate"] = round(hits / n, 3) if n else None
    agg["mrr"] = round(sum(r["score"]["rr"] for r in sc) / n, 3) if n else None
    agg["recall"] = round(sum(r["score"]["recall"] for r in sc) / n, 3) if n else None
    ans = [r["answer"] for r in rows if r.get("answer") and "error" not in r["answer"]]
    if ans:
        agg["answers_verify_ok"] = f"{sum(a['verify_ok'] for a in ans)}/{len(ans)}"
        res = [a["citation_resolution"] for a in ans if a["citation_resolution"] is not None]
        agg["citation_resolution"] = round(sum(res) / len(res), 3) if res else None
        agg["uncited_sentences"] = sum(a["uncited_sentences"] for a in ans)
        judged = [a["judge"]["score"] for a in ans if isinstance(a.get("judge"), dict) and "score" in a["judge"]]
        if judged:
            agg["correctness"] = round(sum(judged) / (2 * len(judged)), 3)
            agg["judged"] = len(judged)
    return agg


@traced("eval", lambda kb, questions_file, *a, **k: {"kb": kb.name, "questions": str(questions_file),
                                                   "label": k.get("label", "")})
def run(kb: KB, questions_file: Path, k: int | None = None, label: str = "", configs: list[str] | None = None,
        answers: bool | None = None, out_dir: Path | None = None, compare: Path | None = None) -> dict:
    s = kb.s
    kb.activate_schema()                     # answer-writing prompt follows SCHEMA.md (schema.py)
    k = int(k or s.get("eval.k", 10))
    answers = bool(s.get("eval.answers", False)) if answers is None else answers
    qs = load_questions(questions_file)
    cfgs = configs_for(kb, configs)
    per_config: dict[str, list[dict]] = {}
    for name, c in cfgs.items():
        rows = []
        for q in qs:
            t0 = time.perf_counter()
            try:
                res = c["searcher"].search(q["q"], k, layers=c["layers"], include_external=c["external"])
                results, err = res.get("results", []), None
            except Exception as e:
                results, err = [], f"{type(e).__name__}: {e}"
            ms = (time.perf_counter() - t0) * 1000
            row = {"id": q["id"], "q": q["q"], "type": q["type"], "latency_ms": round(ms, 1),
                   "score": score_question(results, q, k), "top": [[r["layer"], r["id"]] for r in results[:5]],
                   "top_layers": sorted({r["layer"] for r in results})}
            if err:
                row["error"] = err
            if answers:
                row["answer"] = answer_and_grade(kb, q, results)
            rows.append(row)
        per_config[name] = rows
    summary = {name: _agg(rows) for name, rows in per_config.items()}
    result = {"kb": kb.name, "label": label, "at": dt.datetime.now().isoformat(timespec="seconds"), "k": k,
              "questions_file": str(questions_file), "questions": len(qs),
              "plan": plan_status(qs, s.get("eval.plan", None) or None),
              "target_hit_at_10": float(s.get("eval.target_hit_at_10", 0.8)),
              "configs": {n: CONFIG_HELP.get(n, "") for n in per_config}, "summary": summary,
              "per_question": per_config, "citations_resolving": _citations(kb, per_config.get("fused", [])),
              "duplicate_entities": _dupes(kb), "answers": answers,
              "prompt_versions": {"answer": ANSWER_PROMPT_VERSION, "judge": JUDGE_PROMPT_VERSION} if answers else {},
              "settings": {"multi_query": s.get("search.multi_query"), "embeddings": s.get("embeddings.mode"),
                           "review_preset": s.get("review.preset")}}
    result["findings"] = interpret(result)
    if out_dir is None:
        base = s.resolve(s.get("eval.results_dir", "../eval/results"))
        out_dir = base / f"{dt.date.today().isoformat()}-{_slug(label or kb.name)}"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if compare:
        result["compare"] = compare_runs(load_result(compare), result)
    (out_dir / "results.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    (out_dir / "report.md").write_text(report_md(result), encoding="utf-8", newline="\n")
    result["out_dir"] = str(out_dir)
    return result


def _slug(t: str) -> str:
    return re.sub(r"[^\w\-]+", "-", t.strip().lower()).strip("-")[:40] or "run"


def _citations(kb: KB, rows: list[dict]) -> str:
    ok = total = 0
    for r in rows:
        for _, rid in r["top"]:
            if "@v" in rid:
                total += 1
                try:
                    kb.citer.describe(rid.split("~", 1)[0]); ok += 1
                except Exception:
                    pass
    return f"{ok}/{total}"


def _dupes(kb: KB) -> list[list[str]]:
    from rapidfuzz import fuzz

    ents = kb.store.all()
    out = []
    for i, a in enumerate(ents):
        for b in ents[i + 1:]:
            if a.type == b.type and fuzz.token_sort_ratio(a.name, b.name) >= kb.s.get("facts.fuzzy_review_threshold", 80):
                out.append([a.id, b.id])
    return out[:50]


# ---------------------------------------------------------------------------------------------
# interpretation, report, compare

def _hits(rows: list[dict], m: str = "hit@10") -> set[str]:
    return {r["id"] for r in rows if r["score"].get("scored") and r["score"][m]}


def interpret(result: dict) -> list[str]:
    """Short plain-language findings, written from the numbers."""
    pq, sm, out = result["per_question"], result["summary"], []
    scored = {n: s for n, s in sm.items() if s.get("scored")}
    if not scored:
        return ["No question has expect_any or expect_text, so nothing could be scored. Add expected ids or text."]
    best = max(scored, key=lambda n: (scored[n]["hit@10_rate"] or 0, scored[n]["mrr"] or 0))
    out.append(f"Best configuration: {best} (hit@10 {scored[best]['hit@10']}, MRR {scored[best]['mrr']}).")
    target = float(result.get("target_hit_at_10") or 0.8)
    if "fused" in scored:
        rate = scored["fused"]["hit@10_rate"] or 0
        out.append(f"Default search: hit@10 {scored['fused']['hit@10']} "
                   + ("meets" if rate >= target else "is below") + f" the pilot target of {target:.0%}.")
    empty = [n for n, rows in pq.items() if rows and not any(r["top"] for r in rows)]
    if empty:
        out.append(f"No results at all from: {', '.join(empty)} (layer empty or not built yet).")
    if "document" in pq:
        docs = _hits(pq["document"])
        for layer in ("wiki", "verified", "wiki+facts"):
            if layer in pq:
                miss = docs - _hits(pq[layer])
                if miss:
                    out.append(f"{layer} misses {len(miss)}/{len(docs)} questions that raw passages answer: "
                               f"a coverage gap ({', '.join(sorted(miss)[:8])}). Facts or pages are missing, not wrong.")
                elif docs:
                    out.append(f"{layer} covers every question that raw passages answer.")
        if "fused" in pq:
            fused, gained, lost = _hits(pq["fused"]), None, None
            gained, lost = fused - docs, docs - fused
            out.append(f"Fused vs raw passages: +{len(gained)} questions found, -{len(lost)} lost."
                       + (" Fusion helps." if len(gained) > len(lost) else
                          " Fusion does not beat plain passages yet." if len(gained) < len(lost) else ""))
    for a, b, what in (("fused", "fused-no-rewrite", "LLM query rewrites"), ("fused", "fused-no-vectors", "the embedding model"),
                       ("fused+rerank", "fused", "the re-ranker (deep search)"),
                       ("fused", "fused-no-translate", "query translation"),
                       ("fused", "fused-no-synonyms", "glossary synonyms"),
                       ("fused", "fused-no-sparse", "the learned-sparse lane")):
        if a in scored and b in scored:
            d = (scored[a]["mrr"] or 0) - (scored[b]["mrr"] or 0)
            if abs(d) < 0.02:
                out.append(f"{what[0].upper() + what[1:]}: no measurable effect (MRR {scored[a]['mrr']} vs {scored[b]['mrr']}).")
            else:
                out.append(f"{what[0].upper() + what[1:]}: MRR {'+' if d > 0 else ''}{d:.2f} when on.")
    for n, s in sm.items():
        if "correctness" in s:
            out.append(f"Answers from {n}: correctness {s['correctness']:.0%} ({s['judged']} judged), "
                       f"verify ok {s['answers_verify_ok']}, citation resolution {s.get('citation_resolution')}.")
    if result.get("duplicate_entities"):
        out.append(f"{len(result['duplicate_entities'])} possible duplicate entity pairs: review aliases.")
    plan = result.get("plan")
    if plan and plan["missing"]:
        short = [f"{t} {v['have']}/{v['target']}" for t, v in plan["types"].items() if v["missing"]]
        out.append(f"Question set: {plan['questions']} of about {plan['target']} planned; short of plan for "
                   f"{', '.join(short)}. Below about 8 per type, per-type results are anecdotes.")
    return out


def report_md(r: dict) -> str:
    L = [f"# Evaluation: {r['kb']}{' - ' + r['label'] if r['label'] else ''}", "",
         f"{r['at']} - {r['questions']} questions - top {r['k']} - embeddings {r['settings']['embeddings']}, "
         f"rewrites {r['settings']['multi_query']}, review preset {r['settings'].get('review_preset')}", "",
         "## What this means", ""] + [f"- {f}" for f in r["findings"]] + ["", "## By configuration", "",
         "| Config | What it searches | hit@1 | hit@5 | hit@10 | MRR | recall | ms |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n, s in r["summary"].items():
        L.append(f"| {n} | {r['configs'].get(n, '')} | {s['hit@1']} | {s['hit@5']} | {s['hit@10']} | {s['mrr']} | "
                 f"{s['recall']} | {s['mean_latency_ms']} |")
    ans = {n: s for n, s in r["summary"].items() if "answers_verify_ok" in s}
    if ans:
        L += ["", "## Answers built from each configuration", "",
              "| Config | correctness | verify ok | citation resolution | uncited sentences |", "| --- | --- | --- | --- | --- |"]
        for n, s in ans.items():
            L.append(f"| {n} | {s.get('correctness', '')} | {s['answers_verify_ok']} | {s.get('citation_resolution')} | "
                     f"{s['uncited_sentences']} |")
    names = list(r["per_question"])
    if names:
        L += ["", "## By question (rank of first correct hit; - = not found in top k)", "",
              "| Question | Type | " + " | ".join(names) + " |", "|" + " --- |" * (len(names) + 2)]
        for i, q in enumerate(r["per_question"][names[0]]):
            cells = []
            for n in names:
                sc = r["per_question"][n][i]["score"]
                cells.append("n/a" if not sc.get("scored") else str(sc["rank"] or "-"))
            L.append(f"| {q['id']}: {q['q'][:70].replace('|', '/')} | {q['type']} | " + " | ".join(cells) + " |")
    if r.get("plan"):
        L += ["", "## Question set vs plan", "", "| Type | have | planned |", "| --- | --- | --- |"]
        L += [f"| {t} | {v['have']} | {v['target']} |" for t, v in r["plan"]["types"].items()]
    L += ["", f"Citations in default results resolving: {r['citations_resolving']}. "
              f"Possible duplicate entities: {len(r['duplicate_entities'])}."]
    if r.get("compare"):
        L += ["", "## Compared with " + r["compare"]["baseline"], ""] + compare_md(r["compare"])
    return "\n".join(L) + "\n"


def load_result(path: Path) -> dict:
    p = Path(path)
    p = p / "results.json" if p.is_dir() else p
    return json.loads(p.read_text(encoding="utf-8"))


def compare_runs(base: dict, new: dict) -> dict:
    out = {"baseline": f"{base.get('label') or base.get('at')}", "configs": {}, "questions": {}}
    for n in new["summary"]:
        if n not in base["summary"]:
            continue
        a, b = base["summary"][n], new["summary"][n]
        out["configs"][n] = {m: {"before": a.get(m), "after": b.get(m)}
                             for m in ("hit@1", "hit@5", "hit@10", "mrr", "recall", "mean_latency_ms", "correctness")
                             if m in a or m in b}
        before, after = _hits(base["per_question"].get(n, [])), _hits(new["per_question"].get(n, []))
        out["questions"][n] = {"newly_found": sorted(after - before), "lost": sorted(before - after)}
        out.setdefault("significance", {})[n] = paired_significance(base["per_question"].get(n, []),
                                                                   new["per_question"].get(n, []))
    return out


# ---- paired significance for --compare (stats.py; same questions in both runs, paired per question)
def paired_significance(before_rows: list[dict], after_rows: list[dict]) -> dict:
    """Is the change between two runs more than chance? Exact McNemar on hit@10 and a paired bootstrap on
    reciprocal rank, over the questions scored in both runs."""
    from . import stats
    a = {r["id"]: r["score"] for r in before_rows if r.get("score", {}).get("scored")}
    b = {r["id"]: r["score"] for r in after_rows if r.get("score", {}).get("scored")}
    ids = sorted(set(a) & set(b))
    if not ids:
        return {"n": 0}
    mc = stats.mcnemar_exact([b[i]["hit@10"] for i in ids], [a[i]["hit@10"] for i in ids])
    bs = stats.paired_bootstrap([b[i]["rr"] for i in ids], [a[i]["rr"] for i in ids])
    ci = bs.get("ci95")
    return {"n": len(ids), "hit10_gained": mc["a_only"], "hit10_lost": mc["b_only"], "hit10_p": round(mc["p"], 4),
            "mrr_diff": round(bs["diff"], 3) if bs.get("diff") is not None else None,
            "mrr_ci95": [round(ci[0], 3), round(ci[1], 3)] if ci else None,
            "verdict": ("change is unlikely to be chance (p<0.05)" if mc["p"] < 0.05 or (ci and (ci[0] > 0 or ci[1] < 0))
                        else "change may be chance: more questions needed")}


def compare_md(c: dict) -> list[str]:
    L = ["| Config | hit@10 before | after | MRR before | after | newly found | lost |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for n, m in c["configs"].items():
        q = c["questions"][n]
        L.append(f"| {n} | {m['hit@10']['before']} | {m['hit@10']['after']} | {m['mrr']['before']} | {m['mrr']['after']} | "
                 f"{', '.join(q['newly_found']) or '-'} | {', '.join(q['lost']) or '-'} |")
    for n, sig in (c.get("significance") or {}).items():
        if sig.get("n"):
            L.append(f"\n{n}: hit@10 +{sig['hit10_gained']}/-{sig['hit10_lost']} questions (McNemar p={sig['hit10_p']}), "
                     f"MRR change {sig['mrr_diff']} (95% {sig['mrr_ci95']}): {sig['verdict']}.")
    return L


# ---------------------------------------------------------------------------------------------
# AI review agreement

_APPROVE = {"approve", "approved", "accept", "accepted", "merge", "merged", "ok", "yes"}
_REJECT = {"reject", "rejected", "decline", "declined", "close", "closed", "no"}


def _verdict(d: str) -> str:
    d = str(d or "").strip().lower()
    return "approve" if d in _APPROVE else "reject" if d in _REJECT else d or "unknown"


def _actor(by: str) -> str:
    by = str(by or "")
    return "ai" if by.startswith("ai:") else "human" if by.startswith("human:") else "auto" if by == "auto" else "other"


def read_decisions(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and d.get("id"):
            out.append(d)
    return out


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Cohen's kappa for two raters over approve/reject."""
    n = len(pairs)
    if not n:
        return None
    labels = ("approve", "reject")
    po = sum(a == b for a, b in pairs) / n
    pe = sum((sum(a == l for a, _ in pairs) / n) * (sum(b == l for _, b in pairs) / n) for l in labels)
    if pe >= 1:
        return 1.0 if po == 1 else 0.0
    return round((po - pe) / (1 - pe), 3)


BUCKETS = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]


# --- E3: chance-corrected agreement that does not mislead when most items are approvals, and an
# upper bound on the false-approval share (what 0 errors in n audits still allows)
def scott_pi(pairs: list[tuple[str, str]]) -> float | None:
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    pe = sum(((sum(a == l for a, _ in pairs) + sum(b == l for _, b in pairs)) / (2 * n)) ** 2
             for l in ("approve", "reject"))
    if pe >= 1:
        return 1.0 if po == 1 else 0.0
    return round((po - pe) / (1 - pe), 3)


def gwet_ac1(pairs: list[tuple[str, str]]) -> float | None:
    """Gwet's AC1 for two raters, two categories: stable when one category dominates."""
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    pi_a = (sum(a == "approve" for a, _ in pairs) + sum(b == "approve" for _, b in pairs)) / (2 * n)
    pe = 2 * pi_a * (1 - pi_a)
    if pe >= 1:
        return 1.0 if po == 1 else 0.0
    return round((po - pe) / (1 - pe), 3)


def _log_binom_cdf(x: int, n: int, p: float) -> float:
    import math
    if p <= 0:
        return 0.0
    if p >= 1:
        return 0.0 if x >= n else float("-inf")
    terms = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p)
             + (n - i) * math.log1p(-p) for i in range(0, x + 1)]
    m = max(terms)
    return m + math.log(sum(math.exp(v - m) for v in terms))


def upper_bound(x: int, n: int, conf: float = 0.95) -> float | None:
    """One-sided exact (Clopper-Pearson) upper bound of a share seen x times in n."""
    import math
    if n <= 0:
        return None
    if x >= n:
        return 1.0
    lo, hi, target = x / n, 1.0, math.log(1 - conf)
    for _ in range(60):
        mid = (lo + hi) / 2
        if _log_binom_cdf(x, n, mid) > target:
            lo = mid
        else:
            hi = mid
    return round(hi, 4)


def leave_shadow_rule(s: Settings) -> dict:
    return {"metric": str(s.get("eval.leave_shadow_metric", "ac1")),
            "min_agreement": float(s.get("eval.leave_shadow_min_agreement", 0.8)),
            "min_rejected": int(s.get("eval.leave_shadow_min_rejected", 300)),
            "max_false_approve": float(s.get("eval.ai_keep_max_false_approve", 0.02)),
            "periods": int(s.get("eval.leave_shadow_periods", 2)),
            "period_days": int(s.get("eval.leave_shadow_period_days", 14)),
            "min_pairs_per_period": int(s.get("eval.ai_min_audits", 50))}


def _periods(pairs: list[dict], rule: dict, today: dt.date | None = None) -> list[dict]:
    today = today or dt.date.today()
    out = []
    for i in range(rule["periods"]):
        end = today - dt.timedelta(days=i * rule["period_days"])
        start = end - dt.timedelta(days=rule["period_days"])
        b = [p for p in pairs if p.get("at") and start < dt.date.fromisoformat(str(p["at"])[:10]) <= end]
        pr = [(p["ai"], p["human"]) for p in b]
        out.append({"from": start.isoformat(), "to": end.isoformat(), "pairs": len(b),
                    "pi": scott_pi(pr), "ac1": gwet_ac1(pr)})
    return out


def leave_shadow(pairs: list[dict], rule: dict, today: dt.date | None = None) -> dict:
    """E3: a kind may leave shadow mode only when (1) agreement (AC1 or Scott's pi) reached the
    minimum in each of the last N periods, each with enough decisions, and (2) over all shadow
    data at least min_rejected items were rejected by people and the 95% upper bound of the share
    of them the AI approved is at most max_false_approve."""
    per = _periods(pairs, rule, today)
    rej = [p for p in pairs if p["human"] == "reject"]
    fa = sum(p["ai"] == "approve" for p in rej)
    ub = upper_bound(fa, len(rej))
    why = []
    for x in per:
        val = x[rule["metric"]]
        if x["pairs"] < rule["min_pairs_per_period"]:
            why.append(f"period to {x['to']}: {x['pairs']}/{rule['min_pairs_per_period']} decisions")
        elif val is None or val < rule["min_agreement"]:
            why.append(f"period to {x['to']}: {rule['metric']} {val} < {rule['min_agreement']}")
    if len(rej) < rule["min_rejected"]:
        why.append(f"items people rejected {len(rej)}/{rule['min_rejected']}")
    elif ub is None or ub > rule["max_false_approve"]:
        why.append(f"false approvals {fa}/{len(rej)}, upper bound {ub:.1%} > {rule['max_false_approve']:.1%}")
    return {"ok": not why, "periods": per, "rejected_by_people": len(rej), "ai_approved_of_rejected": fa,
            "false_approve_upper": ub, "why_not": why}


def review_audit(kb: KB, path: Path | None = None) -> dict:
    s = kb.s
    path = Path(path) if path else kb.repo_path / "review" / "decisions.jsonl"
    rows = read_decisions(path)
    th = {"min_agreement": float(s.get("eval.ai_keep_min_agreement", 0.95)),
          "max_false_approve": float(s.get("eval.ai_keep_max_false_approve", 0.02)),
          "min_audits": int(s.get("eval.ai_min_audits", 50))}
    out = {"file": str(path), "decisions": len(rows), "thresholds": th, "kinds": {}}
    try:
        from . import review
        out["fallback"] = review._read_json(review.fallback_path(kb), {}) or {}
    except Exception:                                  # noqa: BLE001
        out["fallback"] = {}
    if not rows:
        out["note"] = "No review decisions yet." if path.exists() else "No decisions file yet (review/decisions.jsonl)."
        return out
    by_id: dict[str, dict] = {}
    for d in sorted(rows, key=lambda d: str(d.get("at") or "")):
        e = by_id.setdefault(str(d["id"]), {"kind": d.get("kind") or "unknown", "item": d.get("item")})
        a = _actor(d.get("by"))
        e[a] = d                       # latest per actor wins
        e.setdefault("all", []).append(d)
    kinds: dict[str, dict] = {}
    for iid, e in by_id.items():
        k = kinds.setdefault(e["kind"], {"items": 0, "ai": 0, "human": 0, "auto": 0, "escalated": 0, "pairs": [],
                                         "shadow": 0})
        k["items"] += 1
        if "ai" in e and e["ai"].get("shadow"):       # shadow mode: the AI only advised, a person decided
            k["shadow"] += 1
        for a in ("ai", "human", "auto"):
            k[a] += a in e
        if "ai" in e and _verdict(e["ai"].get("decision")) == "escalate":
            k["escalated"] += 1
        if "ai" in e and "human" in e:
            av, hv = _verdict(e["ai"].get("decision")), _verdict(e["human"].get("decision"))
            if av in ("approve", "reject") and hv in ("approve", "reject"):
                k["pairs"].append({"id": iid, "ai": av, "human": hv, "conf": e["ai"].get("confidence"),
                                   "score": e["ai"].get("score", e["ai"].get("confidence")),
                                   "item": e.get("item"), "reasons": e["ai"].get("reasons"),
                                   "human_by": e["human"].get("by"), "at": e["human"].get("at"),
                                   "shadow": bool(e["ai"].get("shadow")),
                                   "first_call": e["human"].get("first_call")})
        # E5: double review - two different people decided the same item
        hum = {}
        for d in e.get("all", []):
            if _actor(d.get("by")) == "human" and _verdict(d.get("decision")) in ("approve", "reject"):
                hum[d["by"]] = _verdict(d.get("decision"))
        if len(hum) >= 2:
            a, b = list(hum.values())[:2]
            k.setdefault("human_pairs", []).append((a, b))
    rule = leave_shadow_rule(s)
    out["leave_shadow_rule"] = rule
    for kind, k in sorted(kinds.items()):
        pairs = k.pop("pairs")
        hp = k.pop("human_pairs", [])
        n = len(pairs)
        agree = sum(p["ai"] == p["human"] for p in pairs)
        ai_app = [p for p in pairs if p["ai"] == "approve"]
        fa = [p for p in ai_app if p["human"] == "reject"]
        calib = []
        for lo, hi in BUCKETS:
            b = [p for p in pairs if isinstance(p["conf"], (int, float)) and lo <= p["conf"] < hi]
            if b:
                calib.append({"confidence": f"{lo:.1f}-{min(hi, 1.0):.1f}", "n": len(b),
                              "agreement": round(sum(p["ai"] == p["human"] for p in b) / len(b), 3)})
        k.update({"audited_pairs": n, "agreement": round(agree / n, 3) if n else None,
                  "kappa": kappa([(p["ai"], p["human"]) for p in pairs]),
                  "false_approve_rate": round(len(fa) / len(ai_app), 3) if ai_app else None,
                  "false_approve_examples": [{"id": p["id"], "item": p["item"], "ai_reasons": p["reasons"],
                                              "confidence": p["conf"], "human": p["human_by"]} for p in fa[:5]],
                  "false_reject": sum(p["ai"] == "reject" and p["human"] == "approve" for p in pairs),
                  "calibration": calib,
                  "pi": scott_pi([(p["ai"], p["human"]) for p in pairs]),
                  "ac1": gwet_ac1([(p["ai"], p["human"]) for p in pairs]),
                  "double_reviewed": len(hp),
                  "people_agree": round(sum(a == b for a, b in hp) / len(hp), 3) if hp else None,
                  # E5: decided first, then saw the AI: how often a person changed their call to the AI's
                  "changed_after_ai": sum(1 for p in pairs if p.get("first_call")
                                          and _verdict(p["first_call"]) != p["human"]),
                  })
        if kind in _name_kinds():                     # name pairs: wrong merges are the costly error
            from . import name_review
            k["names"] = name_review.name_stats(pairs, name_review.wrong_merge_weight(s))
        if k.get("shadow"):
            k["leave_shadow"] = leave_shadow([p for p in pairs if p["shadow"]], rule)
        cut = (dt.date.today() - dt.timedelta(days=rule["period_days"])).isoformat()
        rec = [p for p in pairs if not p["shadow"] and str(p.get("at") or "")[:10] > cut]
        rec_app = [p for p in rec if p["ai"] == "approve"]
        k["recent_audits"] = {"pairs": len(rec), "ac1": gwet_ac1([(p["ai"], p["human"]) for p in rec]),
                              "false_approve_rate": round(sum(p["human"] == "reject" for p in rec_app)
                                                          / len(rec_app), 3) if rec_app else None}
        k["recommendation"] = _recommend(kind, k, th, calib)
        out["kinds"][kind] = k
    return out


def _name_kinds() -> tuple:
    from .name_review import NAME_KINDS
    return NAME_KINDS


def _recommend(kind: str, k: dict, th: dict, calib: list[dict]) -> str:
    n = k["audited_pairs"]
    if kind == "ontology":
        return "keep human: ontology changes should always be decided by a person"
    if k.get("shadow") and kind != "meaning":       # shadow mode: is it safe to let the AI decide? (E3)
        ls = k.get("leave_shadow") or {}
        if n < th["min_audits"]:
            return f"keep shadow: need more decisions by people ({n}/{th['min_audits']}) before switching to ai"
        if ls.get("ok") and kind in _name_kinds():
            return (f"the AI may merge this kind of name pair: audit passed ({ls['rejected_by_people']} pairs "
                    f"people kept apart, wrong merges at most {ls['false_approve_upper']:.1%}); with [names] "
                    f"ai_merge = \"earned\" it starts after the next nightly run (data/<kb>/names_earned.json)")
        if ls.get("ok"):
            return (f"switch this kind from shadow to ai: {ls['periods'][0]['ac1']} AC1 in each period, "
                    f"false approvals at most {ls['false_approve_upper']:.1%} over {ls['rejected_by_people']} "
                    f"items people rejected (set [review.kinds] {kind} = \"ai\")")
        return "keep shadow (people decide): " + "; ".join(ls.get("why_not", [])[:3])
    if n < th["min_audits"]:
        return f"need more audits ({n}/{th['min_audits']}) before deciding; raise audit_rate for this kind"
    ok = (k["agreement"] or 0) >= th["min_agreement"] and (k["false_approve_rate"] or 0) <= th["max_false_approve"]
    if ok:
        return (f"keep ai: agreement {k['agreement']:.0%} over {n} audits, false approvals "
                f"{(k['false_approve_rate'] or 0):.1%}")
    good = [c for c in calib if c["n"] >= 10 and c["agreement"] >= th["min_agreement"]]
    if good:
        lo = min(float(c["confidence"].split("-")[0]) for c in good)
        if all(c["agreement"] >= th["min_agreement"] for c in calib if float(c["confidence"].split("-")[0]) >= lo):
            return (f"raise ai_min_confidence to {lo:.1f}: above it the AI agrees with people often enough; "
                    f"below it send to a person")
    return (f"switch to human: agreement {(k['agreement'] or 0):.0%}, false approvals "
            f"{(k['false_approve_rate'] or 0):.1%} (limits {th['min_agreement']:.0%} / {th['max_false_approve']:.0%})")


def review_audit_md(a: dict) -> str:
    L = ["# AI review audit", "", f"{a['decisions']} decisions in {a['file']}.", ""]
    if a.get("note"):
        return "\n".join(L + [a["note"]]) + "\n"
    L += ["| Kind | items | AI | human | escalated | audited | agreement | AC1 | pi | false approve | "
          "people agree | recommendation |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for kind, k in a["kinds"].items():
        L.append(f"| {kind} | {k['items']} | {k['ai']} | {k['human']} | {k['escalated']} | {k['audited_pairs']} | "
                 f"{k['agreement']} | {k['ac1']} | {k['pi']} | {k['false_approve_rate']} | "
                 f"{k['people_agree'] if k['people_agree'] is not None else '-'} | {k['recommendation']} |")
    nk = [(kind, k) for kind, k in a["kinds"].items() if k.get("names")]
    if nk:
        L += ["", "## Name pairs (AI merge / keep apart vs a person)", "",
              "| Kind | pairs | agreement | AC1 | wrong merges (AI merge, person apart) | of pairs kept apart | "
              "missed merges | weighted error |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for kind, k in nk:
            nm = k["names"]
            L.append(f"| {kind} | {k['audited_pairs']} | {k['agreement']} | {k['ac1']} | {nm['wrong_merges']} | "
                     f"{nm['wrong_merge_share_of_kept_apart']} | {nm['missed_merges']} | {nm['weighted_error']} "
                     f"(wrong merge x{nm['wrong_merge_weight']:g}) |")
    fb = a.get("fallback") or {}
    if fb:
        L += ["", "Kinds switched back to shadow by the audit: "
              + "; ".join(f"{kk} ({v.get('why', '')})" for kk, v in fb.items())]
    return "\n".join(L) + "\n"


# --- E2: score threshold from shadow data ("trust or escalate") ---------------------------------
def calibrate(kb: KB, path: Path | None = None, write: bool = True) -> dict:
    """Per kind, the lowest score at which the AI's approvals are safe: among items the AI approved
    with a score at or above it, the 95% upper bound of the share people rejected is at most
    [eval] ai_keep_max_false_approve, over at least [review] calibrate_min_items items. Written to
    data/<kb>/review_calibration.json; [review] min_score = "auto" uses it."""
    from . import review
    s = kb.s
    a = review_audit(kb, path)
    limit = float(s.get("eval.ai_keep_max_false_approve", 0.02))
    min_n = int(s.get("review.calibrate_min_items", 100))
    rows = read_decisions(Path(path) if path else kb.repo_path / "review" / "decisions.jsonl")
    by_id: dict[str, dict] = {}
    for d in sorted(rows, key=lambda d: str(d.get("at") or "")):
        by_id.setdefault(str(d["id"]), {})[_actor(d.get("by"))] = d
    out: dict = {"at": dt.datetime.now().isoformat(timespec="seconds"), "limit": limit, "min_items": min_n,
                 "kinds": {}}
    for kind in a.get("kinds", {}):
        pts = []
        for e in by_id.values():
            ai, hu = e.get("ai"), e.get("human")
            if not ai or not hu or (ai.get("kind") or "unknown") != kind:
                continue
            sc = ai.get("score", ai.get("confidence"))
            if _verdict(ai.get("decision")) == "approve" and isinstance(sc, (int, float)) \
                    and _verdict(hu.get("decision")) in ("approve", "reject"):
                pts.append((float(sc), _verdict(hu.get("decision")) == "reject"))
        best = None
        for t in sorted({p[0] for p in pts}):
            sel = [bad for sc, bad in pts if sc >= t]
            if len(sel) < min_n:
                break
            ub = upper_bound(sum(sel), len(sel))
            if ub is not None and ub <= limit:
                best = {"threshold": round(t, 3), "items": len(sel), "false_approvals": sum(sel),
                        "upper_bound": ub, "automated_share": round(len(sel) / len(pts), 3)}
                break
        out["kinds"][kind] = best or {"threshold": None, "items": len(pts),
                                      "note": f"not enough safe data (need {min_n} AI approvals a person also decided)"}
    if write:
        review._write_json(review.calibration_path(kb), out)
    return out


def update_fallback(kb: KB, path: Path | None = None) -> dict:
    """E3: automatic fallback. A kind set to "ai" whose audits in the last period fall below the
    agreement minimum, or whose false approvals exceed the limit, goes back to shadow
    (data/<kb>/review_fallback.json) until the leave-shadow rule passes again."""
    from . import review
    s = kb.s
    if not s.get("review.auto_fallback", True):
        return {}
    a = review_audit(kb, path)
    rule = leave_shadow_rule(s)
    fb = dict(review._read_json(review.fallback_path(kb), {}) or {})
    for kind, k in a.get("kinds", {}).items():
        if review.mode(s, kind) not in ("ai",) and kind not in fb:
            continue
        ls = k.get("leave_shadow")
        if kind in fb:
            if ls and ls.get("ok"):
                fb.pop(kind)                     # proven again in shadow: back to "ai"
            continue
        ra = k.get("recent_audits") or {}
        n = ra.get("pairs") or 0
        ac1 = ra.get("ac1")
        far = ra.get("false_approve_rate") or 0
        if n >= int(s.get("review.fallback_min_audits", 20)) and (
                (ac1 is not None and ac1 < rule["min_agreement"]) or far > rule["max_false_approve"]):
            fb[kind] = {"since": dt.date.today().isoformat(),
                        "why": f"audits: AC1 {ac1}, false approvals {far:.1%} over {n}"}
    review._write_json(review.fallback_path(kb), fb)
    review.FALLBACK.set(fb)
    return fb


# ---------------------------------------------------------------------------------------------
# pipeline and review stats

def _data_dir(kb: KB) -> Path:
    return kb.s.kb_index(kb.name).parent


def _read_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def stats(kb: KB, days: int = 30) -> dict:
    since = dt.datetime.now() - dt.timedelta(days=days)
    runs_dir = kb.s.kb_index(kb.name) / "runs"
    runs = []
    for p in sorted(runs_dir.glob("*.json")) if runs_dir.exists() else []:
        r = _read_json(p, None)
        if not isinstance(r, dict):
            continue
        try:
            if dt.datetime.fromisoformat(r.get("started", "")) < since:
                continue
        except ValueError:
            pass
        runs.append(r)
    docs = sum(len(r.get("ingested") or []) for r in runs)
    hours = 0.0
    for r in runs:
        try:
            hours += (dt.datetime.fromisoformat(r["finished"]) - dt.datetime.fromisoformat(r["started"])).total_seconds() / 3600
        except Exception:
            pass
    cands = sum(int(r.get("candidates") or 0) for r in runs)
    rej = sum(int(r.get("rejected_quotes") or 0) for r in runs)
    calls = sum(int(r.get("llm_calls") or 0) for r in runs)
    out: dict[str, Any] = {"kb": kb.name, "days": days, "runs": len(runs), "documents_ingested": docs,
                           "documents_per_hour": round(docs / hours, 1) if hours else None,
                           "llm_calls_per_document": round(calls / docs, 1) if docs else None,
                           "candidate_facts_per_document": round(cands / docs, 1) if docs else None,
                           "quotes_failing_verification": f"{rej}/{cands + rej}" + (f" ({rej / (cands + rej):.0%})" if cands + rej else ""),
                           "failed_documents": sum(len(r.get("failed") or []) for r in runs),
                           "disputes_found": sum(len(r.get("disputes") or []) for r in runs),
                           "merge_requests_opened": sum(len(r.get("merge_requests") or []) for r in runs),
                           "auto_merged": sum(len(r.get("auto_merged") or []) for r in runs)}
    if not runs:
        out["note"] = "No run records yet (written by each nightly run to <index>/runs/)."
    # current state of the verified layer
    statuses: dict[str, int] = {}
    ents = kb.store.all()
    for e in ents:
        for f in e.facts:
            statuses[f.get("status", "?")] = statuses.get(f.get("status", "?"), 0) + 1
    out["entities"] = len(ents)
    out["facts_by_status"] = statuses
    out["possible_duplicate_entities"] = len(_dupes(kb))
    # review backlog: items routed to a person with no human decision yet
    dec = read_decisions(kb.repo_path / "review" / "decisions.jsonl")
    open_items: dict[str, dict] = {}
    for d in sorted(dec, key=lambda d: str(d.get("at") or "")):
        a, v = _actor(d.get("by")), _verdict(d.get("decision"))
        iid = str(d["id"])
        if a == "human":
            open_items.pop(iid, None)
        elif v == "escalate" or d.get("audit") or (a == "auto" and v == "human"):
            open_items.setdefault(iid, d)
    # facts waiting for a person (review.remember_pending): authoritative for fact routing,
    # including items sent to a person without any AI decision (kind mode "human")
    pend = _read_json(_data_dir(kb) / "review_pending.json", {})
    if isinstance(pend, dict):
        for fid, it in pend.items():
            if isinstance(it, dict):
                open_items.setdefault(str(fid), {"kind": it.get("kind"), "at": it.get("since")})
    now = dt.datetime.now()
    ages = []
    for d in open_items.values():
        try:
            ages.append((now - dt.datetime.fromisoformat(str(d.get("at"))[:19])).days)
        except ValueError:
            pass
    by_kind: dict[str, int] = {}
    for d in open_items.values():
        by_kind[d.get("kind") or "unknown"] = by_kind.get(d.get("kind") or "unknown", 0) + 1
    out["review_backlog"] = {"open": len(open_items), "by_kind": by_kind, "oldest_days": max(ages) if ages else None}
    usage = _read_json(_data_dir(kb) / "usage.json", {})
    if isinstance(usage, dict) and usage:
        cnt = {}
        for fid, v in usage.items():
            cnt[fid] = v if isinstance(v, (int, float)) else (v.get("count", 0) if isinstance(v, dict) else 0)
        top = sorted(cnt.items(), key=lambda x: -x[1])[:10]
        unreviewed = []
        for fid, c in sorted(cnt.items(), key=lambda x: -x[1]):
            hit = kb.store.find_fact(fid)
            if hit and hit[1].get("status") not in ("verified",):
                unreviewed.append({"fact": fid, "uses": c, "status": hit[1].get("status")})
            if len(unreviewed) >= 10:
                break
        out["usage"] = {"facts_used": len(cnt), "total_uses": sum(cnt.values()), "top": top,
                        "most_used_not_human_verified": unreviewed}
    from .gaps import gaps_path
    gp = gaps_path(kb)                       # gaps.py: {at, query, agent, top_layers, document_hits}
    if gp.exists():
        gaps = []
        for line in gp.read_text(encoding="utf-8").splitlines():
            try:
                g = json.loads(line)
            except Exception:
                continue
            try:
                if dt.datetime.fromisoformat(str(g.get("at"))[:19]) < since:
                    continue
            except ValueError:
                pass
            gaps.append(g)
        qn = {}
        for g in gaps:
            key = _norm(g.get("query"))
            qn[key] = qn.get(key, 0) + 1
        out["gaps"] = {"searches_without_approved_hit": len(gaps), "distinct_queries": len(qn),
                       "facts_missing": sum(1 for g in gaps if g.get("document_hits")),   # documents mention it
                       "not_covered": sum(1 for g in gaps if not g.get("document_hits")),  # no source has it
                       "top": sorted(qn.items(), key=lambda x: -x[1])[:10]}
    return out
