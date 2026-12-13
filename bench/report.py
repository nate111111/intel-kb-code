"""`bench score`: score a run directory and write the reports.

Files written into the run directory:
  results.json   per-system metrics and per-question scores, NO question or answer text (safe to share)
  report.md      the summary for people, NO question or answer text (safe to share)
  detail.md      CONFIDENTIAL: every question, every system's answer and its scores
"""
from __future__ import annotations

from pathlib import Path

from . import scoring, util
from . import questions as Q
from .corpus import Corpus
from .llm import make_judge


def load_run(run_dir: Path) -> tuple[dict[str, dict[str, dict]], dict[str, dict]]:
    answers, metas = {}, {}
    for f in sorted((run_dir / "answers").glob("*.jsonl")):
        answers[f.stem] = {str(r.get("question_id")): Q.normalize_answer(r) for r in util.read_jsonl(f)}
        mp = run_dir / "systems" / f"{f.stem}.json"
        metas[f.stem] = util.read_json(mp) if mp.exists() else {"system": f.stem}
    return answers, metas


def run_question_ids(run_dir: Path) -> list[str] | None:
    rp = run_dir / "run.json"
    if rp.exists():
        ids = util.read_json(rp).get("question_ids")
        return [str(i) for i in ids] if ids else None
    return None


def score(cfg: dict, run_dir: str | Path, judge=None, log=print) -> dict:
    from . import compare
    run_dir = Path(run_dir)
    corpus = Corpus.load(cfg["corpus"])
    qs = Q.load(cfg["questions"])
    ids = run_question_ids(run_dir)
    if ids:                                    # the run asked a part of the set (dev or held-out)
        qs = [q for q in qs if q["id"] in set(ids)]
    answers, metas = load_run(run_dir)
    if not answers:
        raise SystemExit(f"no answers in {run_dir / 'answers'}; run `bench run` or add answers files first")
    judge = judge or make_judge(cfg.get("judge"), run_dir)
    jspec = cfg.get("judge") if isinstance(cfg.get("judge"), dict) else {}
    sc_cfg = {"k": cfg.get("k", 10), "fuzzy_threshold": cfg.get("fuzzy_threshold", 95),
              "max_claims": jspec.get("max_claims", 8), "blind": cfg.get("blind", True)}
    log(f"Scoring {len(answers)} systems x {len(qs)} questions (judge: {judge.model}, blind, seed {cfg['seed']})")
    per_q = scoring.score_run(qs, answers, corpus, judge, sc_cfg, seed=int(cfg["seed"]))
    clusters = {q["id"]: scoring.cluster_of(q) for q in qs}
    systems = {}
    for name, scores in per_q.items():
        agg = scoring.aggregate(scores, seed=int(cfg["seed"]), clusters=clusters)
        meta = metas.get(name, {})
        card = meta.get("card") or {}
        mismatch = card.get("corpus_hash") not in (None, "", corpus.hash)
        systems[name] = {"metrics": agg, "meta": meta, "corpus_mismatch": mismatch}
    graders = compare.grader_files(run_dir)
    human = graders.get("main") or (next(iter(graders.values())) if graders else None)
    qids = [q["id"] for q in qs]
    comparisons = compare.pairwise(per_q, qids, [clusters[i] for i in qids], seed=int(cfg["seed"])) \
        if len(per_q) > 1 else None
    jc_file = run_dir / "judge_check.json"
    jc = util.read_json(jc_file) if jc_file.exists() else None
    results = {"run": run_dir.name, "scored": util.now(), "corpus_hash": corpus.hash,
               "question_count": len(qs), "types": _type_counts(qs),
               "question_set": (util.read_json(run_dir / "run.json").get("question_set")
                                if (run_dir / "run.json").exists() else None) or "all",
               "plan_warnings": Q.plan_check(qs, cfg.get("plan", "comparison"), cfg.get("min_per_type")),
               "judge": {"model": judge.model, "prompt_version": judge.prompt_version,
                         "fallbacks": getattr(judge, "fallbacks", 0), "pending": getattr(judge, "pending", 0),
                         "order_check": {k: v for k, v in (jc or {}).items() if k != "rows"} or None},
               "seed": cfg["seed"], "k": cfg.get("k", 10), "systems": systems, "comparisons": comparisons,
               "per_question": {n: {qid: scoring.safe_text_free(s) for qid, s in d.items()} for n, d in per_q.items()},
               "human_check": human_summary(human, per_q) if human else None,
               "people_agreement": compare.people(graders)}
    util.write_json(run_dir / "results.json", results)
    util.write_text(run_dir / "report.md", render_report(results))
    util.write_text(run_dir / "detail.md", render_detail(qs, answers, per_q))
    if results["judge"]["pending"]:
        log(f"{results['judge']['pending']} judge jobs wait for the agent in {run_dir / 'judge_jobs' / 'jobs'}; "
            "rule-based scores are used for them until then (see bench/AGENT_JUDGE.md). Score again afterwards.")
    log(f"Wrote {run_dir / 'report.md'} (shareable) and {run_dir / 'detail.md'} (CONFIDENTIAL)")
    return results


