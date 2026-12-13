"""Re-ranker (A3): a cross-encoder reads the question and each candidate passage together and
scores how well the passage answers it. Default model: BAAI bge-reranker-v2-m3 (Apache-2.0,
multilingual incl. Hebrew/Arabic/Persian), an int8 ONNX export run with onnxruntime on CPU.

    [search] rerank = "off" (default) | "deep" (only searches with deep=true) | "always"
             rerank_top = 30        candidates re-scored (after fusion); 20-50 is the useful range
             rerank_model = "bge-reranker-v2-m3"   (folder under offline/models) | "fake" (tests)
             rerank_min_score = 0.2 best score below this -> the search reports "low_relevance"

Whole passages are scored (J8): a passage longer than the model's window is cut into windows
and scores by its best window, never by a truncated first part. Scores are the raw
sigmoid(logit) in 0..1, comparable across searches (no per-query min-max rescaling), so a
search can say that nothing relevant was found.

Bundle layout (scripts/fetch_models.py): offline/models/reranker/ with an .onnx file
(onnx/model_int8.onnx, model_quantized.onnx or model.onnx) and tokenizer.json.
"""
from __future__ import annotations

import math
from pathlib import Path

MODEL_FILES = ("onnx/model_int8.onnx", "model_int8.onnx", "onnx/model_quantized.onnx", "model_quantized.onnx",
               "onnx/model.onnx", "model.onnx")
_LOAD_ERRORS: dict[str, str] = {}          # model folder -> why it did not load (doctor shows it)
_CACHE: dict[str, "Reranker"] = {}


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x > -60 else 0.0


