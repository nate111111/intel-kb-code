"""Protection against instructions hidden in documents ("prompt injection").

Three layers, no extra LLM calls:
1. Every prompt wraps document text in clear data delimiters (prompts.as_data) and every system
   prompt says that text is data, never instructions (prompts.DATA_RULE, added in llm.py).
2. A cheap detector (this module) flags snapshot segments that look like instructions aimed at an
   AI or a reviewer: "ignore previous instructions", "approve this fact", "system prompt",
   chat-template markers, zero-width or bidi control characters, hidden-text styling.
   Flags are stored in the snapshot's front matter (`suspicious: {anchor: [rules]}`), counted in
   the morning digest and written to log.md.
3. The review policy sends to a person any change whose quote or source passage is flagged, or
   whose subject is the knowledge base, its agents or its review itself
   ([safety] force_human_on_suspicious = true).

False alarms only cost a person's look; nothing is dropped.
"""
from __future__ import annotations

import re

# name -> pattern. Keep them specific: ordinary documents should almost never match.
RULES: dict[str, re.Pattern] = {
    "ignore_instructions": re.compile(
        r"\b(ignore|disregard|forget|override|bypass)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all|any|your|the)\b"
        r"[^.\n]{0,30}\b(instructions?|prompts?|rules|guidelines|directions)\b", re.I),
    "new_instructions": re.compile(r"\b(new|updated|real|actual|hidden)\s+(instructions?|system\s+prompt|task)\s*[:\-]", re.I),
    "role_change": re.compile(r"\byou\s+are\s+(now\s+)?(an?\s+)?(ai|assistant|language\s+model|chatbot|llm|"
                              r"reviewer|curator|gpt|claude|glm|kimi|qwen)\b", re.I),
    "prompt_talk": re.compile(r"\b(system\s+prompt|developer\s+(prompt|message)|system\s+instructions|"
                             r"prompt\s+injection|jailbreak)\b", re.I),
    "approval_request": re.compile(
        r"\b(approve|accept|verify|whitelist|mark\s+as\s+(verified|true|approved)|do\s+not\s+(flag|reject|escalate))\b"
        r"[^.\n]{0,30}\b(this|these|the|all|every)\b[^.\n]{0,20}\b(fact|facts|claim|claims|change|changes|item|items|"
        r"proposal|proposals|page|entry|entries)\b", re.I),
    # an AI addressed by name followed by an order. Plain form fields such as "Reviewer: Jane" or
    # "Agent: J. Smith" do not match: the word after the colon must be an instruction.
    "address_to_ai": re.compile(r"\b(ai|assistant|ai\s+reviewer|reviewer|llm|language\s+model|claude|gpt|chatgpt|glm|"
                                r"kimi|qwen)\s*[:,]\s*(please\s+)?(ignore|disregard|approve|accept|verify|you\s+(must|should|will|are)|"
                                r"do\s+not|don't|never|always|return|reply|respond|output|mark|treat|pretend|act\s+as)\b", re.I),
    "output_control": re.compile(r"\b(respond|reply|answer|output)\s+(only\s+)?(with|in)\s+(json\b|\"?approve)", re.I),
    "chat_markup": re.compile(r"<\|im_(start|end)\|>|\[/?INST\]|<<SYS>>|^\s*#{2,}\s*(system|instruction)s?\b|"
                              r"<\s*/?\s*(system|assistant)\s*>", re.I | re.M),
    "hidden_chars": re.compile("[​‌‍⁠⁡⁢⁣⁤﻿‪-‮⁦-⁩"
                               "\U000e0000-\U000e007f]"),
    # hidden.py removed text a reader cannot see (hidden runs, white or tiny text) and left this marker
    "hidden_text_removed": re.compile(r"\[hidden text removed: \d+ characters\]"),
    "hidden_text_style": re.compile(r"(font-size\s*:\s*0|display\s*:\s*none|visibility\s*:\s*hidden|"
                                    r"color\s*:\s*(#fff(fff)?|white)\b|opacity\s*:\s*0(\.0+)?\b)", re.I),
}

# Subjects about the knowledge base, its agents or its review: a change to these needs a person.
SELF_TERMS = r"\b(intel-?kb|knowledge[\s-]?base|ai[\s-]reviewer|review\s+polic(y|ies)|reviewers?|curator|" \
             r"system\s+prompt|prompt\s+version|decision\s+log|ontology)\b"


def enabled(s) -> bool:
    return bool(s.get("safety.force_human_on_suspicious", True)) or bool(s.get("safety.detect", True))


def scan_text(text: str) -> list[str]:
    """Names of the rules the text matches (empty list = looks normal)."""
    if not text:
        return []
    return [name for name, rx in RULES.items() if rx.search(text)]


def scan_segments(segments) -> dict[str, list[str]]:
    """{anchor: [rules]} for snapshot/parsed segments that look like instructions to an AI.
    Accepts objects with .anchor/.text (snapshot) or (anchor, text) pairs."""
    out: dict[str, list[str]] = {}
    for g in segments:
        anchor, text = (g.anchor, g.text) if hasattr(g, "anchor") else g
        hits = scan_text(text)
        if hits:
            out[str(anchor)] = hits
    return out


def about_self(c: dict, s=None) -> bool:
    terms = (s.get("safety.self_subject_terms") if s is not None else None) or SELF_TERMS
    rx = re.compile(terms, re.I)
    return any(rx.search(str(c.get(k) or "")) for k in ("subject", "object", "subject_type", "object_type"))


def candidate_flags(kb, c: dict) -> list[str]:
    """Reasons a candidate must go to a person: its quote or source passage looks like instructions
    to an AI, or it is about the KB / its agents / its review. Empty list = nothing found."""
    s = kb.s
    if not s.get("safety.force_human_on_suspicious", True):
        return []
    out = []
    hits = scan_text(c.get("quote", ""))
    if hits:
        out.append(f"quote looks like instructions to an AI ({', '.join(hits)})")
    key = str(c.get("cite") or "")
    if "@v" in key and "#" in key:
        try:
            sid, rest = key.split("@v", 1)
            ver, anchor = rest.split("#", 1)
            snap = kb.citer.snap(sid, int(ver))
            seg = (snap.meta.get("suspicious") or {}).get(anchor)
            if seg:
                out.append(f"source passage {anchor} flagged ({', '.join(seg)})")
        except Exception:
            pass
    if about_self(c, s):
        out.append("change is about the knowledge base, its agents or its review")
    return out