def _type_counts(qs):
    out: dict = {}
    for q in qs:
        out[q["type"]] = out.get(q["type"], 0) + 1
    return out


def human_summary(human: dict, per_q: dict) -> dict:
    """Agreement between the judge (correctness mapped to 0-2) and people's 0-2 grades."""
    pairs = []
    for g in human.get("grades", []):
        s = per_q.get(g["system"], {}).get(g["question_id"])
        if s is None or g.get("grade") is None:
            continue
        pairs.append((scoring.to_grade(s["correctness"]), int(g["grade"]), g["system"]))
    if not pairs:
        return {"n": 0}
    j = [p[0] for p in pairs]
    h = [p[1] for p in pairs]
    by_sys: dict = {}
    for jj, hh, sname in pairs:
        by_sys.setdefault(sname, []).append(hh / 2)
    return {"n": len(pairs), "exact_agreement": sum(a == b for a, b in pairs_ab(j, h)) / len(pairs),
            "within_one": sum(abs(a - b) <= 1 for a, b in pairs_ab(j, h)) / len(pairs),
            "kappa": util.cohen_kappa(j, h),
            "human_mean_by_system": {k: util.mean(v) for k, v in by_sys.items()},
            "judge_higher": sum(a > b for a, b in pairs_ab(j, h)), "judge_lower": sum(a < b for a, b in pairs_ab(j, h)),
            "corrected_correctness": _ppi(per_q, human.get("grades", []))}


def _ppi(per_q, grades):
    from . import compare
    return {n: {k: v for k, v in r.items() if k in ("mean", "ci95", "judge_bias", "n_labeled")}
            for n, r in compare.ppi_by_system(per_q, grades).items()}


def pairs_ab(a, b):
    return list(zip(a, b))


# ---------------------------------------------------------------- rendering

def _cell(m: dict | None, pct=True) -> str:
    if not m or m.get("mean") is None:
        return "-"
    s = util.fmt(m["mean"], pct=pct)
    if m.get("ci95"):
        lo, hi = m["ci95"]
        s += f" ({util.fmt(lo, pct=pct)}-{util.fmt(hi, pct=pct)})"
    return s


