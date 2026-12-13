"""Permission labels on sources and facts, and optional filtering by them (research I4).

Labels are stored now so filtering can be switched on later without re-ingesting:
  source.yaml:  classification: restricted   compartments: [ops]   owner: "Dana"
  a fact:       classification / compartments / owner (optional, set by `intelkb label`)
A fact's effective label is the strictest of its own and every evidence source's label: the
highest classification and the union of compartments ("facts inherit the strictest").

[access]
enforce = false                # false (default): labels are kept and shown, nothing is filtered
default = "open"               # open: an item without a label is visible to everyone | closed: it
                               #   counts as the highest level (needs a label to be seen)
levels = ["unclassified", "restricted", "confidential", "secret"]   # lowest first
default_classification = ""    # label written on newly ingested sources ("" = none)
label_rules = []               # [[access.label_rules]] path_glob / classification / compartments / owner
anonymous_clearance = ""       # clearance of callers without a token ("" = lowest level)
shared_token_clearance = ""    # clearance of the shared token ("" = lowest level)

With enforce = true, every MCP tool result is filtered for the caller (agents.Identity: clearance
and compartments from the agent's token): list items that mention a fact or source the caller may
not see are dropped; a single result (a page, a fact, a passage) that mentions one is refused.
"""
from __future__ import annotations

import fnmatch
import json
import re

FACT = re.compile(r"\bf-[0-9a-f]{8}\b")
DOC = re.compile(r"\bdoc-[0-9a-f]{10}\b")
DEFAULT_LEVELS = ["unclassified", "restricted", "confidential", "secret"]


def levels(s) -> list[str]:
    v = s.get("access.levels", DEFAULT_LEVELS) or DEFAULT_LEVELS
    return [str(x).strip().lower() for x in v if str(x).strip()]


def enforced(s) -> bool:
    return bool(s.get("access.enforce", False))


def rank(s, level: str | None, unlabeled: str | None = None) -> int:
    lv = levels(s)
    if not level:
        if unlabeled is None:
            unlabeled = "closed" if str(s.get("access.default", "open")).lower() == "closed" else "open"
        return len(lv) - 1 if unlabeled == "closed" else 0
    lvl = str(level).strip().lower()
    return lv.index(lvl) if lvl in lv else len(lv) - 1        # unknown level: treat as the highest


def _list(v) -> list[str]:
    if isinstance(v, str):
        v = [x.strip() for x in v.split(",")]
    return sorted({str(x).strip() for x in (v or []) if str(x).strip()})


def label_of(rec: dict | None) -> dict:
    rec = rec or {}
    return {"classification": str(rec.get("classification") or ""), "compartments": _list(rec.get("compartments")),
            "owner": str(rec.get("owner") or "")}


def strictest(s, labels: list[dict]) -> dict:
    """Highest classification, union of compartments, owners joined."""
    out = {"classification": "", "compartments": [], "owner": ""}
    best = -1
    owners = []
    for lab in labels:
        c = lab.get("classification") or ""
        if c and rank(s, c) > best:
            best, out["classification"] = rank(s, c), c
        out["compartments"] = sorted(set(out["compartments"]) | set(_list(lab.get("compartments"))))
        if lab.get("owner") and lab["owner"] not in owners:
            owners.append(lab["owner"])
    out["owner"] = ", ".join(owners)
    return out


def source_label(kb, sid: str) -> dict:
    return label_of(kb.registry.record(sid))


def fact_label(kb, fid: str) -> dict | None:
    hit = kb.store.find_fact(fid)
    if not hit:
        return None
    _, f = hit
    labs = [label_of(f)]
    for ev in f.get("evidence") or []:
        sid = str(ev.get("cite", "")).split("@", 1)[0]
        if sid:
            labs.append(source_label(kb, sid))
    return strictest(kb.s, labs)


def can_see(s, ident, label: dict | None) -> bool:
    if label is None:
        return True
    lv = levels(s)
    mine = lv.index(ident.clearance.lower()) if (ident.clearance or "").lower() in lv else 0   # unknown = lowest
    if mine < rank(s, label.get("classification")):
        return False
    return set(_list(label.get("compartments"))) <= set(_list(list(ident.compartments)))


