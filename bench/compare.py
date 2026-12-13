"""Paired comparison of systems (research H2/H3): is a difference more than chance, how sure is each rank,
can the judge be trusted, and how stable are answers from run to run.

  pairwise        every pair of systems on the same questions: correctness difference with a 95% cluster
                  bootstrap interval and a sign-flip p-value, McNemar on pass/fail, Holm correction
  ranks           95% interval of each system's rank
  judge_order     the judge picks the better of two answers in both orders; a fair judge agrees with itself
  people          agreement between two (or more) people who graded the same sheet, before trusting a judge
  variation       the same questions asked several times (bench run --repeat): spread of scores and flips

No question or answer text in any output here.
"""
from __future__ import annotations

import itertools
import random
from pathlib import Path

from . import stats, util

PASS = 0.67          # correctness at or above this counts as "right" (the people's grade 2)


def _series(per_q: dict, qids: list[str], key: str = "correctness") -> list[float | None]:
    return [(per_q.get(q) or {}).get(key) for q in qids]


def pairwise(per_q: dict[str, dict[str, dict]], qids: list[str], clusters: list[str] | None = None,
             seed: int = 42, n_boot: int = 2000) -> dict:
    """{"pairs": [...], "ranks": {...}, "planning": {...}} for all systems in per_q."""
    names = list(per_q)
    pairs = []
    for a, b in itertools.combinations(names, 2):
        xa, xb = _series(per_q[a], qids), _series(per_q[b], qids)
        bs = stats.paired_bootstrap(xa, xb, clusters, n=n_boot, seed=seed)
        sf = stats.sign_flip_test(xa, xb, clusters, seed=seed)
        mc = stats.mcnemar_exact([None if x is None else x >= PASS for x in xa],
                                 [None if x is None else x >= PASS for x in xb])
        pairs.append({"a": a, "b": b, "diff": bs.get("diff"), "ci95": bs.get("ci95"), "p": sf.get("p"),
                      "p_bootstrap": bs.get("p"), "n": bs.get("n"), "clusters": bs.get("clusters"),
                      "mcnemar": {"a_only": mc["a_only"], "b_only": mc["b_only"], "p": mc["p"]}})
    adj = stats.holm({i: p["p"] for i, p in enumerate(pairs)})
    for i, p in enumerate(pairs):
        p["p_holm"] = adj.get(i)
        p["clear"] = bool(p["p_holm"] is not None and p["p_holm"] < 0.05)
    ranks = stats.rank_intervals({n: _series(per_q[n], qids) for n in names}, clusters, seed=seed) if len(names) > 1 else {}
    planning = None
    if pairs:
        # share of questions where exactly one of the two systems is right, from the closest pair
        close = min(pairs, key=lambda p: abs(p["diff"] or 0))
        n = close["n"] or 0
        disc = (close["mcnemar"]["a_only"] + close["mcnemar"]["b_only"]) / n if n else 0
        disc = max(disc, 0.2)
        planning = {"discordant_share": round(disc, 3),
                    "questions_for_gap": {str(g): stats.questions_needed(g, max(disc, g)) for g in (0.3, 0.2, 0.15, 0.1)}}
    return {"pairs": pairs, "ranks": ranks, "planning": planning, "pass_threshold": PASS}


