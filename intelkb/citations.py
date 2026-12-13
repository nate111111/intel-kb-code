"""Citation levels and footnotes for approved pages and agents' answers.

Citation level ([wiki] citation_level for generated pages, [answers] citation_level for
verify_answer):
  claim      (default) a sentence needs fact ids / citation keys only if it states a checkable
             claim: a number or date, a quote, a proper name, a known entity name or a property
             phrase from the ontology ("owned by", "depends on"). Linking and summary sentences
             that add no new claim may stay without ids.
  sentence   every sentence needs ids (the original rule)
  paragraph  every paragraph (a section's text) needs at least one id; its uncited sentences stay

Claim detection ([wiki] claim_detection): "heuristic" (deterministic, below) or "llm" (the page
writer marks each sentence with "claim": true/false; missing marks fall back to the heuristic).

Footnotes ([wiki] render = "footnotes" | "inline"): inline markers [f-…] / [doc-…] in a page body
become numbered markdown footnotes [^1] (rendered by GitLab, Gitea, GitHub and Obsidian); each
footnote names the id, the exact quote and the source, so machine-readable ids stay in the body:
  [^1]: [f-1a2b3c4d] "Payments Gateway is owned by Finance IT." (Architecture review, section 2)
"""
from __future__ import annotations

import re
from typing import Callable, Iterable

from . import mdstore

FACT_RE = re.compile(r"\[(f-[0-9a-f]{8})\]")
CITE_RE = re.compile(r"\[(doc-[0-9a-f]+@v\d+#[\w.\-]+)\]")
MARKER_RE = re.compile(r"\[((?:f-[0-9a-f]{8})|(?:doc-[0-9a-f]+@v\d+#[\w.\-]+)|(?:page:[\w/\-.]+))\]")
FOOTREF_RE = re.compile(r"\[\^(\d+)\](?!:)")
FOOTDEF_RE = re.compile(r"^\[\^(\d+)\]:\s*\[((?:f-[0-9a-f]{8})|(?:doc-[0-9a-f]+@v\d+#[\w.\-]+))\]", re.M)
LEVELS = ("claim", "sentence", "paragraph")

_QUOTE = re.compile(r"[\"“][^\"”]{8,}[\"”]")
_NUM = re.compile(r"\d")
_WORD = re.compile(r"[A-Za-zÀ-ɏ][\w'\-]*")
_PROPERTY_PHRASES = ("owned by", "owns", "depends on", "replaced by", "replaces", "managed by", "manages",
                     "located in", "reports to", "part of", "responsible for", "decided", "approved",
                     "costs", "launched", "introduced", "retired", "migrated", "contracted", "signed")
_SKIP_CAPS = {"I", "AI", "The", "This", "That", "These", "Those", "It", "A", "An"}


def level(value, default: str = "claim") -> str:
    v = str(value or default).lower()
    return v if v in LEVELS else default


def strip_markers(text: str) -> str:
    t = MARKER_RE.sub("", FOOTREF_RE.sub("", str(text)))
    return re.sub(r"\s+([.,;:])", r"\1", t).strip()


def is_claim(text: str, names: Iterable[str] = (), phrases: Iterable[str] = ()) -> bool:
    """Deterministic: does this sentence state something checkable?"""
    t = strip_markers(text)
    if not t:
        return False
    if _NUM.search(t) or _QUOTE.search(t):
        return True
    words = _WORD.findall(t)
    for w in words[1:]:
        if w[0].isupper() and w not in _SKIP_CAPS:
            return True                                    # a proper name / code / acronym mid-sentence
    if words and words[0].isupper() and len(words[0]) > 1:
        return True                                        # sentence starting with an acronym or code
    f = f" {mdstore.fold(t)} "
    for n in names:
        n = mdstore.fold(n)
        if len(n) > 2 and f" {n} " in f:
            return True
    for ph in [*_PROPERTY_PHRASES, *phrases]:
        if f" {mdstore.fold(ph)} " in f:
            return True
    return False


def keep_sentences(sentences: list[dict], lvl: str, names: Iterable[str] = (), phrases: Iterable[str] = (),
                   detection: str = "heuristic", exempt: bool = False) -> tuple[list[dict], int]:
    """Filter one section's sentences ({text, ids, claim?}) by citation level. exempt: a section
    that needs no ids (e.g. Gaps). Returns (kept, dropped count)."""
    names, phrases = list(names), list(phrases)
    if exempt:
        return [s for s in sentences if str(s.get("text", "")).strip()], 0
    lvl = level(lvl)
    kept, dropped = [], 0
    if lvl == "paragraph":
        if any(s.get("ids") for s in sentences):
            return [s for s in sentences if str(s.get("text", "")).strip()], 0
        return [], len(sentences)
    for s in sentences:
        if not str(s.get("text", "")).strip():
            dropped += 1
            continue
        if s.get("ids"):
            kept.append(s); continue
        if lvl == "sentence":
            dropped += 1; continue
        claim = s.get("claim") if detection == "llm" and isinstance(s.get("claim"), bool) else None
        if claim is None:
            claim = is_claim(s["text"], names, phrases)
        if claim:
            dropped += 1
        else:
            kept.append(s)
    return kept, dropped


