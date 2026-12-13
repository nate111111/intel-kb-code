"""Statistics for comparing systems and checking judges. Standard library only.

Used by `intelkb eval --compare` and by the comparison framework in bench/ (bench/stats.py re-exports this).
Everything is paired: two systems (or two runs) answer the SAME questions, so differences are taken per
question. Questions that come from the same source document are not independent; pass `clusters` (one label
per question, e.g. its main source file) and the resampling is done by cluster.

  paired_bootstrap   mean difference A-B with a 95% interval (cluster bootstrap when clusters are given)
  sign_flip_test     paired permutation test (random sign flips of the per-question differences)
  mcnemar_exact      exact McNemar test for pass/fail outcomes
  holm               Holm-Bonferroni adjustment when several pairs are compared
  rank_intervals     95% intervals for each system's rank (bootstrap over questions or clusters)
  agreement          percent agreement, Cohen's kappa, Scott's pi, Gwet's AC1 (nominal labels)
  ppi_mean           prediction-powered inference: judge scores on all items corrected with a human-graded subset
  calibration        expected calibration error and Brier score when systems report a confidence
  questions_needed   rough number of questions to detect a gap (McNemar, alpha 0.05, power 0.8)
"""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from typing import Hashable, Sequence

Z95 = 1.959963984540054


