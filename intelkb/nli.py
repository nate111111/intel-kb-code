"""Claim checker: does a premise (a quote) entail a hypothesis (a fact or a cited sentence)?

The default model is Vectara's HHEM-2.1-Open (Apache-2.0, ~0.1B, Flan-T5-base): it scores a
(premise, hypothesis) pair 0-1 on CPU in well under a second. It is loaded from the offline bundle
([meaning] model_path) with transformers. HHEM ships its own model class as Python files inside the
model folder; intelkb does not run them: it rebuilds the same model from transformers' own
T5ForTokenClassification and HHEM's weights (works on transformers 4.x and 5.x, no model-folder code
executed; `[meaning] hhem_impl = "native" | "remote_code"`). Nothing is downloaded.
Layout: <model_path>/model (weights + HHEM code) and <model_path>/flan-t5-base (its config and
tokenizer), as scripts/fetch_models.py writes them; model_path defaults to the bundle's hhem folder.

Used for
  - every extracted fact: premise = the quote with a little surrounding text, hypothesis = the fact
    as a sentence -> fact["meaning_score"]; below the threshold the AI reviewer may not approve it;
  - cited sentences of approved pages and findings (review.meaning_check): premise = the quotes of
    the cited facts, hypothesis = the sentence.

[meaning] engine = "hhem" (default: falls back to the LLM check when the model is missing) | "llm" |
"off". The threshold must be calibrated on your own labelled pairs: `intelkb calibrate-meaning`.
Known weakness (research report 02): checkers accept unsupported claims that copy the quote's wording
closely, e.g. a flipped negation or number. The calibration set must contain such cases.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Iterable, Protocol

_CACHE: dict[str, object] = {}
_OVERRIDE: list = []          # tests: set_scorer()


class Scorer(Protocol):
    name: str

    def score(self, pairs: list[tuple[str, str]]) -> list[float]: ...


# HHEM-2.1-Open's own model code (modeling_hhem_v2.py, Apache-2.0, Vectara) wraps a Flan-T5
# T5ForTokenClassification with two labels and reads the first token's logits of a fixed prompt.
# We rebuild exactly that from transformers' own classes and HHEM's weights, instead of running
# its remote code: it works on transformers 4.x and 5.x, and no Python from a model folder is
# executed (safer). The prompt is read from HHEM's config.json or code; this is the fallback.
HHEM_PROMPT = "<pad> Determine if the hypothesis is true given the premise?\n\nPremise: {text1}\n\nHypothesis: {text2}"


def _hhem_prompt(mdir: Path) -> str:
    import json
    cfg = mdir / "config.json"
    try:
        p = json.loads(cfg.read_text(encoding="utf-8")).get("prompt")
        if isinstance(p, str) and "{text1}" in p and "{text2}" in p:
            return p
    except Exception:
        pass
    for f in ("configuration_hhem_v2.py", "modeling_hhem_v2.py"):
        try:
            src = (mdir / f).read_text(encoding="utf-8")
        except Exception:
            continue
        m = re.search(r"prompt\s*[:=]\s*(?:str\s*=\s*)?([\"'])(.*?\{text1\}.*?\{text2\}.*?)\1", src, re.S)
        if m:
            return m.group(2).encode("utf-8").decode("unicode_escape")
    return HHEM_PROMPT


class HHEMScorer:
    """HHEM-2.1-Open on CPU. impl "native" (default): transformers' T5ForTokenClassification + HHEM's
    safetensors weights; impl "remote_code": HHEM's own code via trust_remote_code (4.x era)."""
    name = "hhem-2.1-open"

    def __init__(self, path: Path, threads: int = 2, batch: int = 16, impl: str = "native"):
        import torch

        torch.set_num_threads(max(1, int(threads)))
        self.batch = batch
        mdir, found = _layout(Path(path))
        self.impl = impl
        if impl == "remote_code":
            from transformers import AutoModelForSequenceClassification
            kw = {"foundation": str(found)} if found is not None else {}
            self.model = AutoModelForSequenceClassification.from_pretrained(
                str(mdir), trust_remote_code=True, local_files_only=True, **kw)
            self.model.eval()
            return
        if found is None:
            raise FileNotFoundError(f"flan-t5-base tokenizer/config not found next to {mdir}")
        from transformers import AutoTokenizer, T5Config, T5ForTokenClassification

        weights = sorted(mdir.glob("*.safetensors"))
        if not weights:
            raise FileNotFoundError(f"no .safetensors weights in {mdir}")
        from safetensors.torch import load_file
        state: dict = {}
        for w in weights:
            state.update(load_file(str(w)))
        state = {(k[3:] if k.startswith("t5.") else k): v for k, v in state.items()}
        cfg = T5Config.from_pretrained(str(found), local_files_only=True)
        cfg.num_labels = 2
        model = T5ForTokenClassification(cfg)
        missing, unexpected = model.load_state_dict(state, strict=False)
        tied = {"transformer.encoder.embed_tokens.weight", "transformer.shared.weight"}
        bad_missing = [k for k in missing if k not in tied]
        if bad_missing or unexpected:
            raise RuntimeError(f"HHEM weights do not match T5ForTokenClassification: "
                               f"missing {bad_missing[:5]}, unexpected {list(unexpected)[:5]}")
        if "transformer.encoder.embed_tokens.weight" in missing:
            model.transformer.encoder.embed_tokens = model.transformer.shared
        elif "transformer.shared.weight" in missing:
            model.transformer.shared = model.transformer.encoder.embed_tokens
        model.eval()
        self.model = model
        self.tokenizer = AutoTokenizer.from_pretrained(str(found), local_files_only=True)
        self.prompt = _hhem_prompt(mdir)

    def _predict(self, pairs: list[tuple[str, str]]):
        import torch
        texts = [self.prompt.format(text1=p, text2=h) for p, h in pairs]
        inputs = self.tokenizer(texts, return_tensors="pt", padding=True, truncation=True, max_length=2048)
        logits = self.model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"]).logits
        return torch.softmax(logits[:, 0, :], dim=-1)[:, 1]

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        import torch

        out: list[float] = []
        with torch.no_grad():
            for i in range(0, len(pairs), self.batch):
                chunk = pairs[i: i + self.batch]
                res = self.model.predict(chunk) if self.impl == "remote_code" else self._predict(chunk)
                out += [float(x) for x in (res.tolist() if hasattr(res, "tolist") else res)]
        return out


