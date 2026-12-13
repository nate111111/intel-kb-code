"""JSON schemas of the structured LLM jobs, and a small validator.

Sent as response_format (json_schema) when the endpoint supports it ([llm] structured_output),
and always used to check the reply: a reply that does not fit gets one repair attempt, then it is
quarantined (llm.LLMQuarantined). Schemas are flat and simple on purpose: constrained decoders
(vLLM / xgrammar / llama.cpp grammars) silently skip features they do not support.

Field order matters for small models: evidence first (the quote), then the claim built on it.
"""
from __future__ import annotations

from typing import Any

_S = {"type": "string"}
_SN = {"type": ["string", "null"]}
_STRS = {"type": "array", "items": {"type": "string"}}

FACT = {
    "type": "object",
    "properties": {                      # evidence first: quote -> anchor -> subject -> property -> value
        "quote": _S, "anchor": _SN,
        "subject": _S, "subject_type": _SN,
        "property": _S,
        "object": {"type": ["string", "number", "boolean"]}, "object_type": _SN,
        "confidence": {"type": ["number", "null"]},
        "info_type": _SN,                # information | assumption (tradecraft F1), optional
    },
    "required": ["quote", "subject", "property", "object"],
}

SCHEMAS: dict[str, dict] = {
    "facts": {
        "type": "object",
        "properties": {
            "facts": {"type": "array", "items": FACT},
            "unmapped": {"type": "array", "items": {"type": "object",
                                                    "properties": {"statement": _S, "suggested_property": _SN}}},
        },
        "required": ["facts"],
    },
    "fact_verify": {
        "type": "object",
        "properties": {"checks": {"type": "array", "items": {
            "type": "object",
            "properties": {"n": {"type": "integer"},
                           "verdict": {"type": "string", "enum": ["supported", "not_supported", "partial"]},
                           "reason": _SN},
            "required": ["n", "verdict"]}}},
        "required": ["checks"],
    },
    "card": {
        "type": "object",
        "properties": {"title": _S, "doc_type": _S, "summary": _S, "key_points": _STRS, "keywords": _STRS,
                       "entities": {"type": "array", "items": {"type": "object",
                                                               "properties": {"name": _S, "type": _SN}}},
                       "questions_answered": _STRS, "date": _SN, "language": _SN,
                       "scope": _SN, "not_covered": _SN, "owner": _SN, "doc_version": _SN,
                       "questions": {"type": "array", "items": {"type": "object", "properties": {
                           "question": _S, "anchor": _SN, "quote": _SN}, "required": ["question"]}}},
        "required": ["title", "summary"],
    },
    "section_summary": {
        "type": "object",
        "properties": {"summary": _S, "key_points": _STRS, "keywords": _STRS},
        "required": ["summary"],
    },
    "review": {
        "type": "object",
        "properties": {"reasons": _STRS,
                       "decision": {"type": "string", "enum": ["approve", "reject", "escalate"]},
                       "confidence": {"type": "number"},
                       "subject_same_as": _SN, "object_same_as": _SN},
        "required": ["decision"],
    },
    "review_page": {
        "type": "object",
        "properties": {"reasons": _STRS,
                       "decision": {"type": "string", "enum": ["approve", "reject", "escalate"]},
                       "confidence": {"type": "number"}},
        "required": ["decision"],
    },
    "meaning": {
        "type": "object",
        "properties": {"checks": {"type": "array", "items": {
            "type": "object", "properties": {"n": {"type": "integer"}, "problem": _SN, "ok": {"type": "boolean"}},
            "required": ["n", "ok"]}}},
        "required": ["checks"],
    },
    "name_decision": {
        "type": "object",
        "properties": {"decision": {"type": "string", "enum": ["merge", "apart", "unsure"]},
                       "confidence": {"type": "number"}, "reason": _S, "evidence": _STRS},
        "required": ["decision"],
    },
    "same_entity": {
        "type": "object", "properties": {"reason": _S, "same": {"type": "boolean"}}, "required": ["same"],
    },
    "rewrite": {"type": "object", "properties": {"queries": _STRS}, "required": ["queries"]},
    # ---- ontology method (C1-C3) and fact decision (D4), card question check (D5)
    "cq_draft": {"type": "object", "properties": {"questions": {"type": "array", "items": {
        "type": "object", "properties": {"question": _S, "why": _SN, "evidence": _STRS}, "required": ["question"]}}},
        "required": ["questions"]},
    "discover_cq": {"type": "object", "properties": {
        "classes": {"type": "array", "items": {"type": "object", "properties": {
            "name": _S, "parent": _SN, "definition": _SN, "example": _SN, "evidence": _STRS}, "required": ["name"]}},
        "properties": {"type": "array", "items": {"type": "object", "properties": {
            "name": _S, "domain": _SN, "range": _SN, "parent": _SN, "definition": _SN, "example": _SN,
            "evidence": _STRS}, "required": ["name"]}}}},
    "relation_map": {"type": "object", "properties": {"property": _S, "reason": _SN}, "required": ["property"]},
    "fact_decision": {"type": "object", "properties": {
        "decision": {"type": "string", "enum": ["add", "update", "duplicate", "conflict"]},
        "target": _SN, "reason": _SN}, "required": ["decision"]},
    "card_questions": {"type": "object", "properties": {"checks": {"type": "array", "items": {
        "type": "object", "properties": {"n": {"type": "integer"}, "answerable": {"type": "boolean"}},
        "required": ["n", "answerable"]}}}, "required": ["checks"]},
    "translate": {"type": "object", "properties": {"translations": {"type": "object"}}, "required": ["translations"]},
    "grade_source": {                    # tradecraft.propose_grades
        "type": "object",
        "properties": {"grades": {"type": "array", "items": {
            "type": "object", "properties": {"rationale": _S, "dimension": _S, "code": _S},
            "required": ["dimension", "code"]}},
            "fields": {"type": "array", "items": {"type": "object", "properties": {"name": _S, "value": _SN},
                                                  "required": ["name"]}}},
        "required": ["grades"],
    },
    "ach_rate": {                        # ach.py: AI drafts empty cells of an ACH matrix
        "type": "object",
        "properties": {"ratings": {"type": "array", "items": {
            "type": "object", "properties": {"reason": _S, "evidence": _S, "hypothesis": _S, "rating": _S},
            "required": ["evidence", "hypothesis", "rating"]}}},
        "required": ["ratings"],
    },
}

