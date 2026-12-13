"""Question set (system-neutral) and the answers.jsonl format every system hands back.

questions.yaml: a list of
  id               short unique id, e.g. q01
  question         as an analyst would ask it
  type             lookup | multi_hop | cross_doc_synthesis | numeric | change_over_time | contradiction | unanswerable
  reference_answer short correct answer (omit for unanswerable)
  key_facts        list of short facts a good answer must contain (graded 0-2 each)
  expected_sources manifest paths that hold the answer
  expected_quotes  optional exact passages from those files
  numeric_answer   for numeric: the number (scales like "40 million" are understood); tolerance (relative, default 0.01)
  current_value    for change_over_time: the value that is true now
  outdated_values  for change_over_time: values that used to be true
  conflicting_values for contradiction: the values the sources disagree on
  update           optional, for the update test: {file, change, reference_answer_after, key_facts_after}
  cluster          optional: questions sharing a cluster are resampled together (default: first expected source)
  written_from     optional: raw (from the source documents, the fair way) | kb (from one system's output: biased)
  heldout          optional: true puts the question in the held-out set (otherwise `bench freeze` picks it)

answers.jsonl: one JSON object per line
  {"question_id": "q01",
   "answer": "Finance IT owns the Payments Gateway [1].",
   "citations": [{"file": "reviews/arch-2026.docx", "quote": "Payments Gateway is owned by Finance IT.",
                  "locator": "section 2", "url": null}],
   "retrieved": [{"file": "reviews/arch-2026.docx", "score": 12.3}],
   "latency_s": 2.4, "tokens": 1830, "cost": 0.0, "model": "glm-5.3", "error": null}
  Only question_id and answer are required. citations[].file may be a path, a file name or a file:// URL.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from . import util

TYPES = ("lookup", "multi_hop", "cross_doc_synthesis", "numeric", "change_over_time", "contradiction",
         "unanswerable")


def load(path: str | Path) -> list[dict]:
    data = util.read_yaml(path) or []
    if isinstance(data, dict):
        data = data.get("questions") or []
    qs = []
    for i, q in enumerate(data, 1):
        q = dict(q)
        q.setdefault("id", f"q{i:02d}")
        q["id"] = str(q["id"])
        q.setdefault("type", "lookup")
        q["key_facts"] = [str(k) for k in (q.get("key_facts") or [])]
        q["expected_sources"] = [str(s) for s in (q.get("expected_sources") or [])]
        q["expected_quotes"] = [str(s) for s in (q.get("expected_quotes") or [])]
        qs.append(q)
    return qs


def validate(qs: list[dict], corpus=None, plan: str | dict | None = "comparison") -> list[str]:
    problems, seen = [], set()
    for q in qs:
        where = f"question {q['id']}"
        if q["id"] in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(q["id"])
        if not str(q.get("question") or "").strip():
            problems.append(f"{where}: no question text")
        if q["type"] not in TYPES:
            problems.append(f"{where}: unknown type '{q['type']}' (use one of {', '.join(TYPES)})")
        if q["type"] != "unanswerable" and not (q.get("reference_answer") or q["key_facts"]):
            problems.append(f"{where}: needs reference_answer or key_facts")
        if q["type"] == "numeric" and q.get("numeric_answer") is None:
            problems.append(f"{where}: numeric question without numeric_answer")
        if q["type"] == "change_over_time" and not q.get("current_value"):
            problems.append(f"{where}: change_over_time question without current_value")
        if q["type"] == "contradiction" and len(q.get("conflicting_values") or []) < 2:
            problems.append(f"{where}: contradiction question needs 2+ conflicting_values")
        if corpus is not None:
            for s in q["expected_sources"]:
                if corpus.resolve(s) is None:
                    problems.append(f"{where}: expected source '{s}' is not in the corpus manifest")
            for quote in q["expected_quotes"]:
                if not any(util.norm(quote) in corpus.norm_text(p) for p in corpus.paths):
                    problems.append(f"{where}: expected quote not found in any corpus file: {quote[:60]}")
        if str(q.get("written_from") or "raw").lower() not in ("raw", "documents", "raw_documents"):
            problems.append(f"set: {where} was written from a system's output ({q.get('written_from')}); "
                            "that favours the system: write questions from the raw documents")
    types = {q["type"] for q in qs}
    if qs and "unanswerable" not in types:
        problems.append("set: add at least one unanswerable question (tests that systems say 'I don't know')")
    problems += plan_check(qs, plan)
    return problems


# ---- H1: how many questions of each type (docs/research/03-evaluation.md)
# Pilot: about 60, enough to see 30-point gaps and find failure modes. Comparison with friends' systems:
# 150-250 with at least 25 per type, enough for a 10-15 point gap. Fewer gives anecdotes.
PILOT_PLAN = {"lookup": 10, "multi_hop": 10, "cross_doc_synthesis": 8, "numeric": 8, "change_over_time": 8,
              "contradiction": 6, "unanswerable": 10}
COMPARISON_MIN_PER_TYPE = 25
COMPARISON_RANGE = (150, 250)


def plan_check(qs: list[dict], plan: str | dict | None = "comparison", min_per_type: int | None = None) -> list[str]:
    """Warnings ('set: ...') when the question set is too small for its purpose.
    plan: 'pilot' (about 60, PILOT_PLAN mix), 'comparison' (150-250, >= 25 per type), a {type: count} dict,
    or 'none' to skip."""
    if not qs or plan in (None, "none", "off"):
        return []
    counts = {t: 0 for t in TYPES}
    for q in qs:
        counts[q["type"]] = counts.get(q["type"], 0) + 1
    out = []
    if plan == "comparison":
        need = int(min_per_type or COMPARISON_MIN_PER_TYPE)
        lo, hi = COMPARISON_RANGE
        if len(qs) < lo:
            out.append(f"set: {len(qs)} questions; a comparison needs {lo}-{hi} to see a 10-15 point gap "
                       "(30 questions only show gaps of about 30 points)")
        short = {t: c for t, c in counts.items() if c < need}
        if short:
            out.append(f"set: fewer than {need} questions of type " +
                       ", ".join(f"{t} ({c})" for t, c in short.items()) + ": per-type results are anecdotes")
        return out
    target = PILOT_PLAN if plan == "pilot" else {str(k): int(v) for k, v in dict(plan).items()}
    short = {t: (counts.get(t, 0), n) for t, n in target.items() if counts.get(t, 0) < n}
    total = sum(target.values())
    if len(qs) < total:
        out.append(f"set: {len(qs)} of about {total} planned questions")
    if short:
        out.append("set: below plan for " + ", ".join(f"{t} ({have}/{n})" for t, (have, n) in short.items()))
    return out


def type_counts(qs: list[dict]) -> dict:
    out: dict = {}
    for q in qs:
        out[q["type"]] = out.get(q["type"], 0) + 1
    return out


# ---- frozen question set with a held-out part
def lock_path(questions_file: str | Path) -> Path:
    p = Path(questions_file)
    return p.with_name(p.stem + ".lock.json")


def question_hash(q: dict) -> str:
    return util.sha(json.dumps(q, sort_keys=True, ensure_ascii=False, default=str), 16)


def freeze(questions_file: str | Path, heldout_share: float = 0.3, seed: int = 42, force: bool = False) -> dict:
    """Write <questions>.lock.json: a hash per question, the set hash, and which questions are held out.
    Held out = marked `heldout: true`, else a seeded random share per type. Tune systems on the dev part only;
    run the held-out part once, at the end. Re-freezing an existing lock needs force (and is recorded)."""
    lp = lock_path(questions_file)
    old = util.read_json(lp) if lp.exists() else None
    if old and not force:
        raise SystemExit(f"{lp} exists: the set is already frozen. Use --force to re-freeze (recorded in the lock).")
    qs = load(questions_file)
    rng = random.Random(seed)
    held = {q["id"] for q in qs if q.get("heldout") is True}
    if not held and heldout_share > 0:
        by_type: dict = {}
        for q in qs:
            if q.get("heldout") is not False:
                by_type.setdefault(q["type"], []).append(q["id"])
        for t in sorted(by_type):
            ids = sorted(by_type[t])
            k = int(round(len(ids) * heldout_share))
            held |= set(rng.sample(ids, min(k, len(ids))))
    lock = {"frozen": util.now(), "questions_file": Path(questions_file).name, "count": len(qs),
            "set_hash": util.sha("".join(question_hash(q) for q in qs), 16),
            "hashes": {q["id"]: question_hash(q) for q in qs}, "heldout": sorted(held),
            "heldout_share": heldout_share, "seed": seed,
            "refrozen": (old or {}).get("refrozen", []) + ([{"at": util.now(), "previous_set_hash": old["set_hash"]}]
                                                          if old else [])}
    util.write_json(lp, lock)
    return lock


def check_frozen(qs: list[dict], questions_file: str | Path) -> list[str]:
    """Problems when a frozen set was edited after freezing (empty list when not frozen or unchanged)."""
    lp = lock_path(questions_file)
    if not lp.exists():
        return []
    lock = util.read_json(lp)
    hashes = lock.get("hashes") or {}
    out = []
    for q in qs:
        if q["id"] not in hashes:
            out.append(f"{q['id']}: added after the set was frozen")
        elif hashes[q["id"]] != question_hash(q):
            out.append(f"{q['id']}: changed after the set was frozen")
    gone = set(hashes) - {q["id"] for q in qs}
    out += [f"{i}: removed after the set was frozen" for i in sorted(gone)]
    return out


def select(qs: list[dict], questions_file: str | Path, which: str = "all") -> list[dict]:
    """which: all | dev (not held out) | heldout. Without a lock, `heldout: true` marks the held-out part."""
    if which in (None, "", "all"):
        return qs
    lp = lock_path(questions_file)
    held = set(util.read_json(lp).get("heldout") or []) if lp.exists() else {q["id"] for q in qs if q.get("heldout") is True}
    if which == "heldout":
        return [q for q in qs if q["id"] in held]
    if which == "dev":
        return [q for q in qs if q["id"] not in held]
    raise ValueError(f"question set must be all, dev or heldout (got {which!r})")


def blank_answer(qid: str) -> dict:
    return {"question_id": qid, "answer": "", "citations": [], "retrieved": [], "latency_s": None,
            "tokens": None, "cost": None, "model": None, "error": None}


def normalize_answer(a: dict) -> dict:
    out = blank_answer(str(a.get("question_id") or a.get("id") or ""))
    out.update({k: v for k, v in a.items() if k in out or k in ("extra", "confidence")})
    out["answer"] = str(out.get("answer") or "")
    cits = []
    for c in out.get("citations") or []:
        if isinstance(c, str):
            c = {"file": c}
        cits.append({"file": c.get("file") or c.get("path") or c.get("source"), "quote": c.get("quote") or c.get("text"),
                     "locator": c.get("locator"), "url": c.get("url")})
    out["citations"] = cits
    ret = []
    for r in out.get("retrieved") or []:
        if isinstance(r, str):
            r = {"file": r}
        ret.append({"file": r.get("file") or r.get("path") or r.get("source"), "text": r.get("text"),
                    "score": r.get("score"), **({"layer": r["layer"]} if r.get("layer") else {})})
    out["retrieved"] = ret
    return out


def validate_answers(rows: list[dict], qs: list[dict], corpus=None) -> list[str]:
    problems = []
    ids = {q["id"] for q in qs}
    seen = set()
    for n, r in enumerate(rows, 1):
        qid = str(r.get("question_id") or "")
        where = f"line {n}"
        if not qid:
            problems.append(f"{where}: missing question_id")
            continue
        if qid not in ids:
            problems.append(f"{where}: question_id '{qid}' is not in the question set")
        if qid in seen:
            problems.append(f"{where}: second answer for '{qid}' (only the last one counts)")
        seen.add(qid)
        if not isinstance(r.get("answer"), str):
            problems.append(f"{where}: 'answer' must be a string")
        for c in r.get("citations") or []:
            if not isinstance(c, (dict, str)):
                problems.append(f"{where}: each citation must be an object or a file name")
            elif corpus is not None and isinstance(c, dict) and c.get("file") and corpus.resolve(c["file"]) is None:
                problems.append(f"{where}: cited file '{c['file']}' is not in the corpus manifest")
    missing = ids - seen
    if missing:
        problems.append(f"missing answers for {len(missing)} questions: {', '.join(sorted(missing)[:10])}")
    return problems