def smoke_test(path: Path, threads: int = 2, impl: str = "native") -> dict:
    """Load HHEM and score a supported pair and its negation. Used by the build's offline model check
    and by doctor: {ok, supported, negated, impl, error}."""
    try:
        sc = HHEMScorer(Path(path), threads, impl=impl)
        sup, neg = sc.score([
            ("The Payments Gateway is owned by Finance IT since March 2026.",
             "Finance IT owns the Payments Gateway."),
            ("The Payments Gateway is owned by Finance IT since March 2026.",
             "Finance IT does not own the Payments Gateway."),
        ])
        return {"ok": sup > neg, "supported": round(sup, 3), "negated": round(neg, 3), "impl": impl,
                "error": None if sup > neg else "supported pair did not score above its negation"}
    except Exception as e:
        return {"ok": False, "supported": None, "negated": None, "impl": impl,
                "error": f"{type(e).__name__}: {e}"[:300]}


_NEG = re.compile(r"\b(not|no|never|none|without|neither|nor|לא|אין|אינו|אינה|ليس|لا|لم|نه|نیست)\b", re.I)
_NUM = re.compile(r"\d+(?:[.,]\d+)?")
_WORD = re.compile(r"\w+", re.U)


class FakeScorer:
    """Deterministic stand-in for tests and dry runs: token overlap, and 0.05 when the hypothesis has
    a number the premise lacks or its negation differs from the premise (the classic near-copy errors)."""
    name = "fake-nli"

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        out = []
        for prem, hyp in pairs:
            p, h = prem.lower(), hyp.lower()
            if set(_NUM.findall(h)) - set(_NUM.findall(p)):
                out.append(0.05); continue
            if _NEG.search(h) and not _NEG.search(p):
                out.append(0.05); continue
            negated = [set(_WORD.findall(m.group(1))) for m in re.finditer(
                r"(?:\b(?:not|no|never|without)\b|לא|אין)\s+([^.;,]+)", p)]
            hset = set(_WORD.findall(h))
            if not _NEG.search(h) and any(n and len(n & hset) >= max(2, 0.6 * len(n)) for n in negated):
                out.append(0.05); continue
            hw = [w for w in _WORD.findall(h) if len(w) > 2]
            pw = set(_WORD.findall(p))
            out.append(round(sum(w in pw for w in hw) / max(1, len(hw)), 3))
        return out


def set_scorer(scorer) -> None:
    """Tests: force a scorer (None to clear)."""
    _OVERRIDE[:] = [scorer] if scorer is not None else []


def _layout(base: Path) -> tuple[Path, Path | None]:
    """Bundle layout (scripts/fetch_models.py): <base>/model (HHEM weights + its code) and
    <base>/flan-t5-base (tokenizer). A flat folder with <base>/foundation also works."""
    mdir = base / "model" if (base / "model").is_dir() else base
    for tok in (base / "flan-t5-base", mdir / "foundation", base / "foundation"):
        if tok.is_dir():
            return mdir, tok
    return mdir, None


