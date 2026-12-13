"""Analysis of Competing Hypotheses from KB facts (research F5, docs/TRADECRAFT.md#ach).

An analyst aid, not an accuracy promise: the table shows which evidence tells the hypotheses apart,
flags weak evidence (single originator, stale, disputed, not true on the analysis date), and checks
that the probabilities add up to 100%.

Input (YAML or JSON):

  question: "Who runs the payments platform after the reorganisation?"
  as_of: 2026-06-01               # optional: judge facts as true on this date (world time)
  known_at: 2026-06-01            # optional: only what the KB held on this date (KB time)
  hypotheses:
    - {id: H1, text: "Finance IT", probability: 60}     # probability optional (yours, in %)
    - {id: H2, text: "Group IT", probability: 40}
  evidence:
    - {id: E1, fact: f-1a2b3c4d}                         # a KB fact (grades and dates come from the KB)
    - {id: E2, text: "Budget moved to Group IT", cite: "doc-...@v1#p2", weight: 0.5}
  ratings:                        # CC C N I II NA (tradecraft/ach.yaml); empty cells: N, or AI draft
    E1: {H1: C, H2: I}
    E2: {H1: I, H2: C}

Hypotheses are ranked by weighted INCONSISTENCY (least first), as in Heuer's ACH.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import yaml

from . import tradecraft

CAVEAT = ("ACH is an analyst aid. In a controlled study it did not make judgements more accurate; it helps show "
          "which evidence matters. Probabilities that add up to 100% (and averaging several analysts) did reduce error.")
RATE_SYSTEM = """You rate evidence against competing hypotheses (Analysis of Competing Hypotheses).
For each CELL, say whether the evidence is very consistent (CC), consistent (C), neutral (N), inconsistent (I),
very inconsistent (II) with the hypothesis, or not applicable (NA). Judge only from the evidence text.
Reply as JSON: {"ratings": [{"evidence": "E1", "hypothesis": "H1", "rating": "C", "reason": "..."}]}"""


def load_file(path: str | Path) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    d = json.loads(text) if str(path).lower().endswith(".json") else yaml.safe_load(text)
    if not isinstance(d, dict):
        raise ValueError(f"{path}: expected a mapping with hypotheses, evidence, ratings")
    return d


def _fact_flags(kb, f: dict, corr: dict, day: dt.date, cfg: dict, as_of: str | None, known_at: str | None) -> list[str]:
    flags = []
    if corr["independent"] < corr["min_independent"]:
        flags.append("single originator")
    if corr["circular"]:
        flags.append("circular reporting")
    st = f.get("status")
    if st == "disputed":
        flags.append("disputed")
    if st in ("needs_recheck", "superseded", "retired"):
        flags.append(st)
    rb = tradecraft.norm_date(f.get("review_by"))
    if rb and tradecraft._span(rb)[1] < day:
        flags.append(f"past review-by {rb}")
    dates = [tradecraft.norm_date(ev.get("as_of")) for ev in f.get("evidence") or []]
    dates = [d for d in dates if d]
    stale_days = int((cfg.get("ach") or {}).get("stale_days", 365) or 0)
    if dates and stale_days and (day - tradecraft._span(max(dates))[1]).days > stale_days:
        flags.append(f"stale (newest evidence {max(dates)})")
    if as_of and not tradecraft.true_on(f, as_of):
        flags.append(f"not true on {as_of}")
    if known_at and not tradecraft.known_on(f, known_at):
        flags.append(f"not in the KB on {known_at}")
    if f.get("info_type") == "assumption":
        flags.append("assumption, not information")
    return flags


def build(kb, spec: dict, use_ai: bool = False, today: dt.date | None = None) -> dict:
    """The ACH table as data: hypotheses ranked, evidence with weights, diagnosticity and flags."""
    cfg = tradecraft.load(kb.repo_path if kb is not None else None)
    ac = cfg.get("ach") or {}
    scale = ac.get("ratings") or {}
    cf = {str(k): float(v) for k, v in (ac.get("credibility_factor") or {}).items()}
    as_of, known_at = spec.get("as_of"), spec.get("known_at")
    as_of = str(as_of) if as_of else None
    known_at = str(known_at) if known_at else None
    day = today or (tradecraft._span(tradecraft.norm_date(as_of))[1] if as_of and tradecraft.norm_date(as_of)
                    else dt.date.today())
    hyps = []
    for i, h in enumerate(spec.get("hypotheses") or [], 1):
        h = h if isinstance(h, dict) else {"text": str(h)}
        hyps.append({"id": str(h.get("id") or f"H{i}"), "text": str(h.get("text") or ""),
                     "probability": h.get("probability")})
    if len(hyps) < 2:
        raise ValueError("ACH needs at least two hypotheses")
    warnings: list[str] = []
    fname, _ = tradecraft.fact_credibility_dim(cfg)
    evid = []
    for i, e in enumerate(spec.get("evidence") or [], 1):
        e = e if isinstance(e, dict) else {"text": str(e)}
        row = {"id": str(e.get("id") or f"E{i}"), "weight": float(e.get("weight", 1) or 0), "flags": []}
        fid = e.get("fact")
        cred = e.get("credibility")
        if fid:
            hit = kb.store.find_fact(str(fid)) if kb is not None else None
            if not hit:
                row.update(text=f"unknown fact {fid}", fact=str(fid))
                row["flags"].append("fact not found")
            else:
                ent, f = hit
                from .entities import fact_sentence
                corr = tradecraft.corroborate(kb.repo_path, f, kb.s, kb.registry, cfg)
                row.update(fact=str(fid), text=fact_sentence(ent, f, kb.store), status=f.get("status"),
                           independent=corr["independent"])
                row["flags"] += _fact_flags(kb, f, corr, day, cfg, as_of, known_at)
                if cred in (None, "") and fname:
                    cred = f.get(fname) if f.get(fname) not in (None, "") else tradecraft.suggest_credibility(cfg, f, corr)
                grades = {sid: tradecraft.grade_text(cfg, tradecraft.source_grading(kb.registry, sid)) or "ungraded"
                          for sid in {str(x.get("cite", "")).split("@")[0] for x in f.get("evidence", [])}}
                row["source_grades"] = grades
        else:
            row["text"] = str(e.get("text") or "")
            if e.get("cite"):
                row["cite"] = str(e["cite"])
            else:
                row["flags"].append("no KB fact or citation")
        row["credibility"] = None if cred in (None, "") else str(cred)
        row["effective_weight"] = round(row["weight"] * cf.get(str(cred), 1.0), 3) if cred not in (None, "") \
            else row["weight"]
        evid.append(row)
    if not evid:
        raise ValueError("ACH needs evidence")
    ratings = {str(k): {str(h): str(v).upper() for h, v in (vals or {}).items()}
               for k, vals in (spec.get("ratings") or {}).items()}
    by_ai: set = set()
    missing = [(e["id"], h["id"]) for e in evid for h in hyps if h["id"] not in ratings.get(e["id"], {})]
    if missing and use_ai and kb is not None:
        if not tradecraft.on(kb.s, "ach_ai"):
            warnings.append("AI drafting is off ([tradecraft] ach_ai = false); empty cells count as N")
        else:
            from . import prompts
            hl = "\n".join(f"{h['id']}: {h['text']}" for h in hyps)
            el = "\n".join(f"{e['id']}: {e['text']}" for e in evid)
            cells = "\n".join(f"CELL {a} {b}:" for a, b in missing)
            ans = kb.shared.llm.json("ach_rate", RATE_SYSTEM,
                                     prompts.as_data("hypotheses", hl) + "\n\n" + prompts.as_data("evidence", el)
                                     + "\n\n" + cells)
            for r in (ans or {}).get("ratings") or [] if isinstance(ans, dict) else []:
                a, b, v = str(r.get("evidence")), str(r.get("hypothesis")), str(r.get("rating", "")).upper()
                if (a, b) in missing and v in scale:
                    ratings.setdefault(a, {})[b] = v
                    by_ai.add((a, b))
            if by_ai:
                warnings.append(f"{len(by_ai)} cells drafted by the AI (marked *); check them")
    for a, vals in ratings.items():
        for b, v in vals.items():
            if v not in scale:
                warnings.append(f"{a}/{b}: unknown rating '{v}' (use {', '.join(scale)}); counted as N")
    for h in hyps:
        h["inconsistency"] = 0.0
        h["support"] = 0.0
    for e in evid:
        scores = []
        e["cells"] = {}
        for h in hyps:
            v = ratings.get(e["id"], {}).get(h["id"], "N")
            if v not in scale:
                v = "N"
            spec_v = scale.get(v) or {}
            e["cells"][h["id"]] = v + ("*" if (e["id"], h["id"]) in by_ai else "")
            h["inconsistency"] += e["effective_weight"] * float(spec_v.get("inconsistency") or 0)
            if spec_v.get("score") is not None:
                h["support"] += e["effective_weight"] * float(spec_v["score"])
                scores.append(float(spec_v["score"]))
        e["diagnosticity"] = round((max(scores) - min(scores)) * e["effective_weight"], 3) if len(scores) > 1 else 0.0
    for h in hyps:
        h["inconsistency"] = round(h["inconsistency"], 3)
        h["support"] = round(h["support"], 3)
    ranked = sorted(hyps, key=lambda h: (h["inconsistency"], -h["support"]))
    probs = [h.get("probability") for h in hyps]
    prob_note = None
    if any(p is not None for p in probs):
        try:
            vals = [float(p or 0) for p in probs]
        except (TypeError, ValueError):
            vals = []
            warnings.append("probabilities must be numbers (per cent)")
        if vals:
            total = sum(vals)
            tol = float(ac.get("sum_tolerance", 0.5))
            if abs(total - 100) > tol:
                if total > 0:
                    for h, v in zip(hyps, vals):
                        h["probability_normalised"] = round(v * 100 / total, 1)
                prob_note = f"your probabilities added up to {total:g}%, not 100%: normalised"
                warnings.append(prob_note)
    nondiag = [e["id"] for e in evid if e["diagnosticity"] == 0]
    top = sorted(evid, key=lambda e: -e["diagnosticity"])[: int(ac.get("top_diagnostic", 5) or 5)]
    return {"question": spec.get("question", ""), "as_of": as_of, "known_at": known_at, "hypotheses": hyps,
            "ranking": [h["id"] for h in ranked], "evidence": evid,
            "most_diagnostic": [e["id"] for e in top if e["diagnosticity"] > 0],
            "not_diagnostic": nondiag, "warnings": warnings, "caveat": CAVEAT}


def markdown(res: dict) -> str:
    hyps = res["hypotheses"]
    L = [f"# ACH: {res.get('question') or 'competing hypotheses'}", ""]
    if res.get("as_of") or res.get("known_at"):
        L += [f"As of {res.get('as_of') or '-'} (world), known at {res.get('known_at') or '-'} (KB).", ""]
    L += ["## Hypotheses (least inconsistent first)", "",
          "| Rank | Hypothesis | Inconsistency | Support | Your probability |", "| --- | --- | --- | --- | --- |"]
    byid = {h["id"]: h for h in hyps}
    for n, hid in enumerate(res["ranking"], 1):
        h = byid[hid]
        p = h.get("probability")
        if h.get("probability_normalised") is not None:
            p = f"{p} -> {h['probability_normalised']}"
        L.append(f"| {n} | {hid}: {h['text']} | {h['inconsistency']} | {h['support']} | {'' if p is None else p} |")
    L += ["", "## Matrix", "", "| Evidence | Weight | " + " | ".join(h["id"] for h in hyps) + " | Diagnostic | Flags |",
          "| --- | --- | " + " | ".join("---" for _ in hyps) + " | --- | --- |"]
    for e in res["evidence"]:
        src = f" `{e['fact']}`" if e.get("fact") else (f" ({e['cite']})" if e.get("cite") else "")
        cred = f" cred {e['credibility']}" if e.get("credibility") else ""
        L.append(f"| {e['id']}: {e['text'][:80]}{src} | {e['effective_weight']}{cred} | "
                 + " | ".join(e["cells"][h["id"]] for h in hyps)
                 + f" | {e['diagnosticity']} | {', '.join(e['flags'])} |")
    if res["most_diagnostic"]:
        L += ["", "## Most diagnostic evidence", "", "- " + ", ".join(res["most_diagnostic"])]
    if res["not_diagnostic"]:
        L += ["", f"Not diagnostic (same rating for every hypothesis): {', '.join(res['not_diagnostic'])}"]
    weak = [f"{e['id']}: {', '.join(e['flags'])}" for e in res["evidence"] if e["flags"]]
    if weak:
        L += ["", "## Weak evidence", ""] + [f"- {x}" for x in weak]
    if res["warnings"]:
        L += ["", "## Warnings", ""] + [f"- {w}" for w in res["warnings"]]
    L += ["", f"_{res['caveat']}_", ""]
    return "\n".join(L)