def render_report(r: dict) -> str:
    names = list(r["systems"])
    L = [f"# Knowledge system comparison: {r['run']}", "",
         f"Scored {r['scored']}. {r['question_count']} questions ({', '.join(f'{k} {v}' for k, v in r['types'].items())}). "
         f"Judge: {r['judge']['model']} (prompt {r['judge']['prompt_version']}), blind to system names, seed {r['seed']}. "
         f"Corpus {r['corpus_hash'][:12]}.", "",
         "This file holds no question or answer text and can be shared. Ranges in brackets are 95% bootstrap "
         "confidence intervals: when two systems' ranges overlap, the difference may be chance.", "",
         "## What this means", ""]
    L += [f"- {line}" for line in interpret(r)]
    if r.get("plan_warnings"):
        L += ["", "Question set: " + " ".join(w.removeprefix("set: ") + "." for w in r["plan_warnings"])]
    L += ["", "## Quality", "", "| Metric | " + " | ".join(names) + " |", "| --- |" + " --- |" * len(names)]
    for key, label, _hib, pct in scoring.METRICS:
        L.append(f"| {label} | " + " | ".join(_cell(r["systems"][n]["metrics"].get(key), pct) for n in names) + " |")
    from . import compare
    L += compare.render(r.get("comparisons"))
    L += ["", "## Correctness by question type", "", "| Type | " + " | ".join(names) + " |",
          "| --- |" + " --- |" * len(names)]
    types = sorted({t for n in names for t in r["systems"][n]["metrics"]["by_type"]})
    for t in types:
        L.append(f"| {t} | " + " | ".join(
            f"{util.fmt(r['systems'][n]['metrics']['by_type'].get(t, {}).get('mean'), pct=True)}"
            f" (n={r['systems'][n]['metrics']['by_type'].get(t, {}).get('n', 0)})" for n in names) + " |")
    L += ["", "## Citations", "", "| | " + " | ".join(names) + " |", "| --- |" + " --- |" * len(names)]
    for key, label in (("quotes", "quotes given"), ("quote_exact", "found exactly"), ("quote_fuzzy", "found nearly"),
                       ("quote_elsewhere", "found, but in another file"), ("quote_missing", "not in the corpus")):
        L.append(f"| {label} | " + " | ".join(str(r["systems"][n]["metrics"]["quotes"][key]) for n in names) + " |")
    L.append("| answers with claims but no citations | " + " | ".join(
        str(r["systems"][n]["metrics"]["no_citation_answers"]) for n in names) + " |")
    L += ["", "## Running cost on this PC", "", "| | " + " | ".join(names) + " |", "| --- |" + " --- |" * len(names)]
    rows = [("latency p50 (s)", lambda s: util.fmt(s["metrics"]["latency_p50"])),
            ("latency p95 (s)", lambda s: util.fmt(s["metrics"]["latency_p95"])),
            ("wall time for all questions (s)", lambda s: util.fmt((s["meta"].get("resources") or {}).get("wall_s"))),
            ("peak RAM while answering (MB)", lambda s: util.fmt((s["meta"].get("resources") or {}).get("peak_ram_mb"), digits=0)),
            ("CPU mean / peak (%)", lambda s: f"{util.fmt((s['meta'].get('resources') or {}).get('cpu_mean_pct'), digits=0)} / "
                                              f"{util.fmt((s['meta'].get('resources') or {}).get('cpu_peak_pct'), digits=0)}"),
            ("tokens (answering)", lambda s: util.fmt(s["metrics"]["tokens_total"])),
            ("tokens per question", lambda s: util.fmt(s["metrics"].get("tokens_per_question"), digits=0)),
            ("mean time per question (s)", lambda s: util.fmt(s["metrics"].get("latency_mean"))),
            ("stated confidence: calibration error", lambda s: util.fmt((s["metrics"].get("calibration") or {}).get("ece"))),
            ("errors", lambda s: str(s["metrics"]["errors"])),
            ("ingest time (min)", lambda s: util.fmt((s["meta"].get("card", {}).get("ingest") or {}).get("time_min"))),
            ("ingest peak RAM (MB)", lambda s: util.fmt((s["meta"].get("card", {}).get("ingest") or {}).get("peak_ram_mb"))),
            ("ingest LLM calls", lambda s: util.fmt((s["meta"].get("card", {}).get("ingest") or {}).get("llm_calls"))),
            ("human review (min)", lambda s: util.fmt((s["meta"].get("card", {}).get("ingest") or {}).get("review_minutes"))),
            ("setup effort", lambda s: str(s["meta"].get("card", {}).get("setup_effort") or "-")),
            ("same PC as the others", lambda s: str(s["meta"].get("card", {}).get("same_pc", "-"))),
            ("approach", lambda s: str(s["meta"].get("card", {}).get("approach") or "-")),
            ("answer model", lambda s: str((s["meta"].get("answer_writer") or {}).get("model")
                                           or (s["meta"].get("card", {}).get("models") or {}).get("answer") or "-"))]
    for label, f in rows:
        L.append(f"| {label} | " + " | ".join(f(r["systems"][n]) for n in names) + " |")
    if r.get("human_check") and r["human_check"].get("n"):
        h = r["human_check"]
        L += ["", "## Judge vs people (spot check)", "",
              f"{h['n']} answers graded by people. Exact agreement {util.fmt(h['exact_agreement'], pct=True)}, "
              f"within one grade {util.fmt(h['within_one'], pct=True)}, kappa {util.fmt(h['kappa'])}. "
              f"Judge graded higher {h['judge_higher']} times, lower {h['judge_lower']} times."]
        cc = h.get("corrected_correctness") or {}
        if cc:
            L += ["", "Correctness corrected with the people's grades (prediction-powered): " + "; ".join(
                f"{n} {util.fmt(v.get('mean'), pct=True)}" for n, v in cc.items()) + "."]
    pa = r.get("people_agreement")
    if pa and pa.get("pairs"):
        L += ["", "## People vs people", ""]
        for p in pa["pairs"]:
            L.append(f"- {p['graders'][0]} and {p['graders'][1]}: {p['n']} answers, exact agreement "
                     f"{util.fmt(p['percent'], pct=True)}, kappa {util.fmt(p['kappa'])}, AC1 {util.fmt(p['gwet_ac1'])}. "
                     "A judge cannot be trusted more than people agree with each other.")
    jl = compare.judge_order_lines((r.get("judge") or {}).get("order_check"))
    if jl:
        L += ["", "## Judge checks", ""] + [f"- {x}" for x in jl]
    L += ["", "## How to read the metrics", "",
          "- **Correctness:** key facts of the reference answer present (0-2 each), scaled to 0-100%. Unanswerable "
          "questions count as correct only when the system says it doesn't know.",
          "- **Faithfulness:** the answer is split into claims; a claim counts only if the material the system cited "
          "supports it. Low faithfulness with high correctness = right answers the system cannot back up.",
          "- **Quotes found in the source:** every quoted citation is looked up in the shared corpus text, not in the "
          "system's own copy.",
          "- **Retrieval hit@k / MRR:** only for systems that report what they retrieved.",
          "- **Outdated value / both sides:** change questions where only an old value is given as current; "
          "contradiction questions where every conflicting value is named.",
          "- **Key facts in retrieved facts:** for systems with a facts layer (intelkb), how many key facts the "
          "retrieved facts already hold.", ""]
    return "\n".join(L)


