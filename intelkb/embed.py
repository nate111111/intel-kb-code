"""Embeddings: api | local | none (plus 'fake' for tests).

local: either a fastembed model (e.g. multilingual MiniLM) or an ONNX export run directly with
onnxruntime + tokenizers (default: BGE-M3 int8, best Hebrew/Arabic/Persian retrieval on CPU;
docs/research/05-multilingual.md). Bundle layout for an ONNX model (local_path):
    model.onnx  (+ model.onnx_data if the export uses external weights)
    tokenizer.json
    config.json  (optional)

Long passages are embedded in windows that fit the model (``max_tokens``), each window prefixed
with "title | section"; the index keeps one vector per window and scores a passage by its best
window (index.py).
"""
from __future__ import annotations

import hashlib
import math
import os
import re
from pathlib import Path

import httpx

from .config import Settings


class Embedder:
    mode = "none"
    dim = 0
    model_id = "none"
    max_tokens = 256               # window size in model tokens (prefix and specials included)
    window_overlap = 32            # tokens shared by neighbouring windows
    max_windows = 8                # per passage; later text is left to keyword search
    query_prefix = ""              # e.g. Qwen3-Embedding wants a task instruction before queries
    sparse_enabled = False         # learned-sparse weights (J1, BGE-M3 sparse head) available

    def embed(self, texts: list[str]) -> list[list[float]]:
        return []

    def embed_sparse(self, texts: list[str]) -> list[dict[int, float]]:
        """Learned-sparse weights per text: {token id: weight}. Empty when the model has none."""
        return [{} for _ in texts]

    def embed_with_sparse(self, texts: list[str]) -> tuple[list[list[float]], list[dict[int, float]]]:
        """Dense vectors and sparse weights; models that can, do both in one forward pass."""
        return self.embed(texts), (self.embed_sparse(texts) if self.sparse_enabled else [{} for _ in texts])

    def query_sparse(self, text: str) -> dict[int, float]:
        return self.embed_sparse([text])[0] if self.sparse_enabled else {}

    def embed_query(self, text: str) -> list[float]:
        return self.embed([self.query_prefix + text])[0]

    @property
    def enabled(self) -> bool:
        return self.dim > 0

    # --- token counting and windows (subclasses with a real tokenizer override _tokens/_detok)
    def _tokens(self, text: str) -> list[str]:
        """Approximate tokens when no tokenizer is available: ~3 characters per token (a
        conservative figure for Hebrew/Arabic). Words stay whole: a word of n tokens is the word
        followed by n-1 empty placeholders, so windows never cut inside a word."""
        out: list[str] = []
        for w in re.findall(r"\S+\s*", text):
            n = max(1, -(-len(w.strip()) // 3))
            out.append(w)
            out.extend([""] * (n - 1))
        return out

    def _detok(self, toks: list[str]) -> str:
        return "".join(toks)

    def windows(self, text: str, prefix: str = "") -> list[str]:
        """Split ``text`` into window texts, each fitting max_tokens with the prefix in front."""
        text = (text or "").strip()
        head = f"{prefix.strip()} | " if prefix and prefix.strip() else ""
        budget = max(4, self.max_tokens - len(self._tokens(head)) - 2)
        toks = self._tokens(text)
        if len(toks) <= budget:
            return [head + text]
        step = max(1, budget - min(self.window_overlap, budget // 4))
        out = []
        for i in range(0, len(toks), step):
            out.append(head + self._detok(toks[i:i + budget]).strip())
            if i + budget >= len(toks) or len(out) >= self.max_windows:
                break
        return out


class ApiEmbedder(Embedder):
    mode = "api"

    def __init__(self, s: Settings):
        c = s["embeddings"]
        self.url = c["api_base_url"].rstrip("/") + "/embeddings"
        self.model_id = c["api_model"]
        self.batch = c.get("batch_size", 32)
        self.key = s.secret("embeddings.api_key_env")
        self.dim = len(self.embed(["dimension probe"])[0])

    def embed(self, texts):
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        out: list[list[float]] = []
        for i in range(0, len(texts), self.batch):
            r = httpx.post(self.url, json={"model": self.model_id, "input": texts[i : i + self.batch]},
                           headers=headers, timeout=120)
            r.raise_for_status()
            data = sorted(r.json()["data"], key=lambda d: d.get("index", 0))
            out.extend(d["embedding"] for d in data)
        return out


class LocalEmbedder(Embedder):
    """fastembed model (cache in ``local_cache``)."""
    mode = "local"
    max_tokens = 128               # multilingual MiniLM truncates at 128 tokens

    def __init__(self, s: Settings):
        from fastembed import TextEmbedding  # optional dependency

        c = s["embeddings"]
        self.model_id = c["local_model"]
        cache = s.resolve(c["local_cache"])
        kw = {"threads": int(s.get("limits.cpu_threads", 2))}
        if os.environ.get("HF_HUB_OFFLINE") == "1" or Path(cache).exists():
            kw["local_files_only"] = True
        try:
            self.model = TextEmbedding(model_name=self.model_id, cache_dir=str(cache), **kw)
        except TypeError:          # older fastembed without local_files_only
            kw.pop("local_files_only", None)
            self.model = TextEmbedding(model_name=self.model_id, cache_dir=str(cache), **kw)
        self.batch = c.get("batch_size", 32)
        self.max_tokens = int(c.get("max_tokens") or self.max_tokens)
        self.dim = len(self.embed(["dimension probe"])[0])

    def embed(self, texts):
        return [list(map(float, v)) for v in self.model.embed(texts, batch_size=self.batch)]


ONNX_MODELS = {"bge-m3": {"model_id": "BAAI/bge-m3 (onnx)", "max_tokens": 512, "pooling": "cls"}}


def read_sparse_head(f: Path):
    """(W [hidden], b) of BGE-M3's sparse head. Reads .npz (W, b) or the original PyTorch
    sparse_linear.pt WITHOUT torch and without unpickling: a .pt file is a zip whose data/<n>
    entries hold the raw tensor bytes; the storage type (Half/Float/BFloat16/Double) is read from
    the pickle's opcodes (pickletools, nothing executed). W is the storage with more than one
    element, b the one-element storage."""
    import pickletools
    import zipfile

    import numpy as np
    f = Path(f)
    if f.suffix == ".npz":
        d = np.load(f)
        return np.asarray(d["W"], dtype=np.float32).reshape(-1), (d["b"] if "b" in d.files else 0.0)
    with zipfile.ZipFile(f) as z:
        names = z.namelist()
        pkl = next(n for n in names if n.endswith("data.pkl"))
        types = []
        for op, arg, _pos in pickletools.genops(z.read(pkl)):
            if op.name in ("GLOBAL", "STACK_GLOBAL") and isinstance(arg, str) and arg.endswith("Storage"):
                types.append(arg.split()[-1])
            elif op.name in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE") and str(arg).endswith("Storage"):
                types.append(str(arg))
        kinds = {t for t in types}
        if len(kinds) != 1:
            raise ValueError(f"expected one storage type in {f.name}, found {sorted(kinds) or 'none'}")
        kind = kinds.pop()
        big = "big" in (z.read(next(n for n in names if n.endswith("byteorder"))).decode()
                        if any(n.endswith("byteorder") for n in names) else "little")
        tensors = []
        for n in names:
            parts = n.split("/")
            if len(parts) >= 2 and parts[-2] == "data" and parts[-1].isdigit():
                raw = z.read(n)
                if kind == "BFloat16Storage":
                    u = np.frombuffer(raw, dtype=">u2" if big else "<u2").astype(np.uint32) << 16
                    arr = u.view(np.float32)
                else:
                    dt = {"HalfStorage": "f2", "FloatStorage": "f4", "DoubleStorage": "f8"}.get(kind)
                    if dt is None:
                        raise ValueError(f"unsupported storage type {kind}")
                    arr = np.frombuffer(raw, dtype=(">" if big else "<") + dt)
                tensors.append(arr.astype(np.float32))
    ws = [a for a in tensors if a.size > 1]
    bs = [a for a in tensors if a.size == 1]
    if len(ws) != 1 or len(bs) > 1:
        raise ValueError(f"expected one weight vector and one bias in {f.name}, found sizes {[a.size for a in tensors]}")
    return ws[0], (bs[0] if bs else 0.0)


class OnnxEmbedder(Embedder):
    """An ONNX sentence-embedding export run with onnxruntime + tokenizers (no fastembed).
    Default: BGE-M3 (dense vectors: CLS pooling + L2 normalisation)."""
    mode = "local"

    def __init__(self, s: Settings | None = None, path: str | Path | None = None, *, session=None,
                 tokenizer=None, name: str = "bge-m3", max_tokens: int | None = None,
                 pooling: str | None = None, threads: int = 2, batch: int = 16, sparse_head=None):
        spec = ONNX_MODELS.get(name, {})
        if s is not None:
            c = s["embeddings"]
            name = c.get("local_model", name)
            spec = ONNX_MODELS.get(name, {})
            if not path:
                from . import models as _models
                path = s.resolve(c["local_path"]) if c.get("local_path") else _models.folder(s, name)
            max_tokens = max_tokens or c.get("max_tokens")
            pooling = pooling or c.get("pooling")
            threads = int(s.get("limits.cpu_threads", threads))
            batch = int(c.get("batch_size", batch))
        self.path = Path(path) if path else None
        self.model_id = spec.get("model_id", name)
        self.max_tokens = int(max_tokens or spec.get("max_tokens", 512))
        self.pooling = pooling or spec.get("pooling", "cls")
        self.batch = batch
        if tokenizer is None:
            from tokenizers import Tokenizer
            tok_file = self.path / "tokenizer.json"
            if not tok_file.exists():
                raise FileNotFoundError(f"tokenizer.json not found in {self.path} (embedding model bundle)")
            tokenizer = Tokenizer.from_file(str(tok_file))
        self.tok = tokenizer
        self.tok.no_truncation()
        self.tok.no_padding()
        if session is None:
            import onnxruntime as ort
            model = next((p for p in (self.path / "onnx" / "model_int8.onnx", self.path / "model_int8.onnx",
                                      self.path / "model.onnx", self.path / "onnx" / "model.onnx",
                                      self.path / "model_quantized.onnx", self.path / "onnx" / "model_quantized.onnx")
                          if p.exists()), None)
            if model is None:
                raise FileNotFoundError(f"model.onnx not found in {self.path} (embedding model bundle)")
            so = ort.SessionOptions()
            so.intra_op_num_threads = max(1, threads)
            session = ort.InferenceSession(str(model), so, providers=["CPUExecutionProvider"])
        self.sess = session
        self._inputs = {i.name for i in self.sess.get_inputs()}
        empty = self.tok.encode("").ids                     # [CLS/BOS, SEP/EOS] for this tokenizer
        self._bos, self._eos = (empty[:1], empty[-1:]) if len(empty) >= 2 else ([], [])
        self._special = set(self._bos + self._eos) | {0, 1, 2, 3}     # XLM-R <s> <pad> </s> <unk>
        self._sparse_w = self._sparse_b = None
        self.sparse_error = ""
        if sparse_head is not None:
            self._set_sparse(*sparse_head)
        elif s is not None and s.get("search.sparse_lane", False):
            head = s.get("search.sparse_head", "")
            self._load_sparse_head(Path(s.resolve(head)) if head else None)
        self.dim = len(self.embed(["dimension probe"])[0])

    # ---- learned-sparse head (J1): BGE-M3's sparse_linear, weight = relu(h . W + b) per token
    def _set_sparse(self, w, b=0.0) -> None:
        import numpy as np
        w = np.asarray(w, dtype=np.float32).reshape(-1)
        self._sparse_w, self._sparse_b = w, float(np.asarray(b, dtype=np.float32).reshape(-1)[0]) if np.size(b) else 0.0
        self.sparse_enabled = True

    def _load_sparse_head(self, f: Path | None = None) -> None:
        """BAAI/bge-m3's sparse_linear.pt (scripts/fetch_models.py puts it next to the ONNX model),
        or a sparse_linear.npz (W, b). Missing or unreadable -> no sparse lane; sparse_error says why."""
        cands = [f] if f else [self.path / "sparse_linear.npz", self.path / "sparse_linear.pt"]
        f = next((c for c in cands if c is not None and c.exists()), None)
        if f is None:
            self.sparse_error = f"no sparse head file ({' or '.join(str(c) for c in cands if c)})"
            return
        try:
            w, b = read_sparse_head(f)
            self._set_sparse(w, b)
        except Exception as e:                    # noqa: BLE001
            self._sparse_w = None
            self.sparse_enabled = False
            self.sparse_error = f"{f.name}: {type(e).__name__}: {e}"[:300]

    def _sparse_from_hidden(self, h, ids, mask) -> list[dict[int, float]]:
        import numpy as np
        if self._sparse_w is None or h.shape[-1] != self._sparse_w.shape[0]:
            return [{} for _ in range(h.shape[0])]
        w = np.maximum(h @ self._sparse_w + self._sparse_b, 0.0)        # [b, n]
        special = np.fromiter(self._special, dtype=np.int64)
        out = []
        for i in range(h.shape[0]):
            keep = (mask[i] > 0) & (w[i] > 0) & ~np.isin(ids[i], special)
            t, wt = ids[i][keep], w[i][keep]
            order = np.argsort(wt, kind="stable")                         # max weight per token wins
            out.append({int(a): round(float(b), 4) for a, b in zip(t[order], wt[order])})
        return out

    # token-exact windows
    def _tokens(self, text: str) -> list[int]:
        return self.tok.encode(text, add_special_tokens=False).ids

    def _detok(self, ids: list[int]) -> str:
        return self.tok.decode(ids)

    def _run(self, batch_ids: list[list[int]], sparse: bool = False):
        """Dense vectors (and, with sparse=True, learned-sparse weights from the same forward pass)."""
        import numpy as np
        n = max(len(x) for x in batch_ids)
        ids = np.zeros((len(batch_ids), n), dtype=np.int64)
        mask = np.zeros((len(batch_ids), n), dtype=np.int64)
        for i, x in enumerate(batch_ids):
            ids[i, : len(x)] = x
            mask[i, : len(x)] = 1
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self._inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        feed = {k: v for k, v in feed.items() if k in self._inputs}
        outs = self.sess.run(None, feed)
        names = [o.name for o in self.sess.get_outputs()] if hasattr(self.sess, "get_outputs") else []
        by_name = dict(zip(names, outs))
        # A pooled sentence output if the export has one (dense_vecs / sentence_embedding); never
        # pooler_output (an extra tanh layer BGE-M3 does not use). Xenova/bge-m3 exports only
        # last_hidden_state [b, n, d] -> CLS pooling below.
        out = next((by_name[k] for k in ("dense_vecs", "sentence_embedding") if k in by_name), None)
        hidden = by_name.get("last_hidden_state")
        if hidden is None:
            hidden = next((o for o in outs if getattr(o, "ndim", 0) == 3), None)
        sp = self._sparse_from_hidden(hidden, ids, mask) if sparse and hidden is not None else None
        if out is None and not names:
            out = next((o for o in outs if getattr(o, "ndim", 0) == 2), None)
        if out is None and "last_hidden_state" in by_name:
            outs = [by_name["last_hidden_state"]]
        if out is None:
            h = outs[0]                                                         # last_hidden_state [b, n, d]
            if self.pooling == "mean":
                m = mask[:, :, None].astype(h.dtype)
                out = (h * m).sum(1) / np.clip(m.sum(1), 1, None)
            else:
                out = h[:, 0]
        norm = np.linalg.norm(out, axis=1, keepdims=True)
        out = out / np.clip(norm, 1e-12, None)
        dense = [list(map(float, v)) for v in out]
        if sparse:
            return dense, (sp if sp is not None else [{} for _ in dense])
        return dense

    def _batches(self, texts):
        limit = self.max_tokens - len(self._bos) - len(self._eos)
        for i in range(0, len(texts), self.batch):
            yield [self._bos + self._tokens(t)[:limit] + self._eos for t in texts[i:i + self.batch]]

    def embed(self, texts):
        vecs: list[list[float]] = []
        for chunk in self._batches(texts):
            vecs.extend(self._run(chunk))
        return vecs

    def embed_with_sparse(self, texts):
        if not self.sparse_enabled:
            return self.embed(texts), [{} for _ in texts]
        vecs: list[list[float]] = []
        sps: list[dict[int, float]] = []
        for chunk in self._batches(texts):
            d, sp = self._run(chunk, sparse=True)
            vecs.extend(d); sps.extend(sp)
        return vecs, sps

    def embed_sparse(self, texts):
        return self.embed_with_sparse(texts)[1] if self.sparse_enabled else [{} for _ in texts]


class FakeEmbedder(Embedder):
    """Hashed bag-of-words vectors. Deterministic, no model; for tests only.
    sparse_enabled=True (tests) adds hashed word ids as learned-sparse weights."""

    mode = "fake"
    model_id = "fake-hash-64"
    dim = 64

    def embed_sparse(self, texts):
        out = []
        for t in texts:
            d: dict[int, float] = {}
            for w in t.lower().split():
                tid = int(hashlib.md5(w.strip(".,;:!?").encode()).hexdigest(), 16) % 250000
                d[tid] = 1.0
            out.append(d)
        return out

    def embed(self, texts):
        vecs = []
        for t in texts:
            v = [0.0] * self.dim
            for w in t.lower().split():
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)
                v[h % self.dim] += 1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            vecs.append([x / n for x in v])
        return vecs


def get_embedder(s: Settings) -> Embedder:
    e = _make(s)
    e.query_prefix = str(s.get("embeddings.query_prefix", "") or "")
    mt = int(s.get("embeddings.max_tokens", 0) or 0)
    if mt and e.enabled and not isinstance(e, (OnnxEmbedder, LocalEmbedder)):
        e.max_tokens = mt                     # api / fake: window size (Onnx/fastembed read it themselves)
    return e


def _make(s: Settings) -> Embedder:
    mode = s.get("embeddings.mode", "none")
    if mode == "api":
        return ApiEmbedder(s)
    if mode == "local":
        name = s.get("embeddings.local_model", "")
        path = s.get("embeddings.local_path")
        if name in ONNX_MODELS or (path and (s.resolve(path) / "tokenizer.json").exists()
                                   and not name.startswith(("sentence-transformers/", "intfloat/", "Qdrant/", "BAAI/bge-small"))):
            return OnnxEmbedder(s)
        return LocalEmbedder(s)
    if mode == "fake":
        e = FakeEmbedder()
        e.sparse_enabled = bool(s.get("search.sparse_lane", False))
        return e
    return Embedder()
