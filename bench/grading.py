"""Human spot check and the update test.

export-sheet:  N random answers per system, shuffled, system names hidden -> sheet.csv + sheet.md (CONFIDENTIAL)
               and key.json (which blind id is which system; keep it away from the graders)
import-grades: reads the graded sheet.csv (grade column 0/1/2) -> human_grades.json, used by `bench score`

update test (does a system notice that a source changed?):
  1. mark ~5 questions with an `update:` block: {file, change, reference_answer_after, key_facts_after}
  2. run all systems -> run A;  change the files as described;  let every system re-ingest
  3. run all systems again -> run B
  4. `bench update-test --before A --after B` scores run B's answers against the *_after expectations
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

from . import util
from . import questions as Q
from .report import load_run


def export_sheet(cfg: dict, run_dir: str | Path, n: int = 10, seed: int | None = None) -> Path:
    run_dir = Path(run_dir)
    qs = {q["id"]: q for q in Q.load(cfg["questions"])}
    answers, _ = load_run(run_dir)
    rng = random.Random(seed if seed is not None else int(cfg["seed"]))
    rows = []
    for name in sorted(answers):
        ids = [qid for qid in answers[name] if qid in qs]
        for qid in rng.sample(ids, min(n, len(ids))):
            rows.append({"system": name, "question_id": qid})
    rng.shuffle(rows)
    key = {}
    out_rows = []
    for i, r in enumerate(rows, 1):
        bid = f"A{i:03d}"
        key[bid] = r
        q, a = qs[r["question_id"]], answers[r["system"]][r["question_id"]]
        out_rows.append({"blind_id": bid, "question": q["question"], "reference": q.get("reference_answer") or
                         ("(unanswerable: correct answer is 'don't know')" if q["type"] == "unanswerable" else ""),
                         "answer": a.get("answer") or "", "grade": "", "note": ""})
    sheet = run_dir / "sheet.csv"
    with open(sheet, "w", encoding="utf-8-sig", newline="") as f:  # BOM so Excel opens UTF-8 correctly
        w = csv.DictWriter(f, fieldnames=["blind_id", "question", "reference", "answer", "grade", "note"])
        w.writeheader()
        w.writerows(out_rows)
    md = ["# CONFIDENTIAL - spot check sheet", "",
          "Grade each answer 0 (wrong or missing), 1 (partly right), 2 (right). Unanswerable questions: 2 only if the "
          "answer says it doesn't know. Fill the `grade` column in sheet.csv (Excel is fine), then run "
          "`python -m bench import-grades`.", ""]
    for r in out_rows:
        md += [f"## {r['blind_id']}", "", f"**Q:** {r['question']}", "", f"**Reference:** {r['reference']}", "",
               f"**Answer:** {r['answer']}", "", "Grade: ___", ""]
    util.write_text(run_dir / "sheet.md", "\n".join(md))
    util.write_json(run_dir / "key.json", key)
    return sheet


def import_grades(run_dir: str | Path, sheet: str | Path | None = None, grader: str | None = None) -> dict:
    """Without grader: human_grades.json (the main grader). With grader: human_grades.<grader>.json, so two
    people can grade the same sheet and the report shows how well they agree (do this before trusting a judge)."""
    run_dir = Path(run_dir)
    key = util.read_json(run_dir / "key.json")
    sheet = Path(sheet) if sheet else run_dir / "sheet.csv"
    grades, problems = [], []
    with open(sheet, encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t") if sample else csv.excel
        for row in csv.DictReader(f, dialect=dialect):
            bid = (row.get("blind_id") or "").strip()
            g = (row.get("grade") or "").strip()
            if not bid or bid not in key:
                continue
            if g == "":
                problems.append(f"{bid}: no grade")
                continue
            if g not in ("0", "1", "2"):
                problems.append(f"{bid}: grade must be 0, 1 or 2 (got '{g}')")
                continue
            grades.append({**key[bid], "blind_id": bid, "grade": int(g), "note": row.get("note") or ""})
    data = {"imported": util.now(), "grader": grader or "main", "grades": grades, "problems": problems}
    safe = "".join(ch for ch in (grader or "") if ch.isalnum() or ch in "-_")
    util.write_json(run_dir / (f"human_grades.{safe}.json" if safe else "human_grades.json"), data)
    return data


def update_test(cfg: dict, before: str | Path, after: str | Path, judge) -> dict:
    """Scores the after-run against reference_answer_after / key_facts_after for questions with `update:`."""
    from . import scoring
    from .corpus import Corpus
    corpus = Corpus.load(cfg["corpus"])
    qs = [q for q in Q.load(cfg["questions"]) if q.get("update")]
    if not qs:
        raise SystemExit("no questions with an `update:` block in the question set")
    a_before, _ = load_run(Path(before))
    a_after, _ = load_run(Path(after))
    out: dict = {"questions": [q["id"] for q in qs], "systems": {}}
    for name in sorted(set(a_before) & set(a_after)):
        rows = []
        for q in qs:
            u = q["update"]
            q_after = dict(q, reference_answer=u.get("reference_answer_after"),
                           key_facts=[str(k) for k in u.get("key_facts_after") or []])
            if u.get("type_after"):
                q_after["type"] = u["type_after"]
            sb = scoring.score_answer(q, a_before[name].get(q["id"], {"answer": ""}), corpus, judge, cfg)
            sa = scoring.score_answer(q_after, a_after[name].get(q["id"], {"answer": ""}), corpus, judge, cfg)
            changed = util.norm(a_before[name].get(q["id"], {}).get("answer", "")) != \
                util.norm(a_after[name].get(q["id"], {}).get("answer", ""))
            rows.append({"question_id": q["id"], "before_correct": sb["correctness"],
                         "after_correct_new_value": sa["correctness"], "answer_changed": changed,
                         "updated": sa["correctness"] >= 0.67})
        out["systems"][name] = {"updated": sum(r["updated"] for r in rows), "of": len(rows), "rows": rows}
    lines = ["# Update test", "", "Did each system pick up the changed sources? (no answer text in this file)", "",
             "| System | Updated | Questions |", "| --- | --- | --- |"]
    for name, s in out["systems"].items():
        lines.append(f"| {name} | {s['updated']}/{s['of']} | " +
                     ", ".join(f"{r['question_id']}{'' if r['updated'] else ' (stale)'}" for r in s["rows"]) + " |")
    util.write_json(Path(after) / "update_test.json", out)
    util.write_text(Path(after) / "update_test.md", "\n".join(lines) + "\n")
    return out
