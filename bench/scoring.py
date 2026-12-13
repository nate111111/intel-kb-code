"""Scores every answer independently of what the system claims about itself.

Per answer:
  correctness     judge vs reference_answer + key_facts (0-2 per key fact -> 0..1); numeric match for numeric
  abstention      unanswerable + "don't know" = correct; unanswerable + an answer = hallucination
  temporal        change_over_time / contradiction handling, 0..1
  grounding       each cited quote looked up in the shared corpus text: exact | fuzzy (>= threshold) |
                  elsewhere (exists, but in another file than cited) | missing
  faithfulness    the answer split into claims; a claim counts as supported only if the cited material
                  supports it. faithfulness = supported / claims; uncited_rate = 1 - faithfulness
  citation precision / recall, retrieval hit@k and MRR when a system returns what it retrieved
"""
from __future__ import annotations

import random
import re

from rapidfuzz import fuzz

from . import stats, util

APPROX_WINDOW = 700


def _locate(corpus, path: str, quote_n: str, threshold: float) -> tuple[str, int]:
    """('exact'|'fuzzy'|'', position) of a normalised quote in one file."""
    text = corpus.norm_text(path)
    i = text.find(quote_n)
    if i != -1:
        return "exact", i
    if len(quote_n) < 12 or not text:
        return "", -1
    al = fuzz.partial_ratio_alignment(quote_n, text, score_cutoff=threshold)
    if al is not None and al.score >= threshold:
        return "fuzzy", al.dest_start
    return "", -1


def ground_citation(c: dict, corpus, threshold: float = 95.0) -> dict:
    path = corpus.resolve(c.get("file")) or corpus.resolve(c.get("url"))
    out = {"file": c.get("file"), "resolved": path, "has_quote": bool(c.get("quote")), "grounding": None,
           "found_in": None, "evidence": ""}
    q = util.norm(c.get("quote") or "")
    if not q:
        if path:
            out["grounding"] = "file_only"
        else:
            out["grounding"] = "unresolved"
        return out
    if path:
        kind, pos = _locate(corpus, path, q, threshold)
        if kind:
            t = corpus.norm_text(path)
            out.update(grounding=kind, found_in=path,
                       evidence=t[max(0, pos - APPROX_WINDOW): pos + len(q) + APPROX_WINDOW])
            return out
    for other in corpus.paths:
        if other == path:
            continue
        kind, pos = _locate(corpus, other, q, threshold)
        if kind:
            t = corpus.norm_text(other)
            out.update(grounding="elsewhere" if path else kind, found_in=other,
                       evidence=t[max(0, pos - APPROX_WINDOW): pos + len(q) + APPROX_WINDOW])
            return out
    out["grounding"] = "missing"
    return out


def _file_evidence(corpus, path: str, claim: str, n: int = 2, size: int = 1200) -> str:
    """For a citation without a quote: the parts of the cited file most similar to the claim."""
    text = corpus.text(path)
    ct = set(util.tokens(claim))
    chunks = [text[i:i + size] for i in range(0, max(len(text), 1), size - 200)]
    ranked = sorted(chunks, key=lambda ch: -len(ct & set(util.tokens(ch))))
    return "\n...\n".join(ranked[:n])


def _hit_rank(expected: list[str], files: list[str | None]) -> int | None:
    exp = set(expected)
    for i, f in enumerate(files, 1):
        if f in exp:
            return i
    return None


# ---- blinding: the judge must not see which system wrote an answer
_FINGERPRINTS = [
    (re.compile(r"^\s*\[\^[^\]]+\]:.*$", re.M), ""),                  # markdown footnote definitions
    (re.compile(r"\[\^[^\]]+\]"), "[n]"),                              # footnote marks [^1]
    (re.compile(r"\[(?:f|e|s|c|w)-[0-9a-f]{4,}[^\]]*\]", re.I), "[n]"),  # intelkb fact/entity ids [f-1a2b...]
    (re.compile(r"\[doc-[^\]]+\]", re.I), "[n]"),                        # intelkb passage keys [doc-..@v2#p3]
    (re.compile(r"【\d+(?:†[^】]*)?】"), "[n]"),                             # 【1†source】 style
    (re.compile(r"\[(?:source|src|ref)\s*:?\s*\d+\]", re.I), "[n]"),
    (re.compile(r"\[\d+(?:\s*,\s*\d+)*\]"), "[n]"),                       # [1], [1, 2]
]


