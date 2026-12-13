"""Long documents: oversized segments, card samples, part-by-part fact extraction.

A text with no paragraph breaks (a 10 MB log or plain-text dump) used to become ONE segment,
and cards and fact extraction then sent it as one giant prompt. Here:
  split_spans()     cuts a text at sentence ends (Hebrew, Arabic, Persian, English), else into
                    fixed windows with a small overlap; every piece is an exact slice of the text
  split_segment()   used when a snapshot is built: only a segment with a paragraph longer than
                    [ingest] max_segment_chars is cut (Word files with ordinary paragraphs are not)
  card_sample()     a bounded sample of a huge document for its card: start, evenly spaced
                    middles, end
  segment_limit()   the limit from settings ([ingest] max_segment_chars; 0 = from the model)
"""
from __future__ import annotations

import re

# Sentence ends: . ! ? and the ellipsis; Arabic/Persian question mark U+061F, Urdu/Persian full stop
# U+06D4, Hebrew sof pasuq U+05C3; closing quotes or brackets may follow. A line break also ends one.
SENT_END = re.compile(r"[.!?…؟۔׃]+[\"'”’»״)\]]*(?=\s)|\n")
_PARA = re.compile(r"\n[ \t\r\f\v]*\n\s*")
PART_LABEL = re.compile(r", part \d+ of \d+$")
DEFAULT_LIMIT = 6000


def segment_limit(s) -> int:
    """[ingest] max_segment_chars; 0 = from the model: a quarter of [llm] context_tokens
    (about 3.5 characters per token), kept between 2000 and 24000."""
    try:
        v = int(s.get("ingest.max_segment_chars", DEFAULT_LIMIT) or 0) if s is not None else DEFAULT_LIMIT
    except (TypeError, ValueError):
        v = DEFAULT_LIMIT
    if v > 0:
        return max(500, v)
    try:
        ctx = int(s.get("llm.context_tokens", 32768) or 32768)
    except (TypeError, ValueError):
        ctx = 32768
    return max(2000, min(24000, int(ctx * 3.5 / 4)))


def _windows(text: str, a: int, b: int, size: int, overlap: int) -> list[tuple[int, int]]:
    """Fixed windows over text[a:b] with `overlap` characters repeated; a cut prefers a space
    in the last fifth of the window."""
    out = []
    step_min = max(1, size - overlap)
    i = a
    while i < b:
        end = min(b, i + size)
        if end < b:
            sp = text.rfind(" ", i + int(size * 0.8), end)
            if sp > i:
                end = sp
        out.append((i, end))
        if end >= b:
            break
        i = max(i + 1, end - overlap) if end - i > overlap else i + step_min
    return out