def mean(xs: Sequence[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _quantile(sorted_xs: list[float], q: float) -> float:
    if not sorted_xs:
        return float("nan")
    i = (len(sorted_xs) - 1) * q
    lo, hi = math.floor(i), math.ceil(i)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (i - lo)


def _groups(n: int, clusters: Sequence[Hashable] | None) -> list[list[int]]:
    """Indices grouped by cluster (each question its own group when no clusters are given)."""
    if not clusters:
        return [[i] for i in range(n)]
    g: dict = defaultdict(list)
    for i, c in enumerate(clusters):
        g[c if c not in (None, "") else f"__q{i}"].append(i)
    return list(g.values())


def _resample(groups: list[list[int]], rng: random.Random) -> list[int]:
    out: list[int] = []
    for _ in range(len(groups)):
        out.extend(groups[rng.randrange(len(groups))])
    return out


def bootstrap_mean(xs: Sequence[float], clusters: Sequence[Hashable] | None = None, n: int = 2000,
                   seed: int = 42) -> dict:
    """Mean with a 95% (cluster) bootstrap interval."""
    pairs = [(x, (clusters[i] if clusters else None)) for i, x in enumerate(xs) if x is not None]
    vals = [p[0] for p in pairs]
    if len(vals) < 2:
        return {"mean": mean(vals), "ci95": None, "n": len(vals)}
    groups = _groups(len(vals), [p[1] for p in pairs] if clusters else None)
    rng = random.Random(seed)
    means = sorted(sum(vals[i] for i in idx) / len(idx) for idx in (_resample(groups, rng) for _ in range(n)))
    return {"mean": sum(vals) / len(vals), "ci95": (_quantile(means, 0.025), _quantile(means, 0.975)),
            "n": len(vals), "clusters": len(groups)}


def _paired(a: Sequence[float | None], b: Sequence[float | None], clusters=None):
    keep = [i for i in range(min(len(a), len(b))) if a[i] is not None and b[i] is not None]
    d = [float(a[i]) - float(b[i]) for i in keep]
    cl = [clusters[i] for i in keep] if clusters else None
    return d, cl


def paired_bootstrap(a: Sequence[float | None], b: Sequence[float | None],
                     clusters: Sequence[Hashable] | None = None, n: int = 2000, seed: int = 42) -> dict:
    """Mean per-question difference a-b, 95% interval, and the share of resamples on the other side of zero
    (a two-sided bootstrap p-value). Questions missing in either system are dropped."""
    d, cl = _paired(a, b, clusters)
    if len(d) < 2:
        return {"diff": mean(d), "ci95": None, "p": None, "n": len(d)}
    groups = _groups(len(d), cl)
    rng = random.Random(seed)
    diffs = sorted(sum(d[i] for i in idx) / len(idx) for idx in (_resample(groups, rng) for _ in range(n)))
    obs = sum(d) / len(d)
    below = sum(x <= 0 for x in diffs) / n
    above = sum(x >= 0 for x in diffs) / n
    p = min(1.0, 2 * min(below, above))
    return {"diff": obs, "ci95": (_quantile(diffs, 0.025), _quantile(diffs, 0.975)), "p": p, "n": len(d),
            "clusters": len(groups)}


def sign_flip_test(a: Sequence[float | None], b: Sequence[float | None],
                   clusters: Sequence[Hashable] | None = None, n: int = 10000, seed: int = 42) -> dict:
    """Paired permutation test: under 'no difference' each question's (or cluster's) difference is equally
    likely to have either sign. Exact when there are 16 groups or fewer."""
    d, cl = _paired(a, b, clusters)
    if not d:
        return {"diff": None, "p": None, "n": 0}
    groups = _groups(len(d), cl)
    sums = [sum(d[i] for i in g) for g in groups]
    total = len(d)
    obs = abs(sum(sums))
    if len(sums) <= 16:
        hits = count = 0
        for mask in range(1 << len(sums)):
            s = sum(-v if (mask >> k) & 1 else v for k, v in enumerate(sums))
            hits += abs(s) >= obs - 1e-12
            count += 1
        p = hits / count
    else:
        rng = random.Random(seed)
        hits = sum(abs(sum(v if rng.random() < 0.5 else -v for v in sums)) >= obs - 1e-12 for _ in range(n))
        p = (hits + 1) / (n + 1)
    return {"diff": sum(d) / total, "p": p, "n": total, "clusters": len(groups)}


def _binom_two_sided(k: int, n: int) -> float:
    if n == 0:
        return 1.0
    pk = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(p for p in pk if p <= pk[k] + 1e-15))


def mcnemar_exact(a: Sequence[bool | None], b: Sequence[bool | None]) -> dict:
    """Exact McNemar test on paired pass/fail outcomes. b10 = A right and B wrong, b01 = the opposite.
    Only these discordant questions carry information."""
    pairs = [(bool(x), bool(y)) for x, y in zip(a, b) if x is not None and y is not None]
    b10 = sum(1 for x, y in pairs if x and not y)
    b01 = sum(1 for x, y in pairs if y and not x)
    return {"a_only": b10, "b_only": b01, "both": sum(1 for x, y in pairs if x and y),
            "neither": sum(1 for x, y in pairs if not x and not y), "n": len(pairs),
            "p": _binom_two_sided(min(b10, b01), b10 + b01)}


def holm(pvals: dict) -> dict:
    """Holm-Bonferroni adjusted p-values ({name: p} -> {name: adjusted p}); None stays None."""
    items = sorted(((k, p) for k, p in pvals.items() if p is not None), key=lambda kv: kv[1])
    m = len(items)
    out, running = {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    for k, p in pvals.items():
        out.setdefault(k, None)
    return out


def rank_intervals(scores: dict[str, Sequence[float | None]], clusters: Sequence[Hashable] | None = None,
                   n: int = 1000, seed: int = 42) -> dict:
    """For each system: observed rank (1 = best mean) and a 95% bootstrap interval of its rank.
    Questions where any system has no score are dropped so all systems are ranked on the same questions."""
    names = list(scores)
    if not names:
        return {}
    length = min(len(v) for v in scores.values())
    keep = [i for i in range(length) if all(scores[s][i] is not None for s in names)]
    if not keep:
        return {s: {"rank": None, "interval": None} for s in names}
    cl = [clusters[i] for i in keep] if clusters else None
    groups = _groups(len(keep), cl)
    vals = {s: [float(scores[s][i]) for i in keep] for s in names}

    def ranks(idx: list[int]) -> dict:
        means = {s: sum(vals[s][i] for i in idx) / len(idx) for s in names}
        order = sorted(names, key=lambda s: -means[s])
        return {s: order.index(s) + 1 for s in names}

    obs = ranks(list(range(len(keep))))
    rng = random.Random(seed)
    samples = [ranks(_resample(groups, rng)) for _ in range(n)]
    out = {}
    for s in names:
        rs = sorted(r[s] for r in samples)
        out[s] = {"rank": obs[s], "interval": (int(_quantile(rs, 0.025)), int(math.ceil(_quantile(rs, 0.975))))}
    return out


def agreement(a: Sequence, b: Sequence) -> dict:
    """Agreement between two raters on the same items (nominal labels such as grades 0/1/2).
    kappa (Cohen) uses each rater's own label mix; Scott's pi uses the pooled mix; Gwet's AC1 stays stable
    when one label dominates (e.g. most items approved), where kappa and pi can look low despite high
    agreement. 'within_one' is for ordinal grades."""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    if not n:
        return {"n": 0, "percent": None, "kappa": None, "scott_pi": None, "gwet_ac1": None, "within_one": None}
    po = sum(x == y for x, y in pairs) / n
    ca, cb = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    labels = sorted(set(ca) | set(cb), key=str)
    pe_k = sum((ca[l] / n) * (cb[l] / n) for l in labels)
    pooled = {l: (ca[l] + cb[l]) / (2 * n) for l in labels}
    pe_pi = sum(v * v for v in pooled.values())
    q = len(labels)
    pe_ac1 = (sum(v * (1 - v) for v in pooled.values()) / (q - 1)) if q > 1 else 1.0

    def chance(pe):
        return 1.0 if pe >= 1 else (po - pe) / (1 - pe)

    within = None
    try:
        within = sum(abs(float(x) - float(y)) <= 1 for x, y in pairs) / n
    except (TypeError, ValueError):
        pass
    return {"n": n, "percent": po, "kappa": chance(pe_k), "scott_pi": chance(pe_pi),
            "gwet_ac1": chance(pe_ac1) if q > 1 else 1.0, "within_one": within}


def ppi_mean(judge_all: Sequence[float], judge_labeled: Sequence[float], human_labeled: Sequence[float]) -> dict:
    """Prediction-powered inference for a mean (Angelopoulos et al. 2023): the judge's mean over ALL items,
    minus the judge's average error measured on the human-graded subset. Interval from the two variances.
    judge_labeled and human_labeled are the same items, in the same order, on the same 0..1 scale."""
    ja = [x for x in judge_all if x is not None]
    pairs = [(j, h) for j, h in zip(judge_labeled, human_labeled) if j is not None and h is not None]
    if not ja or len(pairs) < 2:
        return {"mean": mean(ja), "ci95": None, "n_all": len(ja), "n_labeled": len(pairs), "corrected": False}
    rect = [j - h for j, h in pairs]
    mj, mr = sum(ja) / len(ja), sum(rect) / len(rect)
    vj = sum((x - mj) ** 2 for x in ja) / max(1, len(ja) - 1)
    vr = sum((x - mr) ** 2 for x in rect) / (len(rect) - 1)
    est = mj - mr
    se = math.sqrt(vj / len(ja) + vr / len(rect))
    return {"mean": est, "ci95": (est - Z95 * se, est + Z95 * se), "judge_mean": mj, "judge_bias": mr,
            "n_all": len(ja), "n_labeled": len(rect), "corrected": True}


def calibration(conf: Sequence[float | None], correct: Sequence[bool | None], bins: int = 10) -> dict:
    """Expected calibration error (ECE) and Brier score for stated confidences in 0..1."""
    pairs = [(min(1.0, max(0.0, float(c))), bool(y)) for c, y in zip(conf, correct) if c is not None and y is not None]
    if not pairs:
        return {"n": 0, "ece": None, "brier": None, "bins": []}
    out_bins, ece = [], 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        sel = [(c, y) for c, y in pairs if lo <= c < hi or (b == bins - 1 and c == 1.0)]
        if not sel:
            continue
        avg_c = sum(c for c, _ in sel) / len(sel)
        acc = sum(y for _, y in sel) / len(sel)
        ece += len(sel) / len(pairs) * abs(avg_c - acc)
        out_bins.append({"range": (round(lo, 2), round(hi, 2)), "n": len(sel), "confidence": avg_c, "accuracy": acc})
    brier = sum((c - (1.0 if y else 0.0)) ** 2 for c, y in pairs) / len(pairs)
    return {"n": len(pairs), "ece": ece, "brier": brier, "bins": out_bins}


def questions_needed(gap: float, discordant: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Approximate number of paired questions for McNemar to detect an accuracy gap `gap` (e.g. 0.10) when a
    share `discordant` of questions is answered right by exactly one system (Connor 1987 approximation)."""
    if gap <= 0 or discordant <= 0 or gap > discordant:
        return 0
    za = Z95 if abs(alpha - 0.05) < 1e-9 else _z(1 - alpha / 2)
    zb = _z(power)
    n = (za * math.sqrt(discordant) + zb * math.sqrt(discordant - gap ** 2)) ** 2 / gap ** 2
    return int(math.ceil(n))


def _z(p: float) -> float:
    """Inverse standard normal CDF (Acklam's approximation; plenty for planning numbers)."""
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    if p < 0.02425:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - 0.02425:
        return -_z(1 - p)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)