def blind(answer: str, system_names: list[str] | tuple = ()) -> str:
    """The answer as the judge sees it: system names replaced, citation formats normalised to [n]."""
    out = answer or ""
    for name in sorted({n for n in system_names if n and len(n) > 2}, key=len, reverse=True):
        out = re.sub(re.escape(name), "[system]", out, flags=re.I)
    for rx, rep in _FINGERPRINTS:
        out = rx.sub(rep, out)
    return re.sub(r"(\[n\]\s*){2,}", "[n] ", out).strip()


def score_answer(q: dict, rec: dict, corpus, judge, cfg: dict | None = None) -> dict:
    cfg = cfg or {}
    k = int(cfg.get("k", 10))
    threshold = float(cfg.get("fuzzy_threshold", 95))
    max_claims = int(cfg.get("max_claims", 8))
    raw_answer = rec.get("answer") or ""
    answer = blind(raw_answer, cfg.get("system_names") or ()) if cfg.get("blind", True) else raw_answer
    s: dict = {"question_id": q["id"], "type": q["type"], "error": rec.get("error"),
               "latency_s": rec.get("latency_s"), "tokens": rec.get("tokens"), "cost": rec.get("cost")}
    abstained = judge.abstained(answer) if answer.strip() else True
    s["abstained"] = abstained
    answerable = q["type"] != "unanswerable"
    s["answerable"] = answerable

    # ---- correctness
    if not answerable:
        s["correctness"] = 1.0 if abstained else 0.0
        s["hallucinated"] = not abstained
    elif abstained:
        s["correctness"] = 0.0
        s["false_abstention"] = True
    else:
        g = judge.correctness(q, answer)
        kf = g.get("key_facts") or []
        base = (sum(x["score"] for x in kf) / (2 * len(kf))) if kf else g.get("overall", 0) / 2
        if g.get("contradicts_reference"):
            base = min(base, 0.25)
        s["judge"] = {"key_facts": [x["score"] for x in kf], "overall": g.get("overall"),
                      "contradicts_reference": bool(g.get("contradicts_reference"))}
        s["correctness"] = round(base, 4)
        s["false_abstention"] = False
        if q["type"] == "numeric" and q.get("numeric_answer") is not None:
            try:
                exp = util.numbers(str(q["numeric_answer"]))
                expected = exp[-1] if exp else float(q["numeric_answer"])
            except ValueError:
                expected = None
            ok = expected is not None and util.number_matches(answer, expected, float(q.get("tolerance", 0.01)))
            s["numeric_correct"] = ok
            s["correctness"] = 1.0 if ok else min(s["correctness"], 0.5)
        if q["type"] in ("change_over_time", "contradiction"):
            t = judge.temporal(q, answer)
            s["temporal"] = t["score"] / 2
            s.update(_change_checks(q, answer, t["score"]))

    # ---- grounding of citations
    cits = rec.get("citations") or []
    grounded = [ground_citation(c, corpus, threshold) for c in cits]
    s["citations"] = len(cits)
    with_quote = [g for g in grounded if g["has_quote"]]
    s["quotes"] = len(with_quote)
    s["quote_exact"] = sum(g["grounding"] == "exact" for g in with_quote)
    s["quote_fuzzy"] = sum(g["grounding"] == "fuzzy" for g in with_quote)
    s["quote_elsewhere"] = sum(g["grounding"] == "elsewhere" for g in with_quote)
    s["quote_missing"] = sum(g["grounding"] == "missing" for g in with_quote)
    s["quote_grounded"] = ((s["quote_exact"] + s["quote_fuzzy"]) / len(with_quote)) if with_quote else None
    s["citations_unresolved"] = sum(g["grounding"] == "unresolved" for g in grounded)

    # ---- claim-level faithfulness
    claims = [] if abstained else judge.claims(answer)[:max_claims]
    supported_by: list[set] = [set() for _ in grounded]
    n_sup = 0
    for claim in claims:
        ok = False
        for i, g in enumerate(grounded):
            ev = g["evidence"]
            if not ev and g["resolved"] and g["grounding"] in ("file_only",):
                ev = util.norm(_file_evidence(corpus, g["resolved"], claim))
            if ev and judge.supported(claim, ev):
                supported_by[i].add(claim)
                ok = True
                break
        n_sup += ok
    s["claims"] = len(claims)
    s["claims_supported"] = n_sup
    s["faithfulness"] = (n_sup / len(claims)) if claims else None
    s["no_citations"] = bool(claims) and not cits

    # ---- citation precision / recall
    useful = [bool(supported_by[i]) or g["grounding"] in ("exact", "fuzzy") for i, g in enumerate(grounded)]
    s["citation_precision"] = (sum(useful) / len(useful)) if useful else None
    exp = [p for p in (corpus.resolve(x) for x in q.get("expected_sources") or []) if p]
    cited_files = {g["resolved"] or g["found_in"] for g in grounded} - {None}
    s["citation_recall"] = (len(set(exp) & cited_files) / len(exp)) if exp and answerable else None

    # ---- retrieval
    ret_files = [corpus.resolve(r.get("file")) for r in rec.get("retrieved") or []]
    if exp and ret_files:
        rank = _hit_rank(exp, ret_files[:k])
        s["hit_at_k"] = 1.0 if rank else 0.0
        s["mrr"] = (1.0 / rank) if rank else 0.0
        s["evidence_recall_at_k"] = len(set(exp) & set(ret_files[:k])) / len(set(exp))
    s.update(_extra_checks(q, rec, answer))
    return s