# ---- filtering tool results -------------------------------------------------------------------------
class Restricted(Exception):
    pass


class _Checker:
    def __init__(self, kb, ident):
        self.kb, self.ident, self.memo = kb, ident, {}

    def ok_id(self, i: str) -> bool:
        if i not in self.memo:
            lab = fact_label(self.kb, i) if i.startswith("f-") else (
                source_label(self.kb, i) if self.kb.registry.record(i) else None)
            self.memo[i] = can_see(self.kb.s, self.ident, lab)
        return self.memo[i]

    def ok(self, obj) -> bool:
        text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, default=str)
        return all(self.ok_id(i) for i in set(FACT.findall(text)) | set(DOC.findall(text)))

    def clean(self, obj):
        if isinstance(obj, list):
            return [self.clean(x) for x in obj if not isinstance(x, (dict, list, str)) or self.ok(x)]
        if isinstance(obj, dict):
            return {k: self.clean(v) for k, v in obj.items()}
        return obj


def filter_result(kb, ident, result):
    """The result without what the caller may not see. Raises Restricted for a single restricted item."""
    if kb is None or not enforced(kb.s):
        return result
    c = _Checker(kb, ident)
    out = c.clean(result)
    if not isinstance(result, list) and not c.ok(out):
        raise Restricted("restricted: this item carries a permission label your token does not cover "
                         "([access] enforce = true). Ask the KB owner for access.")
    return out


# ---- labels at ingest and by command ------------------------------------------------------------------
def ingest_labels(s, origin: dict) -> dict:
    """Labels for a new source: the first matching [[access.label_rules]], else default_classification."""
    key = str((origin or {}).get("path") or (origin or {}).get("key") or "").replace("\\", "/")
    for r in s.get("access.label_rules", []) or []:
        g = str(r.get("path_glob") or "").replace("\\", "/")
        if g and fnmatch.fnmatch(key.lower(), g.lower()):
            return {k: v for k, v in {"classification": r.get("classification") or "",
                                      "compartments": _list(r.get("compartments")),
                                      "owner": r.get("owner") or ""}.items() if v}
    d = str(s.get("access.default_classification", "") or "")
    return {"classification": d} if d else {}


def set_label(kb, item: str, classification: str | None = None, compartments=None, owner: str | None = None) -> dict:
    """Set labels on a source (doc-...) or a fact (f-...). Returns the new effective label."""
    if classification:
        if classification.lower() not in levels(kb.s):
            raise ValueError(f"unknown classification '{classification}'; levels: {', '.join(levels(kb.s))}")
    upd = {k: v for k, v in {"classification": classification.lower() if classification else None,
                             "compartments": _list(compartments) if compartments is not None else None,
                             "owner": owner}.items() if v is not None}
    if item.startswith("doc-"):
        rec = kb.registry.record(item)
        if rec is None:
            raise KeyError(f"unknown source {item}")
        rec.update(upd)
        p = kb.registry.dir(item) / "source.yaml"
        import yaml
        p.write_text(yaml.safe_dump(rec, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n")
        return source_label(kb, item)
    hit = kb.store.find_fact(item)
    if not hit:
        raise KeyError(f"unknown fact or source {item}")
    e, f = hit
    f.update(upd)
    kb.store.upsert(e, "intelkb label")
    return fact_label(kb, item)


def check(kb) -> list[dict]:
    """Labels with a classification not in [access] levels (shown by `intelkb check`)."""
    lv = levels(kb.s)
    out = []
    for sid in kb.registry.all_ids():
        c = str((kb.registry.record(sid) or {}).get("classification") or "")
        if c and c.lower() not in lv:
            out.append({"severity": "error", "check": "labels", "item": sid,
                        "problem": f"classification '{c}' is not in [access] levels"})
    for e in kb.store.all():
        for f in e.facts:
            c = str(f.get("classification") or "")
            if c and c.lower() not in lv:
                out.append({"severity": "error", "check": "labels", "item": f.get("id"),
                            "problem": f"classification '{c}' is not in [access] levels"})
    return out