class Reranker:
    """Cross-encoder scorer. `session`/`tokenizer` can be injected (tests)."""

    def __init__(self, path: str | Path | None = None, *, session=None, tokenizer=None,
                 max_tokens: int = 512, query_tokens: int = 64, threads: int = 2, batch: int = 8,
                 max_windows: int = 4):
        self.path = Path(path) if path else None
        self.max_tokens, self.query_tokens = int(max_tokens), int(query_tokens)
        self.batch, self.max_windows = int(batch), int(max_windows)
        if tokenizer is None:
            from tokenizers import Tokenizer
            tf = self.path / "tokenizer.json"
            if not tf.exists():
                raise FileNotFoundError(f"tokenizer.json not found in {self.path} (re-ranker bundle)")
            tokenizer = Tokenizer.from_file(str(tf))
        self.tok = tokenizer
        self.tok.no_truncation()
        self.tok.no_padding()
        if session is None:
            import onnxruntime as ort
            model = next((self.path / f for f in MODEL_FILES if (self.path / f).exists()), None)
            if model is None:
                found = sorted(self.path.rglob("*.onnx"))
                model = found[0] if found else None
            if model is None:
                raise FileNotFoundError(f"no .onnx model in {self.path} (re-ranker bundle)")
            so = ort.SessionOptions()
            so.intra_op_num_threads = max(1, int(threads))
            session = ort.InferenceSession(str(model), so, providers=["CPUExecutionProvider"])
        self.sess = session
        self._inputs = {i.name for i in self.sess.get_inputs()}
        empty = self.tok.encode("").ids                       # XLM-R: [<s>, </s>]
        self._bos, self._eos = (empty[:1], empty[-1:]) if len(empty) >= 2 else ([], [])
        self.model_id = f"reranker:{self.path.name if self.path else 'injected'}"

    def _ids(self, text: str) -> list[int]:
        return self.tok.encode(text, add_special_tokens=False).ids

    def _pairs(self, q: list[int], p: list[int]) -> list[list[int]]:
        """<s> query </s></s> passage-window </s> for each window of the passage (XLM-R pair layout)."""
        budget = max(8, self.max_tokens - len(q) - 2 * len(self._bos) - 3 * len(self._eos))
        if len(p) <= budget:
            wins = [p]
        else:
            step = max(1, budget - budget // 8)
            wins = [p[i:i + budget] for i in range(0, len(p), step)][: self.max_windows]
        return [self._bos + q + self._eos + self._eos + w + self._eos for w in wins]

    def _logits(self, seqs: list[list[int]]) -> list[float]:
        import numpy as np
        out: list[float] = []
        for i in range(0, len(seqs), self.batch):
            chunk = seqs[i:i + self.batch]
            n = max(len(x) for x in chunk)
            ids = np.zeros((len(chunk), n), dtype=np.int64)
            mask = np.zeros((len(chunk), n), dtype=np.int64)
            for j, x in enumerate(chunk):
                ids[j, : len(x)] = x
                mask[j, : len(x)] = 1
            feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
            feed = {k: v for k, v in feed.items() if k in self._inputs}
            res = self.sess.run(None, feed)[0]
            res = np.asarray(res, dtype=np.float32).reshape(len(chunk), -1)[:, 0]
            out.extend(float(x) for x in res)
        return out

    def score(self, query: str, texts: list[str]) -> list[float]:
        """Relevance 0..1 per text (best window)."""
        if not texts:
            return []
        q = self._ids(query)[: self.query_tokens]
        seqs, owner = [], []
        for n, t in enumerate(texts):
            for s in self._pairs(q, self._ids(t or "")):
                seqs.append(s); owner.append(n)
        best = [0.0] * len(texts)
        for n, lg in zip(owner, self._logits(seqs)):
            best[n] = max(best[n], _sigmoid(lg))
        return best


class FakeReranker:
    """Tests: share of the query's words found in the text (deterministic, no model)."""
    model_id = "reranker:fake"

    def score(self, query: str, texts: list[str]) -> list[float]:
        from . import textnorm
        qw = set(textnorm.lex_text(query).split())
        out = []
        for t in texts:
            tw = set(textnorm.lex_text(t or "").split())
            out.append(round(len(qw & tw) / len(qw), 4) if qw else 0.0)
        return out


def mode(s) -> str:
    m = str(s.get("search.rerank", "off") or "off").lower()
    return m if m in ("off", "deep", "always") else "off"


def folder_of(s) -> Path:
    from . import models
    p = s.get("search.rerank_path", "")
    return Path(s.resolve(p)) if p else models.folder(s, "reranker")


def get_reranker(s, force: bool = False):
    """The configured re-ranker, or None (off, or the model is missing: search goes on without it).
    force: load it even when [search] rerank = off (eval's fused+rerank configuration)."""
    if mode(s) == "off" and not force:
        return None
    name = str(s.get("search.rerank_model", "bge-reranker-v2-m3") or "")
    if name == "fake":
        return FakeReranker()
    folder = folder_of(s)
    key = str(folder)
    if key in _CACHE:
        return _CACHE[key]
    if key in _LOAD_ERRORS:
        return None
    try:
        r = Reranker(folder, threads=int(s.get("limits.cpu_threads", 2)),
                     max_tokens=int(s.get("search.rerank_max_tokens", 512) or 512))
    except Exception as e:                                  # missing bundle: keep searching without it
        _LOAD_ERRORS[key] = f"{type(e).__name__}: {e}"[:300]
        return None
    _CACHE[key] = r
    return r


def status(s) -> tuple[bool | None, str]:
    """(ok, detail) for doctor: None = switched off."""
    if mode(s) == "off":
        return None, "off ([search] rerank)"
    r = get_reranker(s)
    if r is None:
        folder = folder_of(s)
        return False, _LOAD_ERRORS.get(str(folder), f"not loaded from {folder}")
    return True, f"{r.model_id}, mode {mode(s)}, top {s.get('search.rerank_top', 30)}"


def best_text(row: dict) -> str:
    """Text the re-ranker reads for a hit: title + full passage (not the 1,200-character display cut)."""
    t = str(row.get("text") or "")
    title = str(row.get("title") or "")
    return f"{title}\n{t}" if title and not t.startswith(title) else t