def model_path(s) -> Path:
    p = s.get("meaning.model_path")
    if p:
        return s.resolve(p)
    from . import models as _models
    return _models.folder(s, "hhem")


def model_available(s) -> bool:
    p, _ = _layout(model_path(s))
    return p.is_dir() and (any(p.glob("*.safetensors")) or (p / "pytorch_model.bin").exists())


def engine(s) -> str:
    """Effective engine: hhem | fake | llm | off."""
    if _OVERRIDE:
        return "fake" if isinstance(_OVERRIDE[0], FakeScorer) else "hhem"
    e = str(s.get("meaning.engine", "hhem"))
    if e == "off":
        return "off"
    if e == "fake":
        return "fake"
    if e == "hhem":
        if not model_available(s):
            return "llm"
        return "hhem" if get_scorer(s, _engine="hhem") is not None else "llm"   # load failed -> LLM check
    return "llm"


def get_scorer(s, _engine: str | None = None):
    """The NLI scorer, or None when the engine is llm/off or the model cannot be loaded."""
    if _OVERRIDE:
        return _OVERRIDE[0]
    e = _engine or engine(s)
    if e == "fake":
        return FakeScorer()
    if e != "hhem":
        return None
    key = str(model_path(s))
    if key not in _CACHE:
        try:
            _CACHE[key] = HHEMScorer(model_path(s), int(s.get("limits.cpu_threads", 2)),
                                     impl=str(s.get("meaning.hhem_impl", "native")))
        except Exception as ex:                     # missing torch/transformers, broken files
            _CACHE[key] = ex
    obj = _CACHE[key]
    return None if isinstance(obj, Exception) else obj


def load_error(s) -> str | None:
    obj = _CACHE.get(str(model_path(s)))
    return f"{type(obj).__name__}: {obj}"[:200] if isinstance(obj, Exception) else None


def threshold(s) -> float:
    return float(s.get("meaning.threshold", 0.5))


def fact_hypothesis(c: dict) -> str:
    """A candidate or fact as one plain sentence: 'Core Banking owned by Finance IT.'"""
    obj = c.get("object", c.get("value", ""))
    return f"{c.get('subject', '')} {str(c.get('property', '')).replace('_', ' ')} {obj}.".strip()


def premise(quote: str, segment_text: str | None, window: int = 300) -> str:
    """The quote with up to `window` characters of its segment on each side (pronouns, context)."""
    if not segment_text:
        return quote
    i = segment_text.find(quote)
    if i < 0:
        return quote
    return segment_text[max(0, i - window): i + len(quote) + window]


# ------------------------------------------------------------------ calibration
def calibrate(rows: Iterable[dict], scorer=None) -> dict:
    """rows: {premise, hypothesis, label (1 = supported, 0 = not supported), optional score}.
    Picks the threshold whose predicted share of unsupported items is closest to the true share
    (least bias in the estimated error rate; research report 02), ties broken by balanced accuracy.
    Reports precision/recall of catching unsupported items at that threshold and at 0.5."""
    rows = [dict(r) for r in rows]
    need = [r for r in rows if r.get("score") in (None, "")]
    if need:
        if scorer is None:
            raise ValueError("rows without a score and no scorer available")
        for r, sc in zip(need, scorer.score([(r["premise"], r["hypothesis"]) for r in need])):
            r["score"] = sc
    data = [(float(r["score"]), int(str(r["label"]).strip() in ("1", "true", "True", "supported"))) for r in rows]
    if not data:
        raise ValueError("no rows")
    true_bad = sum(1 for _, y in data if y == 0) / len(data)

    def stats(t: float) -> dict:
        tp = sum(1 for sc, y in data if sc < t and y == 0)     # flagged and really unsupported
        fp = sum(1 for sc, y in data if sc < t and y == 1)
        fn = sum(1 for sc, y in data if sc >= t and y == 0)
        tn = sum(1 for sc, y in data if sc >= t and y == 1)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        spec = tn / (tn + fp) if tn + fp else 0.0
        return {"threshold": round(t, 3), "flagged_share": round((tp + fp) / len(data), 3),
                "precision_unsupported": round(prec, 3), "recall_unsupported": round(rec, 3),
                "balanced_accuracy": round((rec + spec) / 2, 3)}

    cands = sorted({round(sc, 3) for sc, _ in data} | {0.5}) + [1.001]
    best = min(cands, key=lambda t: (abs(stats(t)["flagged_share"] - true_bad), -stats(t)["balanced_accuracy"]))
    return {"items": len(data), "true_unsupported_share": round(true_bad, 3), "chosen": stats(best),
            "at_0.5": stats(0.5)}


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
