"""bench: compare knowledge systems on the same data. Run `python -m bench -h`."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from . import util

HERE = Path(__file__).resolve().parent


def _cfg(args):
    from .run import load_config
    p = Path(args.config)
    if not p.exists():
        sys.exit(f"config not found: {p} (create one with `python -m bench init <folder>`)")
    return load_config(p)


def main(argv: list[str] | None = None) -> int:
    util.utf8_console()
    ap = argparse.ArgumentParser(prog="bench", description="Compare knowledge systems on the same data chunk.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create a bench folder with an example config, question file and cards")
    p.add_argument("folder")

    p = sub.add_parser("corpus", help="hash the shared data chunk and extract its text")
    p.add_argument("folder", help="the folder every system ingests")
    p.add_argument("--out", required=True, help="where to write corpus.json and the text cache")

    def with_cfg(name, help_):
        q = sub.add_parser(name, help=help_)
        q.add_argument("--config", default="bench.yaml")
        return q

    with_cfg("check", "check the question set against the corpus")
    p = with_cfg("template", "write an answers.jsonl template for a system's owner to fill")
    p.add_argument("--out", required=True)
    p = with_cfg("validate", "check an answers.jsonl file")
    p.add_argument("answers")
    p = with_cfg("run", "ask every question to each system, one system at a time")
    p.add_argument("--system", action="append", default=[], help="system card .yaml (repeatable); "
                   "default: all systems in the config plus the baselines")
    p.add_argument("--label", help="run name (results/<date>-<label>)")
    p.add_argument("--out", help="run directory (to add systems to an existing run)")
    p.add_argument("--no-baselines", action="store_true")
    p.add_argument("--set", dest="qset", default="all", choices=["all", "dev", "heldout"],
                   help="which part of a frozen set to ask (default all)")
    p.add_argument("--repeat", type=int, default=None, help="ask everything N times (run-to-run variation); "
                   "default: repeats in bench.yaml, else 1")
    p = with_cfg("freeze", "freeze the question set (hashes) and pick the held-out part")
    p.add_argument("--heldout-share", type=float, default=None, help="share held out per type (default heldout_share, 0.3)")
    p.add_argument("--force", action="store_true", help="re-freeze an already frozen set (recorded)")
    p = with_cfg("judge-check", "judge order-swap check: pairs of answers judged in both orders")
    p.add_argument("--run", required=True)
    p.add_argument("--n", type=int, default=20, help="questions per pair of systems")
    p = sub.add_parser("variation", help="spread of scores over repeated runs (each run scored first)")
    p.add_argument("--run", action="append", required=True, help="scored run directory (2 or more)")
    p.add_argument("--out", help="where to write variation.md (default: the first run)")
    p = with_cfg("score", "score a run and write report.md (shareable) and detail.md (confidential)")
    p.add_argument("--run", required=True, help="run directory")
    p = with_cfg("export-sheet", "blinded sheet of random answers for people to grade")
    p.add_argument("--run", required=True)
    p.add_argument("--n", type=int, default=10, help="answers per system")
    p = sub.add_parser("import-grades", help="read the graded sheet back")
    p.add_argument("--run", required=True)
    p.add_argument("--sheet")
    p.add_argument("--grader", help="name of the person who graded (a second person: their own copy of sheet.csv)")
    p = with_cfg("update-test", "score the update test (see bench/README.md)")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)

    args = ap.parse_args(argv)

    if args.cmd == "init":
        dst = Path(args.folder)
        (dst / "cards").mkdir(parents=True, exist_ok=True)
        for src, rel in ((HERE / "bench.example.yaml", "bench.yaml"),
                         (HERE / "questions.example.yaml", "questions.yaml"),
                         (HERE / "system_card.example.yaml", "cards/friend-example.yaml"),
                         (HERE / "cards" / "intelkb.yaml", "cards/intelkb.yaml"),
                         (HERE / "wrap_template.py", "wrap_template.py")):
            if not (dst / rel).exists():
                shutil.copyfile(src, dst / rel)
        print(f"Created {dst}. Next: edit bench.yaml, then `python -m bench corpus <data folder> --out {dst / 'corpus'}`")
        return 0

    if args.cmd == "corpus":
        from .corpus import build
        m = build(args.folder, args.out)
        empty = [f["path"] for f in m["files"] if not f["chars"]]
        print(f"{m['file_count']} files, {m['total_bytes'] / 2**20:.1f} MB, corpus hash {m['corpus_hash']}")
        if empty:
            print(f"warning: no text extracted from {len(empty)} files (scans or unknown types), e.g. {empty[:3]}. "
                  "Quotes from them cannot be checked.")
        return 0

    if args.cmd == "variation":
        from .compare import variation
        if len(args.run) < 2:
            sys.exit("give at least two scored runs: --run A --run B")
        v = variation(args.run, args.out)
        for n, s in v["systems"].items():
            print(f"{n}: correctness {', '.join(util.fmt(x, pct=True) for x in s['correctness_by_run'])}; "
                  f"{s['questions_flipping']}/{s['questions']} questions flip")
        return 0

    cfg = _cfg(args)
    from . import questions as Q
    from .corpus import Corpus

    if args.cmd == "check":
        corpus = Corpus.load(cfg["corpus"])
        qs = Q.load(cfg["questions"])
        probs = Q.validate(qs, corpus, cfg.get("plan", "comparison"))
        probs += [f"set: {c}" for c in Q.check_frozen(qs, cfg["questions"])]
        print(f"{len(qs)} questions ({', '.join(f'{t} {n}' for t, n in Q.type_counts(qs).items())}), "
              f"corpus {corpus.hash[:12]} ({len(corpus.paths)} files)")
        for pr in probs:
            print("  - " + pr)
        return 1 if any(not pr.startswith("set:") for pr in probs) else 0

    if args.cmd == "template":
        qs = Q.load(cfg["questions"])
        util.write_jsonl(args.out, [Q.blank_answer(q["id"]) | {"question": q["question"]} for q in qs])
        print(f"Wrote {args.out}: one line per question. Fill 'answer' and 'citations'; the 'question' field is "
              "ignored when scoring.")
        return 0

    if args.cmd == "validate":
        qs = Q.load(cfg["questions"])
        corpus = Corpus.load(cfg["corpus"])
        probs = Q.validate_answers(util.read_jsonl(args.answers), qs, corpus)
        print("OK" if not probs else "\n".join("  - " + p for p in probs))
        return 1 if probs else 0

    if args.cmd == "run":
        from .run import run, systems_from
        cards = systems_from(cfg, args.system or None, include_baselines=not args.no_baselines)
        rep = args.repeat if args.repeat is not None else int(cfg.get("repeats", 1) or 1)
        out = run(cfg, cards, args.label, Path(args.out) if args.out else None, which=args.qset, repeat=rep)
        if rep > 1:
            print(f"{rep} repeats written next to {out}. Score each, then: python -m bench variation --run <r1> --run <r2> ...")
        print(f"Answers in {out / 'answers'}. Next: python -m bench score --config {args.config} --run {out}")
        return 0

    if args.cmd == "freeze":
        share = args.heldout_share if args.heldout_share is not None else float(cfg.get("heldout_share", 0.3))
        lock = Q.freeze(cfg["questions"], share, int(cfg["seed"]), args.force)
        print(f"Frozen {lock['count']} questions (set {lock['set_hash']}); {len(lock['heldout'])} held out. "
              f"Tune on `--set dev`; run `--set heldout` once, at the end.")
        return 0

    if args.cmd == "judge-check":
        from .compare import judge_order
        from .llm import make_judge
        jc = judge_order(cfg, args.run, make_judge(cfg.get("judge"), args.run), args.n)
        print(f"{jc['pairs']} pairs; judge agreed with itself {util.fmt(jc['consistency'], pct=True)}; "
              f"preferred the first answer {util.fmt(jc['first_position'], pct=True)}. Score again to add it to the report.")
        return 0

    if args.cmd == "score":
        from .report import score
        score(cfg, args.run)
        return 0

    if args.cmd == "export-sheet":
        from .grading import export_sheet
        s = export_sheet(cfg, args.run, args.n)
        print(f"Wrote {s} and sheet.md (CONFIDENTIAL). Keep key.json away from graders.")
        return 0

    if args.cmd == "import-grades":
        from .grading import import_grades
        d = import_grades(args.run, args.sheet, args.grader)
        print(f"{len(d['grades'])} grades imported" + (f"; {len(d['problems'])} problems" if d["problems"] else ""))
        for pr in d["problems"][:20]:
            print("  - " + pr)
        print("Run `bench score` again to include them in the report.")
        return 0

    if args.cmd == "update-test":
        from .grading import update_test
        from .llm import make_judge
        out = update_test(cfg, args.before, args.after, make_judge(cfg.get("judge")))
        for name, s in out["systems"].items():
            print(f"{name}: {s['updated']}/{s['of']} updated")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