def rule_text(lvl: str, detection: str = "heuristic") -> str:
    """The citation rule for page-writing prompts."""
    lvl = level(lvl)
    mark = (' Also mark each sentence "claim": true if it states something checkable (a name, number, '
            'date, owner, dependency, decision), false for linking or summary sentences.') if detection == "llm" else ""
    if lvl == "sentence":
        return "CITATION RULE: every sentence must end with the ids of the facts that support it." + mark
    if lvl == "paragraph":
        return ("CITATION RULE: every section's text must cite at least one supporting fact id; cite each "
                "sentence that states a fact." + mark)
    return ("CITATION RULE: every sentence that states something checkable (a name, number, date, owner, "
            "dependency, decision) must end with the ids of the facts that support it, and say only what "
            "those facts say. Short linking or summary sentences that add no new claim need no ids." + mark)


# ------------------------------------------------------------------ footnotes
def footnotify(body: str, describe: Callable[[str], str]) -> str:
    """Turn inline markers into numbered footnotes. Markers inside the definitions themselves,
    in code spans or in lines starting with '- `' (the 'Facts used' list) are left alone."""
    numbers: dict[str, int] = {}
    out_lines = []
    for line in body.split("\n"):
        if line.lstrip().startswith(("- `", "|", "[^")) or "`" in line:
            out_lines.append(line); continue

        def rep(m):
            key = m.group(1)
            if key not in numbers:
                numbers[key] = len(numbers) + 1
            return f"[^{numbers[key]}]"
        out_lines.append(MARKER_RE.sub(rep, line))
    if not numbers:
        return body
    defs = [f"[^{n}]: [{key}] {describe(key)}".rstrip() for key, n in sorted(numbers.items(), key=lambda kv: kv[1])]
    return "\n".join(out_lines).rstrip() + "\n\n" + "\n".join(defs) + "\n"


def footnote_map(body: str) -> dict[str, str]:
    """footnote number -> fact id or citation key (notes.py notes and the older '[^n]: [key] …' form)."""
    from .notes import footnote_keys
    return footnote_keys(body)


def ids_in(text: str, fmap: dict[str, str] | None = None) -> list[str]:
    """Fact ids and citation keys in a piece of text: inline markers plus footnote references."""
    out = MARKER_RE.findall(text) if not text.lstrip().startswith("[^") else []
    for n in FOOTREF_RE.findall(text):
        if fmap and n in fmap:
            out.append(fmap[n])
    return list(dict.fromkeys(out))


def claims(body: str) -> list[dict]:
    """Machine-readable claims of a page: [{text, fact_ids, cites}] for every sentence that cites
    something, whether rendered inline or as footnotes."""
    fmap = footnote_map(body)
    out = []
    for line in body.split("\n"):
        st = line.strip()
        if not st or st.startswith(("#", "[^", "- `", "|", "Links:")):
            continue
        for sent in re.split(r"(?<=[.!?\]])\s+(?=[A-Z0-9\"“(\u0590-\u05FF\u0600-\u06FF])", st):
            ids = ids_in(sent, fmap)
            if ids:
                out.append({"text": strip_markers(sent), "fact_ids": [i for i in ids if i.startswith("f-")],
                            "cites": [i for i in ids if i.startswith("doc-")]})
    return out


def describe_fact(store, citer=None) -> Callable[[str], str]:
    """Footnote text for a fact id or citation key: the exact quote and the source."""
    def d(key: str) -> str:
        if key.startswith("f-"):
            hit = store.find_fact(key) if store is not None else None
            if not hit:
                return ""
            ev = (hit[1].get("evidence") or [{}])[0]
            q, cite = str(ev.get("quote", "")).replace("\n", " "), ev.get("cite", "")
            src = _src_label(citer, cite)
            return (f"\"{q}\" ({src})" if q else f"({src})").strip()
        return f"({_src_label(citer, key)})"
    return d


def _src_label(citer, key: str) -> str:
    if not key:
        return ""
    if citer is None:
        return key
    try:
        info = citer.describe(key)
        lab = ", ".join(x for x in (str(info.get("title") or ""), str(info.get("label") or "")) if x)
        link = info.get("link")
        return f"{lab}: {key}" + (f" <{link}>" if link else "") if lab else key
    except Exception:
        return key
