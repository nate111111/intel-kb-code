"""Document cards: an LLM-written retrieval summary per source, stored at cards/<source_id>.md."""
from __future__ import annotations

import random
import re
from pathlib import Path

from . import mdstore, prompts
from .llm import LLM
from .ontology import Ontology
from .sources import Snapshot


def _groups(snap: Snapshot, max_chars: int) -> list[str]:
    groups, cur, size = [], [], 0
    for g in snap.segments:
        piece = f"[{g.anchor}] ({g.label})\n{g.text}"
        if cur and size + len(piece) > max_chars:
            groups.append("\n\n".join(cur)); cur, size = [], 0
        cur.append(piece); size += len(piece)
    if cur:
        groups.append("\n\n".join(cur))
    return groups


def generate(llm: LLM, snap: Snapshot, onto: Ontology, max_chars: int = 60000,
             section_threshold: int = 40000) -> dict:
    from . import language
    langs = language.card_langs(snap.text)            # [language] output: he | en | mixed | both
    card_system = prompts.CARD_SYSTEM + "\n" + language.card_instruction(langs)
    header = f"ONTOLOGY:\n{onto.prompt_text()}\n\nDOCUMENT TITLE: {snap.meta.get('title')}\n"
    s = getattr(llm, "settings", None)
    try:
        sample_over = int(s.get("cards.sample_over_chars", 200000) or 0) if s is not None else 200000
    except (TypeError, ValueError):
        sample_over = 200000
    total = sum(len(g.text) for g in snap.segments)
    if sample_over and total > sample_over:
        # a huge document (longdoc.py): one card call on a bounded sample plus the outline, never the whole text
        from .longdoc import card_sample
        budget = max(4000, min(max_chars, section_threshold))
        heads = outline(snap, int(s.get("cards.outline_max", 40)) if s is not None else 40)
        sample, info = card_sample(snap.segments, budget)
        card = llm.json("card", card_system, header
                        + (f"OUTLINE (section headings): {'; '.join(heads)}\n" if heads else "")
                        + f"NOTE: a long document ({total} characters in {info['segments']} parts); the text below is "
                          "a sample: its start, evenly spaced pieces of the middle ([...] marks a gap) and its end.\n"
                        + "TEXT:\n" + prompts.as_data("document text", sample))
        if isinstance(card, dict):
            card["written_in"] = langs
            card["sampled"] = {"total_chars": total, "sample_chars": info["sample_chars"]}
            finish(card, snap, llm)
        return card
    groups = _groups(snap, min(max_chars, section_threshold))
    if len(groups) == 1:
        card = llm.json("card", card_system, header + "TEXT:\n" + prompts.as_data("document text", groups[0]))
    else:
        parts = [llm.json("section_summary", prompts.SECTION_SYSTEM, "TEXT:\n" + prompts.as_data("document part", g)) for g in groups]
        joined = "\n\n".join(f"PART {i + 1}: {p.get('summary', '')}\nKeywords: {', '.join(p.get('keywords', []))}"
                             for i, p in enumerate(parts))
        card = llm.json("card", card_system, header + "TEXT (summaries of the document's parts):\n"
                        + prompts.as_data("summaries of the document's parts", joined))
        card["section_cards"] = parts
    if isinstance(card, dict):
        card["written_in"] = langs
        finish(card, snap, llm)
    return card


# ------------------------------------------------------------------ better cards (research D5)
def outline(snap: Snapshot, limit: int = 40) -> list[str]:
    """Section headings in reading order, from the parser's section labels (no model call)."""
    from .longdoc import base_label
    out: list[str] = []
    for g in snap.segments:
        lab = base_label(str(getattr(g, "label", "") or "").strip())
        if lab and g.kind != "vision" and lab not in out:
            out.append(lab)
        if len(out) >= limit:
            break
    return out