def render(c: dict) -> list[str]:
    if not c or not c.get("pairs"):
        return []
    L = ["", "## Are the differences real?", "",
         "Same questions for every system, compared question by question. Questions from the same source "
         "document are resampled together. p is corrected for comparing several pairs (Holm). "
         "\"clear\" = p below 0.05 after correction.", "",
         "| A | B | correctness A-B | 95% range | p (corrected) | right only in A / only in B | verdict |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for p in c["pairs"]:
        ci = p.get("ci95")
        rng = f"{util.fmt(ci[0], pct=True)} to {util.fmt(ci[1], pct=True)}" if ci else "-"
        verdict = "clear" if p["clear"] else "may be chance"
        L.append(f"| {p['a']} | {p['b']} | {util.fmt(p['diff'], pct=True)} | {rng} | {util.fmt(p['p_holm'])} | "
                 f"{p['mcnemar']['a_only']} / {p['mcnemar']['b_only']} | {verdict} |")
    if c.get("ranks"):
        L += ["", "| System | Rank | 95% rank range |", "| --- | --- | --- |"]
        for n, r in sorted(c["ranks"].items(), key=lambda kv: kv[1]["rank"] or 99):
            iv = r.get("interval")
            L.append(f"| {n} | {r['rank']} | {iv[0]}-{iv[1]} |" if iv else f"| {n} | {r['rank']} | - |")
    if c.get("planning"):
        q = c["planning"]["questions_for_gap"]
        L += ["", "Questions needed to see a real gap (paired, 80% power): " +
              ", ".join(f"{int(float(g) * 100)} points: about {n}" for g, n in q.items()) + "."]
    return L


# ---------------------------------------------------------------- judge order-swap check

def judge_order(cfg: dict, run_dir: str | Path, judge, n: int = 20, seed: int | None = None) -> dict:
    """For random questions and pairs of systems, ask the judge which answer is better in both orders.
    consistency = share of pairs where both orders pick the same answer; first_position = share of
    one-sided picks that went to whichever answer was shown first (0.5 = no position bias)."""
    from . import questions as Q
    from .llm import prefer_swapped
    from .report import load_run
    from .scoring import blind
    run_dir = Path(run_dir)
    qs = {q["id"]: q for q in Q.load(cfg["questions"])}
    answers, _ = load_run(run_dir)
    names = sorted(answers)
    rng = random.Random(int(cfg.get("seed", 42)) if seed is None else seed)
    items = []
    for a, b in itertools.combinations(names, 2):
        common = sorted(set(answers[a]) & set(answers[b]) & set(qs))
        for qid in rng.sample(common, min(n, len(common))):
            items.append((a, b, qid))
    rows, first = [], [0, 0]
    for a, b, qid in items:
        xa = blind(answers[a][qid].get("answer") or "", names)
        xb = blind(answers[b][qid].get("answer") or "", names)
        r = prefer_swapped(judge, qs[qid], xa, xb)
        o1, o2 = r["orders"]          # winner when a shown first, winner when b shown first
        for winner, shown_first in ((o1, "x"), (o2, "y")):
            if winner in ("x", "y"):
                first[0] += winner == shown_first
                first[1] += 1
        rows.append({"a": a, "b": b, "question_id": qid, "winner": {"x": a, "y": b}.get(r["winner"], "tie"),
                     "consistent": r["consistent"]})
    out = {"checked": util.now(), "judge": getattr(judge, "model", "?"), "pairs": len(rows),
           "consistency": (sum(r["consistent"] for r in rows) / len(rows)) if rows else None,
           "first_position": (first[0] / first[1]) if first[1] else None, "rows": rows,
           "pending": getattr(judge, "pending", 0)}
    util.write_json(run_dir / "judge_check.json", out)
    return out


def judge_order_lines(jc: dict | None) -> list[str]:
    if not jc or not jc.get("pairs"):
        return []
    c, fp = jc.get("consistency"), jc.get("first_position")
    line = (f"Order-swap check: {jc['pairs']} pairs judged in both orders; the judge agreed with itself "
            f"{util.fmt(c, pct=True)} of the time; it preferred the answer shown first in {util.fmt(fp, pct=True)} "
            "of its picks (50% = no position bias).")
    if c is not None and c < 0.8:
        line += " Below 80%: the judge's pairwise preferences are unreliable."
    return [line]


# ---------------------------------------------------------------- people first

def grader_files(run_dir: Path) -> dict[str, dict]:
    """{grader: human_grades data}. human_grades.json is grader 'main'; human_grades.<name>.json the others."""
    out = {}
    for f in sorted(Path(run_dir).glob("human_grades*.json")):
        name = "main" if f.name == "human_grades.json" else f.name[len("human_grades."):-len(".json")]
        out[name] = util.read_json(f)
    return out


def people(graders: dict[str, dict]) -> dict | None:
    """Agreement between people on the answers they both graded (blind ids). None with fewer than 2 graders."""
    if len(graders) < 2:
        return None
    pairs = []
    for g1, g2 in itertools.combinations(sorted(graders), 2):
        a = {g["blind_id"]: g["grade"] for g in graders[g1].get("grades", [])}
        b = {g["blind_id"]: g["grade"] for g in graders[g2].get("grades", [])}
        common = sorted(set(a) & set(b))
        if not common:
            continue
        ag = stats.agreement([a[i] for i in common], [b[i] for i in common])
        pairs.append({"graders": [g1, g2], **ag})
    return {"pairs": pairs} if pairs else None


def ppi_by_system(per_q: dict, grades: list[dict]) -> dict:
    """Judge correctness per system corrected with the people's grades (prediction-powered inference)."""
    out = {}
    for name, scores in per_q.items():
        allj = [s.get("correctness") for s in scores.values()]
        lab = [(scores.get(g["question_id"], {}).get("correctness"), g["grade"] / 2) for g in grades
               if g.get("system") == name and g.get("grade") is not None]
        if len(lab) >= 2:
            out[name] = stats.ppi_mean(allj, [j for j, _ in lab], [h for _, h in lab])
    return out


# ---------------------------------------------------------------- run-to-run variation (H3)

def variation(run_dirs: list[str | Path], out: str | Path | None = None) -> dict:
    """Spread of each system's correctness over repeated runs of the same questions. Each run must be scored."""
    runs = []
    for d in run_dirs:
        rp = Path(d) / "results.json"
        if not rp.exists():
            raise SystemExit(f"{d} is not scored yet: run `bench score` on it first")
        runs.append(util.read_json(rp))
    names = sorted(set.intersection(*[set(r["per_question"]) for r in runs])) if runs else []
    systems = {}
    for n in names:
        means = [r["systems"][n]["metrics"]["correctness"]["mean"] for r in runs]
        qids = sorted(set.intersection(*[set(r["per_question"][n]) for r in runs]))
        flips, sds = 0, []
        for q in qids:
            vals = [r["per_question"][n][q].get("correctness") for r in runs]
            vals = [v for v in vals if v is not None]
            if len(vals) < 2:
                continue
            flips += len({v >= PASS for v in vals}) > 1
            m = sum(vals) / len(vals)
            sds.append((sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5)
        mm = [x for x in means if x is not None]
        mu = sum(mm) / len(mm) if mm else None
        sd = (sum((x - mu) ** 2 for x in mm) / (len(mm) - 1)) ** 0.5 if len(mm) > 1 else None
        systems[n] = {"runs": len(runs), "correctness_by_run": means, "mean": mu, "sd_between_runs": sd,
                      "range": (min(mm), max(mm)) if mm else None,
                      "questions_flipping": flips, "questions": len(qids),
                      "flip_rate": flips / len(qids) if qids else None,
                      "mean_sd_per_question": sum(sds) / len(sds) if sds else None}
    res = {"runs": [str(d) for d in run_dirs], "systems": systems}
    target = Path(out) if out else Path(run_dirs[0])
    util.write_json(target / "variation.json", res)
    L = ["# Run-to-run variation", "", f"{len(runs)} runs of the same questions. No question or answer text.", "",
         "| System | correctness per run | spread (sd) | questions that flip right/wrong |", "| --- | --- | --- | --- |"]
    for n, s in systems.items():
        L.append(f"| {n} | {', '.join(util.fmt(x, pct=True) for x in s['correctness_by_run'])} | "
                 f"{util.fmt(s['sd_between_runs'], pct=True)} | {s['questions_flipping']}/{s['questions']} |")
    L += ["", "A difference between systems smaller than their spread here is noise."]
    util.write_text(target / "variation.md", "\n".join(L) + "\n")
    return res