# ---- H3 checks: stale answers, both sides of a contradiction, fact-layer coverage, stated confidence
def _change_checks(q: dict, answer: str, temporal_score: int) -> dict:
    a = util.norm(answer)
    if q["type"] == "change_over_time":
        cur = util.norm(q.get("current_value") or "")
        old = [util.norm(v) for v in q.get("outdated_values") or [] if v]
        if not old:
            return {}                     # nothing to call outdated: not measured for this question
        # stale = an outdated value is given and the current one is not (or the judge says it is presented as current)
        only_old = any(o in a for o in old) and not (cur and cur in a)
        return {"stale": bool(only_old or (temporal_score == 0 and any(o in a for o in old)))}
    vals = [util.norm(v) for v in q.get("conflicting_values") or [] if v]
    hit = sum(v in a for v in vals)
    return {"both_sides": 1.0 if vals and hit == len(vals) else 0.0,
            "sides_mentioned": (hit / len(vals)) if vals else None}


def _extra_checks(q: dict, rec: dict, answer: str) -> dict:
    out: dict = {}
    facts = [r.get("text") for r in rec.get("retrieved") or [] if r.get("layer") == "fact" and r.get("text")]
    if facts and q.get("key_facts"):
        fact_stems = [util.stems(f) for f in facts]
        covered = 0
        for kf in q["key_facts"]:
            ks = util.stems(kf)
            if ks and any(len(ks & fs) / len(ks) >= 0.7 for fs in fact_stems):
                covered += 1
        out["fact_layer_coverage"] = covered / len(q["key_facts"])
    conf = rec.get("confidence")
    if conf is None and isinstance(rec.get("extra"), dict):
        conf = rec["extra"].get("confidence")
    try:
        conf = float(conf) if conf is not None else None
        if conf is not None and conf > 1:
            conf = conf / 100.0
    except (TypeError, ValueError):
        conf = None
    if conf is not None:
        out["confidence"] = max(0.0, min(1.0, conf))
    return out


def cluster_of(q: dict) -> str:
    """Questions built from the same source document are not independent: resample them together."""
    return str(q.get("cluster") or (q.get("expected_sources") or [None])[0] or q["id"])


def score_run(qs: list[dict], answers: dict[str, dict[str, dict]], corpus, judge, cfg: dict | None = None,
              seed: int = 42) -> dict[str, dict[str, dict]]:
    """answers: {system: {question_id: record}}. Pairs are judged in a seeded random order with no system
    names in any prompt (blind judging). Returns {system: {question_id: score}}."""
    pairs = [(sys_name, q) for sys_name in answers for q in qs]
    random.Random(seed).shuffle(pairs)
    cfg = dict(cfg or {})
    cfg.setdefault("system_names", sorted(set(answers) | set(cfg.get("system_names") or [])))
    out: dict[str, dict[str, dict]] = {s: {} for s in answers}
    for sys_name, q in pairs:
        rec = answers[sys_name].get(q["id"]) or {"answer": "", "error": "no answer"}
        out[sys_name][q["id"]] = score_answer(q, rec, corpus, judge, cfg)
    return out


METRICS = [
    # key, label, higher_is_better, as_percent
    ("correctness", "Correctness", True, True),
    ("faithfulness", "Faithfulness (claims supported by citations)", True, True),
    ("citation_precision", "Citation precision", True, True),
    ("quote_grounded", "Quotes found in the source", True, True),
    ("citation_recall", "Citation recall (expected files cited)", True, True),
    ("abstention_ok", "Says 'don't know' when it should", True, True),
    ("hallucination", "Answers unanswerable questions anyway", False, True),
    ("false_abstention", "Says 'don't know' when the answer exists", False, True),
    ("temporal", "Handles change / conflict", True, True),
    ("numeric_correct", "Numbers right", True, True),
    ("hit_at_k", "Retrieval hit@k", True, True),
    ("mrr", "Retrieval MRR", True, False),
    ("stale", "Gives an outdated value as current", False, True),
    ("both_sides", "Gives both sides of a contradiction", True, True),
    ("evidence_recall_at_k", "All expected sources retrieved (recall@k)", True, True),
    ("fact_layer_coverage", "Key facts present in retrieved facts", True, True),
]