def _find_quote(quote: str, snap: Snapshot, anchor: str | None) -> str | None:
    """The anchor of the segment that contains the quote (the given anchor first), else None."""
    from .facts import snap_quote
    q = mdstore.fold(quote or "")
    if len(q) < 8:
        return None
    segs = [g for g in snap.segments if g.kind != "vision"]
    segs.sort(key=lambda g: g.anchor != anchor)
    for g in segs:
        if q in mdstore.fold(g.text):
            return g.anchor
    for g in segs[:80]:
        if snap_quote(quote, g.text, 95):
            return g.anchor
    return None


def verify_questions(card: dict, snap: Snapshot, llm: LLM | None = None, mode: str = "quote",
                     max_q: int = 10) -> None:
    """Keep only generated questions that the document verifiably answers, tied to their section.
    quote: the answering quote must be in the document (its segment becomes the question's anchor).
    llm: as quote, then one extra call checks that each passage really answers its question.
    none: keep every question unchecked. Sets questions_answered (strings, as before), questions
    ([{question, anchor, section}]) and questions_dropped (how many were removed)."""
    raw = [q for q in card.get("questions") or [] if isinstance(q, dict) and q.get("question")]
    raw += [{"question": q} for q in card.get("questions_answered") or [] if isinstance(q, str)
            and not any(q == r["question"] for r in raw)]
    labels = {g.anchor: (getattr(g, "label", "") or "") for g in snap.segments}
    texts = {g.anchor: g.text for g in snap.segments}
    kept, dropped = [], 0
    for q in raw:
        if mode == "none":
            kept.append({"question": str(q["question"]), "anchor": q.get("anchor")})
            continue
        anc = _find_quote(str(q.get("quote") or ""), snap, q.get("anchor"))
        if anc is None:
            dropped += 1
            continue
        kept.append({"question": str(q["question"]), "anchor": anc, "section": labels.get(anc, "")})
    if mode == "llm" and kept and llm is not None:
        lines = [f"{n}. QUESTION: {q['question']}\n   PASSAGE: {texts.get(q['anchor'], '')[:1200]}"
                 for n, q in enumerate(kept, 1)]
        try:
            ans = llm.json("card_questions", prompts.CARD_QUESTIONS_SYSTEM,
                           prompts.as_data("questions and passages", "\n".join(lines)))
            bad = {int(c.get("n")) for c in (ans.get("checks") or []) if isinstance(c, dict)
                   and c.get("answerable") is False}
        except Exception as e:
            from .llm import BudgetExceeded
            if isinstance(e, BudgetExceeded):
                raise
            bad = set()
        dropped += len(bad)
        kept = [q for n, q in enumerate(kept, 1) if n not in bad]
    seen, uniq = set(), []
    for q in kept:
        k = mdstore.fold(q["question"])
        if k not in seen:
            seen.add(k)
            uniq.append({k2: v for k2, v in q.items() if v})
    card["questions"] = uniq[:max_q]
    card["questions_answered"] = [q["question"] for q in card["questions"]]
    card["questions_dropped"] = dropped


def finish(card: dict, snap: Snapshot, llm: LLM | None = None) -> dict:
    """D5 extras on a generated card: verified questions, outline, scope line."""
    s = getattr(llm, "settings", None)
    get = (lambda k, d: s.get(k, d)) if s is not None else (lambda k, d: d)
    verify_questions(card, snap, llm, str(get("cards.verify_questions", "quote")), int(get("cards.max_questions", 10)))
    card["outline"] = outline(snap, int(get("cards.outline_max", 40)))
    return card


def link_entities(card: dict, store, merge: int = 92, review: int = 80) -> int:
    """Give each card entity the id of the KB entity it names (exact or near-exact name match only).
    Returns how many were linked."""
    n = 0
    for e in card.get("entities") or []:
        if not isinstance(e, dict) or not e.get("name"):
            continue
        try:
            res = store.resolve(str(e["name"]), e.get("type"), merge, review)
        except Exception:
            continue
        if res.get("match"):
            e["id"] = res["match"]
            n += 1
        else:
            e.pop("id", None)
    return n