_TYPES = {"string": str, "number": (int, float), "integer": int, "boolean": bool, "object": dict,
          "array": list, "null": type(None)}


def _type_ok(v: Any, t) -> bool:
    ts = t if isinstance(t, list) else [t]
    for name in ts:
        py = _TYPES.get(name)
        if py is None:
            return True
        if name in ("number", "integer") and isinstance(v, bool):
            continue
        if isinstance(v, py):
            return True
    return False


def validate(obj: Any, schema: dict | None, path: str = "$", errors: list[str] | None = None,
             limit: int = 8) -> list[str]:
    """Problems with obj against a (small subset of) JSON schema: type, required, enum, items,
    properties. Unknown extra keys are allowed. Returns at most `limit` messages."""
    errors = [] if errors is None else errors
    if not schema or len(errors) >= limit:
        return errors
    t = schema.get("type")
    if t and not _type_ok(obj, t):
        errors.append(f"{path}: expected {t}, got {type(obj).__name__}")
        return errors
    if "enum" in schema and obj not in schema["enum"]:
        errors.append(f"{path}: {obj!r} is not one of {schema['enum']}")
    if isinstance(obj, dict):
        for k in schema.get("required", []):
            if k not in obj or obj[k] in (None, ""):
                errors.append(f"{path}.{k}: missing")
        for k, sub in (schema.get("properties") or {}).items():
            if k in obj and obj[k] is not None:
                validate(obj[k], sub, f"{path}.{k}", errors, limit)
    if isinstance(obj, list) and schema.get("items"):
        for i, it in enumerate(obj[:200]):
            validate(it, schema["items"], f"{path}[{i}]", errors, limit)
            if len(errors) >= limit:
                break
    return errors[:limit]