def aggregate(scores: dict[str, dict], seed: int = 42, clusters: dict[str, str] | None = None) -> dict:
    """Means with 95% bootstrap intervals; with `clusters` ({question_id: cluster}) the interval resamples
    whole clusters (questions from the same document are not independent)."""
    rows = list(scores.values())

    def col(key, pred=lambda r: True, conv=float):
        return [conv(r[key]) for r in rows if pred(r) and r.get(key) is not None]

    def cl(key, pred=lambda r: True):
        return [clusters.get(r["question_id"]) for r in rows if pred(r) and r.get(key) is not None] \
            if clusters else None

    agg: dict = {"n": len(rows), "errors": sum(1 for r in rows if r.get("error"))}
    series = {
        "correctness": col("correctness"),
        "faithfulness": col("faithfulness"),
        "citation_precision": col("citation_precision"),
        "quote_grounded": col("quote_grounded"),
        "citation_recall": col("citation_recall"),
        "abstention_ok": [1.0 if r["abstained"] else 0.0 for r in rows if not r["answerable"]],
        "hallucination": [1.0 if r.get("hallucinated") else 0.0 for r in rows if not r["answerable"]],
        "false_abstention": [1.0 if r.get("false_abstention") else 0.0 for r in rows if r["answerable"]],
        "temporal": col("temporal"),
        "numeric_correct": col("numeric_correct", conv=lambda v: 1.0 if v else 0.0),
        "hit_at_k": col("hit_at_k"),
        "mrr": col("mrr"),
        "stale": col("stale", conv=lambda v: 1.0 if v else 0.0),
        "both_sides": col("both_sides"),
        "evidence_recall_at_k": col("evidence_recall_at_k"),
        "fact_layer_coverage": col("fact_layer_coverage"),
    }
    cl_series = {"correctness": cl("correctness"), "faithfulness": cl("faithfulness")}
    for key, xs in series.items():
        if clusters and cl_series.get(key):
            b = stats.bootstrap_mean(xs, cl_series[key], n=1000, seed=seed)
            agg[key] = {"mean": b["mean"], "ci95": b["ci95"], "n": len(xs), "clusters": b.get("clusters")}
        else:
            agg[key] = {"mean": util.mean(xs), "ci95": util.bootstrap_ci(xs, seed=seed), "n": len(xs)}
    lat = col("latency_s")
    agg["latency_p50"] = util.percentile(lat, 0.5)
    agg["latency_p95"] = util.percentile(lat, 0.95)
    tok = col("tokens")
    agg["tokens_total"] = sum(tok) if tok else None
    cost = col("cost")
    agg["cost_total"] = sum(cost) if cost else None
    agg["no_citation_answers"] = sum(1 for r in rows if r.get("no_citations"))
    agg["latency_mean"] = util.mean(lat)
    agg["tokens_per_question"] = (sum(tok) / len(tok)) if tok else None
    conf = [(r["confidence"], r["correctness"] >= 0.67) for r in rows
            if r.get("confidence") is not None and r["answerable"] and r.get("correctness") is not None]
    if conf:
        agg["calibration"] = stats.calibration([c for c, _ in conf], [y for _, y in conf])
    agg["quotes"] = {k: sum(r.get(k, 0) for r in rows) for k in ("quotes", "quote_exact", "quote_fuzzy",
                                                                 "quote_elsewhere", "quote_missing")}
    by_type: dict = {}
    for r in rows:
        by_type.setdefault(r["type"], []).append(r["correctness"])
    agg["by_type"] = {t: {"mean": util.mean(v), "n": len(v)} for t, v in sorted(by_type.items())}
    return agg


def to_grade(correctness: float | None) -> int | None:
    """Map a 0..1 correctness score to the 0-2 scale people use in the spot check."""
    if correctness is None:
        return None
    return 0 if correctness < 0.34 else 1 if correctness < 0.67 else 2


def safe_text_free(scores: dict) -> dict:
    """Per-question scores contain no answer or question text (safe for the summary file)."""
    return {k: v for k, v in scores.items() if k not in ("evidence",)}