def check(card: dict, snap: Snapshot, onto: Ontology) -> list[str]:
    """Reasons to flag a card for human review."""
    flags = []
    if not onto.is_class(str(card.get("doc_type", ""))):
        flags.append(f"doc_type '{card.get('doc_type')}' not in ontology")
    for e in card.get("entities") or []:
        if isinstance(e, dict) and e.get("type") and not onto.is_class(e["type"]):
            flags.append(f"entity type '{e['type']}' not in ontology")
            break
    text = mdstore.fold(snap.text)
    kws = [k for k in card.get("keywords") or [] if isinstance(k, str)]
    present = [k for k in kws if mdstore.fold(k) and mdstore.fold(k) in text]
    if kws and len(present) / len(kws) < 0.4:
        flags.append(f"only {len(present)}/{len(kws)} keywords appear in the text")
    if not card.get("summary") or len(str(card.get("summary"))) < 40:
        flags.append("summary missing or too short")
    if card.get("ontology_suggestions"):
        flags.append("has ontology suggestions")
    return flags


def save(repo: Path, snap: Snapshot, card: dict, flags: list[str], stamp: dict, review: str,
         sample_rate: float) -> Path:
    status = "draft"
    if review == "all" or (flags and review in ("flagged", "flagged_plus_sample")):
        status = "flagged"
    elif review == "flagged_plus_sample" and random.random() < sample_rate:
        status = "sample_review"
    meta = {"source_id": snap.source_id, "version": snap.version, "card_status": status,
            "flags": flags, "generated_by": stamp}
    meta.update({k: card.get(k) for k in ("title", "doc_type", "summary", "key_points", "keywords", "entities",
                                          "questions_answered", "date", "language", "aliases",
                                          "ontology_suggestions", "written_in", "scope", "not_covered",
                                          "owner", "doc_version", "outline", "questions", "questions_dropped",
                                          "sampled")
                 if card.get(k) is not None})
    for k, v in card.items():                 # [language] both: summary_en, key_points_en, ...
        if re.match(r"^(summary|key_points|questions_answered)_(he|en|ar|fa)$", str(k)) and v:
            meta[k] = v
    body = [f"# {card.get('title') or snap.meta.get('title')}", "", str(card.get("summary", "")), ""]
    if card.get("scope") or card.get("not_covered"):
        body += [f"Scope: {card.get('scope') or '-'}" + (f" Not covered: {card['not_covered']}"
                                                          if card.get("not_covered") else ""), ""]
    if card.get("key_points"):
        body += ["## Key points", ""] + [f"- {k}" for k in card["key_points"]] + [""]
    if card.get("questions"):
        body += ["## Questions this answers", ""] + [
            f"- {q['question']}" + (f" (section: {q['section']}, `{q['anchor']}`)" if q.get("section") else
                                    (f" (`{q['anchor']}`)" if q.get("anchor") else ""))
            for q in card["questions"]] + [""]
    elif card.get("questions_answered"):
        body += ["## Questions this answers", ""] + [f"- {q}" for q in card["questions_answered"]] + [""]
    for lang in [x for x in (card.get("written_in") or [])[1:]]:
        if card.get(f"summary_{lang}"):
            from .language import NAMES
            body += [f"## {NAMES.get(lang, lang)}", "", str(card[f"summary_{lang}"]), ""]
            if card.get(f"key_points_{lang}"):
                body += [f"- {k}" for k in card[f"key_points_{lang}"]] + [""]
    body += [f"Source: `{snap.source_id}@v{snap.version}`. This card is an AI summary for retrieval; "
             "cite the source, not the card."]
    path = repo / "cards" / f"{snap.source_id}.md"
    mdstore.write(path, meta, "\n".join(body))
    return path


def load(repo: Path, source_id: str) -> dict | None:
    p = repo / "cards" / f"{source_id}.md"
    return mdstore.read(p)[0] if p.exists() else None