def interpret(r: dict) -> list[str]:
    out = []
    sysm = r["systems"]
    names = list(sysm)
    if r["question_count"] < 30:
        out.append(f"Only {r['question_count']} questions: confidence ranges are wide; treat small differences as noise.")
    mism = [n for n in names if sysm[n]["corpus_mismatch"]]
    if mism:
        out.append(f"Corpus mismatch: {', '.join(mism)} report a different corpus hash than this run; their scores are "
                   "not comparable until rebuilt on the same chunk.")
    ranked = sorted(names, key=lambda n: -(sysm[n]["metrics"]["correctness"]["mean"] or 0))
    if ranked:
        best = ranked[0]
        bm = sysm[best]["metrics"]["correctness"]
        line = f"Most correct: {best} ({util.fmt(bm['mean'], pct=True)})."
        if len(ranked) > 1:
            second = ranked[1]
            sm = sysm[second]["metrics"]["correctness"]
            pair = next((p for p in (r.get("comparisons") or {}).get("pairs", [])
                         if {p["a"], p["b"]} == {best, second}), None)
            if pair is not None:
                line += (f" Clearly ahead of {second} ({util.fmt(sm['mean'], pct=True)}; paired test, corrected p "
                         f"{util.fmt(pair['p_holm'])})." if pair["clear"] else
                         f" Not clearly ahead of {second} ({util.fmt(sm['mean'], pct=True)}): the paired difference "
                         f"may be chance (corrected p {util.fmt(pair['p_holm'])}).")
            elif bm.get("ci95") and sm.get("ci95") and bm["ci95"][0] <= sm["ci95"][1]:
                line += f" Not clearly ahead of {second} ({util.fmt(sm['mean'], pct=True)}): ranges overlap."
            else:
                line += f" Clearly ahead of {second} ({util.fmt(sm['mean'], pct=True)})."
        out.append(line)
    if (r.get("judge") or {}).get("pending"):
        out.append(f"PROVISIONAL: {r['judge']['pending']} judge jobs are not graded yet by the agent judge; "
                   "rule-based scores stand in for them.")
    base = next((n for n in names if "chunk-rag" in n or (sysm[n]["meta"].get("adapter") == "bm25_chunks")), None)
    full = next((n for n in names if sysm[n]["meta"].get("adapter") == "full_context"), None)
    if full:
        fc = sysm[full]["metrics"]["correctness"]["mean"] or 0
        for n in names:
            if sysm[n]["meta"].get("adapter") in ("llm_only", "bm25_chunks", "full_context"):
                continue
            c = sysm[n]["metrics"]["correctness"]["mean"] or 0
            word = "better than" if c > fc + 0.05 else "worse than" if c < fc - 0.05 else "about the same as"
            out.append(f"{n} is {word} pasting the whole data into the prompt ({util.fmt(c, pct=True)} vs "
                       f"{util.fmt(fc, pct=True)}).")
    if base:
        b = sysm[base]["metrics"]["correctness"]["mean"] or 0
        for n in names:
            if n == base or (sysm[n]["meta"].get("adapter") in ("llm_only", "bm25_chunks", "full_context")):
                continue
            c = sysm[n]["metrics"]["correctness"]["mean"] or 0
            word = "better than" if c > b + 0.05 else "worse than" if c < b - 0.05 else "about the same as"
            out.append(f"{n} is {word} plain chunk RAG on correctness ({util.fmt(c, pct=True)} vs {util.fmt(b, pct=True)}).")
    for n in names:
        m = sysm[n]["metrics"]
        f, c = m["faithfulness"]["mean"], m["correctness"]["mean"]
        if m["no_citation_answers"] and m["no_citation_answers"] >= 0.5 * m["n"]:
            out.append(f"{n} gives no citations for most answers, so its answers cannot be checked against sources.")
        elif f is not None and c is not None and f < 0.6 and c > 0.6:
            out.append(f"{n}: answers are often right but the cited material does not back them up "
                       f"(faithfulness {util.fmt(f, pct=True)}).")
        h = m["hallucination"]["mean"]
        if h is not None and h > 0.3:
            out.append(f"{n} answers questions the corpus cannot answer ({util.fmt(h, pct=True)} of unanswerable "
                       "questions): risk of confident wrong answers.")
        fa = m["false_abstention"]["mean"]
        if fa is not None and fa > 0.3:
            out.append(f"{n} says 'don't know' too often ({util.fmt(fa, pct=True)} of answerable questions): "
                       "likely a coverage or retrieval gap.")
        if m["quotes"]["quote_missing"] or m["quotes"]["quote_elsewhere"]:
            out.append(f"{n}: {m['quotes']['quote_missing']} quotes not found in the corpus and "
                       f"{m['quotes']['quote_elsewhere']} attributed to the wrong file.")
    h = r.get("human_check")
    if h and h.get("n"):
        if (h.get("kappa") or 0) < 0.4:
            out.append(f"The judge agrees poorly with people (kappa {util.fmt(h.get('kappa'))}): rely on the human "
                       "spot check and consider a stronger judge model.")
        else:
            out.append(f"The judge agrees reasonably with people on {h['n']} spot-checked answers "
                       f"(kappa {util.fmt(h.get('kappa'))}).")
    else:
        out.append("No human spot check yet: run `bench export-sheet`, grade, then `bench import-grades` "
                   "to see whether the judge can be trusted.")
    return out


def render_detail(qs: list[dict], answers: dict, per_q: dict) -> str:
    L = ["# CONFIDENTIAL - detailed answers", "", "Contains question and answer text from the shared data. "
         "Do not send outside the network.", ""]
    for q in qs:
        L += [f"## {q['id']} ({q['type']})", "", f"**Q:** {q['question']}", ""]
        if q.get("reference_answer"):
            L += [f"**Reference:** {q['reference_answer']}", ""]
        for name in answers:
            rec = answers[name].get(q["id"]) or {}
            s = per_q[name].get(q["id"]) or {}
            L += [f"### {name}: correctness {util.fmt(s.get('correctness'), pct=True)}, "
                  f"faithfulness {util.fmt(s.get('faithfulness'), pct=True)}"
                  + (f", ERROR {rec.get('error')}" if rec.get("error") else ""), "",
                  (rec.get("answer") or "(no answer)").strip(), ""]
            for c in rec.get("citations") or []:
                quote = ('"' + str(c.get("quote"))[:200] + '"') if c.get("quote") else ""
                L.append(f"- cite: {c.get('file')} {quote}")
            L.append("")
    return "\n".join(L)