def _units(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """(start, end) of paragraphs; a paragraph longer than size -> sentences; a sentence longer
    than size -> windows."""
    units: list[tuple[int, int]] = []
    pos = 0
    paras = []
    for m in _PARA.finditer(text):
        paras.append((pos, m.start()))
        pos = m.end()
    paras.append((pos, len(text)))
    for a, b in paras:
        if b <= a:
            continue
        if b - a <= size:
            units.append((a, b))
            continue
        s = a
        for m in SENT_END.finditer(text, a, b):
            e = m.end()
            if e - s > size:
                units += _windows(text, s, e, size, overlap)
            elif e > s:
                units.append((s, e))
            s = e
        if s < b:
            units += _windows(text, s, b, size, overlap) if b - s > size else [(s, b)]
    return units


def split_spans(text: str, size: int = DEFAULT_LIMIT, overlap: int = 200) -> list[tuple[int, int]]:
    """Pieces of at most `size` characters as (start, end) offsets into text; text[start:end] is an
    exact slice (whitespace at the edges trimmed). Paragraphs and sentences are packed together;
    only a run without any sentence end is cut into windows, which overlap by `overlap`."""
    size = max(50, int(size))
    overlap = max(0, min(int(overlap), size // 4))
    if len(text) <= size:
        return [(0, len(text))] if text.strip() else []
    out: list[tuple[int, int]] = []
    cur_a = cur_b = None
    for a, b in _units(text, size, overlap):
        if cur_a is None:
            cur_a, cur_b = a, b
        elif b - cur_a <= size and a >= cur_b - overlap:
            cur_b = max(cur_b, b)
        else:
            out.append((cur_a, cur_b))
            cur_a, cur_b = a, b
    if cur_a is not None:
        out.append((cur_a, cur_b))
    trimmed = []
    for a, b in out:
        piece = text[a:b]
        lead = len(piece) - len(piece.lstrip())
        tail = len(piece) - len(piece.rstrip())
        if b - tail > a + lead:
            trimmed.append((a + lead, b - tail))
    return trimmed


def split_text(text: str, size: int = DEFAULT_LIMIT, overlap: int = 200) -> list[str]:
    return [text[a:b] for a, b in split_spans(text, size, overlap)]


def needs_split(text: str, limit: int) -> bool:
    """True for a segment longer than limit with at least one paragraph longer than limit (a dump
    without blank lines). A long Word section made of ordinary paragraphs is left as it is."""
    if len(text) <= limit:
        return False
    pos = 0
    for m in _PARA.finditer(text):
        if m.start() - pos > limit:
            return True
        pos = m.end()
    return len(text) - pos > limit


def split_segment(text: str, limit: int, overlap: int = 200) -> list[str]:
    """The pieces a parsed segment becomes in the snapshot: [text] unless needs_split()."""
    if not needs_split(text, limit):
        return [text]
    return split_text(text, limit, overlap) or [text]


def base_label(label: str) -> str:
    """'body, part 3 of 120' -> 'body' (outline, card)."""
    return PART_LABEL.sub("", label or "")


# ------------------------------------------------------------------ card sample
def _start_at_sentence(text: str, i: int, look: int = 400) -> int:
    """The first sentence start at or after i (within `look` characters), else i."""
    if i <= 0:
        return 0
    m = SENT_END.search(text, i, min(len(text), i + look))
    if m:
        j = m.end()
        while j < len(text) and text[j].isspace():
            j += 1
        return j
    return i


def card_sample(segments, budget: int, middles: int = 8) -> tuple[str, dict]:
    """A bounded sample of a long document for its card: the start (a quarter of budget), `middles`
    evenly spaced pieces of the middle (half), the end (a quarter). Each piece is an exact slice of
    its segment, headed by [anchor] (label). Returns (text, info)."""
    segs = [g for g in segments if getattr(g, "kind", "text") != "vision" and g.text]
    total = sum(len(g.text) for g in segs)
    head_n, tail_n = budget // 4, budget // 4
    per = max(200, (budget - head_n - tail_n) // max(1, middles))
    pieces: list[tuple[int, int, int]] = []          # (segment index, start, end)

    def take_forward(start_seg: int, n: int):
        k = start_seg
        while n > 0 and k < len(segs):
            t = segs[k].text
            pieces.append((k, 0, min(len(t), n)))
            n -= len(t) + 2
            k += 1

    take_forward(0, head_n)
    head_end = pieces[-1] if pieces else (0, 0, 0)
    tail: list[tuple[int, int, int]] = []
    n, k = tail_n, len(segs) - 1
    while n > 0 and k >= 0:
        t = segs[k].text
        a = max(0, len(t) - n)
        if a:
            a = _start_at_sentence(t, a)
        tail.insert(0, (k, a, len(t)))
        n -= len(t) + 2
        k -= 1
    offs, acc = [], 0
    for g in segs:
        offs.append(acc)
        acc += len(g.text)
    lo = offs[head_end[0]] + head_end[2] if segs else 0
    hi = (offs[tail[0][0]] + tail[0][1]) if tail else total
    mids = []
    if hi - lo > per:
        import bisect
        for i in range(1, middles + 1):
            pos = lo + (hi - lo) * i // (middles + 1)
            k = max(0, bisect.bisect_right(offs, pos) - 1)
            t = segs[k].text
            a = _start_at_sentence(t, pos - offs[k])
            mids.append((k, a, min(len(t), a + per)))
    out, last = [], None
    for k, a, b in pieces + mids + tail:
        if (k, a, b) == last or b <= a:
            continue
        if last is not None and not (k == last[0] and a <= last[2]) and k != last[0] + 1:
            out.append("[...]")
        g = segs[k]
        out.append(f"[{g.anchor}] ({g.label})\n{g.text[a:b].strip()}")
        last = (k, a, b)
    info = {"sampled": True, "total_chars": total, "sample_chars": sum(b - a for _, a, b in pieces + mids + tail),
            "segments": len(segs)}
    return "\n\n".join(out), info
