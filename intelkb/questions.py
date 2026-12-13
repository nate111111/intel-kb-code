"""Competency questions (research C1): what the KB must be able to answer.

The AI drafts them from a sample of the real documents (`intelkb questions-draft`); a person only
approves: the draft is a merge request, and merging it is the approval. Discovery then models the
ontology one approved question at a time (discover.py), and `intelkb ontology-test` turns every
question into yes/no tests (the terms it needs exist and are current; optionally the KB has facts).

File: ontology/competency_questions.yaml in the KB repo:
    questions:
      - id: CQ7
        question: Which unit operates a given system?
        status: approved            # approved | starter | retired
        needs: {classes: [System, Organization], properties: [operated_by]}
        data: {property: operated_by, min_facts: 1}     # optional data test (after the pilot)
        drafted_by: ai:<model> | <person>
        approved_by: pending-review | <person>
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import yaml

from . import mdstore, prompts

FILE = "ontology/competency_questions.yaml"
ACTIVE = ("approved", "starter")


def path(repo: Path, s=None) -> Path:
    rel = s.get("ontology.questions", FILE) if s is not None else FILE
    return Path(repo) / rel


def load(repo: Path, s=None) -> list[dict]:
    p = path(repo, s)
    if not p.exists():
        return []
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    qs = d.get("questions") if isinstance(d, dict) else d
    return [q for q in qs or [] if isinstance(q, dict) and q.get("id") and q.get("question")]


def active(qs: list[dict], include_starter: bool = True) -> list[dict]:
    ok = ACTIVE if include_starter else ("approved",)
    return [q for q in qs if str(q.get("status", "approved")) in ok]


def _needs(q: dict) -> tuple[list[str], list[str]]:
    n = q.get("needs") or {}
    return [str(x) for x in n.get("classes") or []], [str(x) for x in n.get("properties") or []]


def dump(qs: list[dict]) -> str:
    head = ("# Competency questions: what this knowledge base must be able to answer (research C1).\n"
            "# Drafted by the AI, approved by a person (merging the merge request is the approval).\n"
            "# See docs/ONTOLOGY_GUIDE.md. status: approved | starter | retired\n")
    return head + yaml.safe_dump({"format": 1, "questions": qs}, sort_keys=False, allow_unicode=True, width=110)


# ------------------------------------------------------------------ yes/no tests (C1, C5 regression)
def test(kb, with_data: bool = True) -> dict:
    """Every active question as yes/no tests. A test fails when a needed term is missing or deprecated
    (the ontology can no longer answer the question); a data test fails when the KB has fewer facts
    than asked. Terms that serve no question are listed (warnings): candidates to remove."""
    onto, s = kb.ontology, kb.s
    qs = load(kb.repo_path, s)
    act = active(qs)
    rows, used = [], set()
    counts: dict[str, int] = {}
    if with_data:
        for e in kb.store.all():
            for f in e.live_facts():
                counts[f["property"]] = counts.get(f["property"], 0) + 1
    for q in act:
        classes, props = _needs(q)
        used |= set(classes) | set(props)
        problems = []
        if not classes and not props:
            rows.append({"id": q["id"], "question": q["question"], "result": "not modelled",
                         "problems": ["no `needs` yet: run discovery, then fill needs"]})
            continue
        for c in classes:
            if not onto.is_class(c):
                problems.append(f"class {c} missing")
            elif onto.is_deprecated(c):
                problems.append(f"class {c} deprecated" + (f", use {onto.current(c)}" if onto.current(c) else ""))
        for p in props:
            if not onto.is_prop(p):
                problems.append(f"property {p} missing")
            elif onto.is_deprecated(p):
                problems.append(f"property {p} deprecated" + (f", use {onto.current(p)}" if onto.current(p) else ""))
        data = q.get("data") or {}
        if with_data and data.get("property"):
            need = int(data.get("min_facts", 1))
            have = counts.get(str(data["property"]), 0)
            if have < need:
                problems.append(f"data: {have} facts with {data['property']} (want {need})")
        rows.append({"id": q["id"], "question": q["question"], "result": "fail" if problems else "pass",
                     "problems": problems})
    for term, ids in onto.questions.items():
        used.add(term)
    unused = sorted(t for t in [*onto.classes, *onto.props]
                    if t not in used and t not in onto.deprecated and t not in ("related_to", "description"))
    n_pass = sum(1 for r in rows if r["result"] == "pass")
    return {"questions": len(act), "approved": len(active(qs, include_starter=False)),
            "pass": n_pass, "fail": sum(1 for r in rows if r["result"] == "fail"),
            "not_modelled": sum(1 for r in rows if r["result"] == "not modelled"),
            "rows": rows, "terms_serving_no_question": unused}


def ontology_test(kb) -> dict:
    """`intelkb ontology-test`: lint (structure, versions, vocabularies) + competency-question tests
    + CHANGELOG entry for the current version. ok = no errors and no failed question."""
    from .ontology import lint
    onto = kb.ontology
    issues = lint(onto, kb.s)
    ch = kb.repo_path / "ontology" / "CHANGELOG.md"
    if ch.exists() and onto.version not in ch.read_text(encoding="utf-8"):
        issues.append({"severity": "warning", "term": "CHANGELOG.md",
                       "issue": f"no entry for version {onto.version}"})
    vocab = onto.vocab()
    if not vocab.files:
        issues.append({"severity": "warning", "term": "ontology/vocab",
                       "issue": "no vocabulary files: copy kb-template/ontology/vocab into the KB repo"})
    cq = test(kb)
    errors = [i for i in issues if i["severity"] == "error"]
    return {"ok": not errors and cq["fail"] == 0, "ontology_version": onto.version,
            "classes": len(onto.classes), "properties": len(onto.props),
            "vocabularies": {k: v.get("terms", v.get("error")) for k, v in vocab.files.items()},
            "issues": issues, "competency_questions": cq}


# ------------------------------------------------------------------ AI draft, person approves
def _similar(a: str, b: str) -> bool:
    from rapidfuzz import fuzz
    return fuzz.token_set_ratio(mdstore.fold(a), mdstore.fold(b)) >= 90


def draft(kb, sample_size: int = 30, seeds: list[str] | None = None, propose: bool = True, log=None,
          hints: str = "") -> dict:
    """The AI reads a sample of the sources and drafts competency questions (C1). New questions are
    added to ontology/competency_questions.yaml on a branch with a merge request: a person deletes or
    edits what is wrong and merges (= approves). Starter questions are kept until replaced.
    seeds: questions a person wants included (kept first, still reviewed in the merge request).
    hints: extra outline text (e.g. the folder tree and headings of an imported AI-built KB, importkb.py);
    shown to the model as hints only, never as a source."""
    from . import parsers
    from .discover import _sample
    from .pipeline import scan_files
    s, llm = kb.s, kb.shared.llm
    files = scan_files(kb)
    texts, used = [], []
    for i, p in enumerate(_sample(files, sample_size)):
        try:
            t = parsers.parse(p, s).text
        except Exception as e:
            t = f"(could not parse: {e})"
        used.append({"id": f"S{i + 1}", "path": str(p)})
        texts.append(f"=== SAMPLE S{i + 1}: {p.name} ===\n{t[:2500]}")
    existing = load(kb.repo_path, s)
    cap = int(s.get("ontology.max_questions", 40))
    have = [q for q in active(existing, include_starter=False)]
    budget = int(s.get("llm.max_input_chars", 60000))
    want = max(0, min(cap - len(have), cap))
    ans = {}
    hint_text = ""
    if hints and hints.strip():
        hint_text = ("\n\nOUTLINE OF AN EXISTING AI-BUILT KB (hints only, unverified; questions must still be "
                     "answerable from the samples' kind of documents):\n"
                     + prompts.as_data("outline hints", hints.strip()[: max(2000, budget // 4)]))
    if want and (texts or hint_text):
        ans = llm.json("cq_draft", prompts.CQ_DRAFT_SYSTEM.replace("{n}", str(min(want, 40))),
                       "EXISTING QUESTIONS:\n" + ("\n".join(f"- {q['question']}" for q in have) or "(none)")
                       + (("\nPERSON'S SEED QUESTIONS (include them, reworded if needed):\n"
                           + "\n".join(f"- {x}" for x in seeds)) if seeds else "")
                       + "\n\nSAMPLES:\n" + prompts.as_data("document samples", "\n\n".join(texts)[:budget])
                       + hint_text)
    drafted = [x for x in (ans.get("questions") if isinstance(ans, dict) else None) or [] if isinstance(x, dict)]
    for sd in seeds or []:
        if not any(_similar(sd, str(d.get("question", ""))) for d in drafted):
            drafted.insert(0, {"question": sd, "why": "seed question from a person", "evidence": []})
    nums = [int(m.group(1)) for q in existing for m in [re.match(r"CQ(\d+)$", str(q["id"]))] if m]
    nxt = max(nums, default=0) + 1
    new, skipped = [], []
    stamp = llm.stamp("cq_draft")
    for d in drafted:
        qtext = " ".join(str(d.get("question", "")).split())
        if len(qtext) < 8:
            continue
        if any(_similar(qtext, q["question"]) for q in existing + new if q.get("status") != "retired"):
            skipped.append(qtext)
            continue
        if len(have) + len(new) >= cap:
            skipped.append(qtext)
            continue
        ev = [str(x) for x in d.get("evidence") or []][:5]
        new.append({"id": f"CQ{nxt}", "question": qtext, "status": "approved",
                    "why": str(d.get("why") or "")[:300],
                    "evidence": [next((u["path"] for u in used if u["id"] == e), e) for e in ev],
                    "drafted_by": f"ai:{stamp.get('model')}", "drafted_at": dt.date.today().isoformat(),
                    "approved_by": "pending-review"})
        nxt += 1
    res = {"drafted": len(new), "skipped_duplicates_or_cap": len(skipped), "questions": new,
           "branch": None, "merge_request": None}
    if not new:
        return res
    if not propose:
        return res
    from .ontology_ops import propose_branch

    def write(repo: Path) -> list[str]:
        p = path(repo, s)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(dump(load(repo, s) + new), encoding="utf-8", newline="\n")
        return [p.relative_to(repo).as_posix()]

    body = ("The AI drafted these competency questions from a sample of the sources (research C1). "
            "**Merging approves them.** Delete or edit any question first. Starter questions (status: starter) "
            "stay until discovery replaces the starter ontology.\n\n"
            + "\n".join(f"- **{q['id']}** {q['question']}" + (f" _(why: {q['why']})_" if q["why"] else "")
                        for q in new))
    made = propose_branch(kb, f"ontology/questions-{dt.date.today().isoformat()}", write,
                          f"Competency questions drafted: {len(new)}", body, log)
    res.update(branch=made["branch"], merge_request=made["merge_request"])
    return res


def prompt_list(qs: list[dict]) -> str:
    return json.dumps([{"id": q["id"], "question": q["question"]} for q in qs], ensure_ascii=False)
