"""Plain chunk retrieval over the corpus text cache: the 'classic RAG' baseline every system is compared to."""
from __future__ import annotations

import math
from collections import Counter

from . import util


def chunk(text: str, size: int = 1500, overlap: int = 200) -> list[tuple[int, str]]:
    """Paragraph-aware chunks of about `size` characters. Returns (start offset, text)."""
    text = text or ""
    paras, pos = [], 0
    for part in text.split("\n\n"):
        paras.append((pos, part))
        pos += len(part) + 2
    out, cur, start = [], "", 0
    for off, p in paras:
        if not p.strip():
            continue
        if cur and len(cur) + len(p) > size:
            out.append((start, cur))
            tail = cur[-overlap:] if overlap else ""
            start, cur = off - len(tail), tail
        if not cur:
            start = off
        cur = (cur + "\n\n" + p) if cur else p
        while len(cur) > size * 1.5:
            out.append((start, cur[:size]))
            start, cur = start + size - overlap, cur[size - overlap:]
    if cur.strip():
        out.append((start, cur))
    return out


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.n = len(docs)
        self.avg = (sum(len(d) for d in docs) / self.n) if self.n else 0.0
        df = Counter(t for d in docs for t in set(d))
        self.idf = {t: math.log(1 + (self.n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in docs]

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for d, tf in zip(self.docs, self.tf):
            s, dl = 0.0, len(d)
            for t in query:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / (self.avg or 1)))
            out.append(s)
        return out


class ChunkIndex:
    def __init__(self, corpus, size: int = 1500, overlap: int = 200):
        self.chunks: list[dict] = []
        for path in corpus.paths:
            for off, text in chunk(corpus.text(path), size, overlap):
                self.chunks.append({"file": path, "text": text, "locator": f"chars {off}-{off + len(text)}"})
        self.bm25 = BM25([util.tokens(c["text"]) for c in self.chunks])

    def search(self, query: str, k: int = 8) -> list[dict]:
        sc = self.bm25.scores(util.tokens(query))
        order = sorted(range(len(sc)), key=lambda i: -sc[i])[:k]
        return [{**self.chunks[i], "score": round(sc[i], 4)} for i in order if sc[i] > 0]
