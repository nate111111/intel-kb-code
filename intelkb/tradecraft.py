"""Intelligence tradecraft (research group F, docs/TRADECRAFT.md).

F1 source grading     reliability per source (source.yaml `grading:`), credibility per fact, extra fields;
                      the AI proposes grades (job grade_source), a person confirms by merging
F2 corroboration      "verified" needs >= N independent ORIGINATORS, not N documents; circular reporting
F3 time               world time (valid_from/valid_until, as_of) vs KB time (recorded_at/retired_at),
                      reported_at, extracted_at, ranks, time qualifiers ("since", "planned", ...)
F4 probability words  one likelihood scale (PHIA or ICD 203), confidence kept apart, a linter
F5 ACH                in ach.py
F6 owners, review-by  facts lapse to needs_recheck when review_by passes, until an owner re-confirms

Every rule lives in YAML files in the KB repo, tradecraft/*.yaml (defaults: kb-template/tradecraft/).
A KB file overrides the template file key by key, so a KB created before these files existed still
gets the standard defaults. Switches: [tradecraft] in settings.toml.
"""
from __future__ import annotations

import copy
import json
import datetime as dt
import re
from pathlib import Path

import yaml

from . import mdstore
from .config import REPO_ROOT

TEMPLATE_DIR = REPO_ROOT / "kb-template" / "tradecraft"
FILES = ("grading", "corroboration", "time", "probability", "review", "fields", "ach")
APPROVED = ("verified", "single_source", "ai_verified")
RANKS_DEFAULT = ["preferred", "normal", "deprecated"]

# Settings switches with their default when settings are missing (tests, library use).
DEFAULTS = {"enabled": True, "grading": True, "ai_grading": True, "corroboration": True,
            "downgrade_on_circular": True, "time_qualifiers": True, "prompt_rules": True,
            "lint_findings": True, "lapse_review_by": True, "ach_ai": False, "ach_mcp_tool": False,
            "vocabulary": ""}


# ------------------------------------------------------------------ settings and files
def on(s, key: str) -> bool:
    """[tradecraft] enabled AND [tradecraft] <key> (missing settings: the shipped default)."""
    get = (lambda k, d: s.get(k, d)) if s is not None else (lambda k, d: d)
    if not get("tradecraft.enabled", True):
        return False
    return bool(get(f"tradecraft.{key}", DEFAULTS.get(key, False)))


def _merge(base, over):
    if isinstance(base, dict) and isinstance(over, dict):
        out = copy.deepcopy(base)
        for k, v in over.items():
            out[k] = _merge(out.get(k), v) if k in out else copy.deepcopy(v)
        return out
    return copy.deepcopy(over)


_CACHE: dict = {}


def _read(p: Path) -> dict:
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
        return d if isinstance(d, dict) else {}
    except (OSError, yaml.YAMLError) as e:
        return {"_error": f"{p.name}: {e}"}


def load(repo: Path | None) -> dict:
    """All tradecraft files for a KB: {grading: {...}, corroboration: {...}, ...}. Template defaults,
    overridden key by key by <repo>/tradecraft/<name>.yaml. Cached until a file changes."""
    dirs = [TEMPLATE_DIR] + ([Path(repo) / "tradecraft"] if repo is not None else [])
    stamp = []
    for d in dirs:
        for n in FILES:
            p = d / f"{n}.yaml"
            try:
                stamp.append((str(p), p.stat().st_mtime_ns))
            except OSError:
                stamp.append((str(p), None))
    key = (str(repo), tuple(stamp))
    hit = _CACHE.get(str(repo))
    if hit and hit[0] == key:
        return hit[1]
    cfg: dict = {}
    errors = []
    for n in FILES:
        merged: dict = {}
        for d in dirs:
            part = _read(d / f"{n}.yaml")
            if "_error" in part:
                errors.append(part.pop("_error"))
            merged = _merge(merged, part)
        cfg[n] = merged
    cfg["_errors"] = errors
    _CACHE[str(repo)] = (key, cfg)
    return cfg


def validate(cfg: dict) -> list[str]:
    """Problems in the tradecraft files (doctor, `intelkb check`)."""
    out = list(cfg.get("_errors") or [])
    g = cfg.get("grading") or {}
    schemes = g.get("schemes") or {}
    if g.get("active") not in schemes:
        out.append(f"grading.yaml: active scheme '{g.get('active')}' is not under schemes")
    for name, sc in schemes.items():
        for dname, d in (sc.get("dimensions") or {}).items():
            codes = [str(x.get("code")) for x in d.get("scale") or [] if isinstance(x, dict)]
            if not codes:
                out.append(f"grading.yaml: {name}.{dname} has no scale")
            if d.get("applies_to") not in ("source", "fact"):
                out.append(f"grading.yaml: {name}.{dname}.applies_to must be source or fact")
            if d.get("unknown") is not None and str(d["unknown"]) not in codes:
                out.append(f"grading.yaml: {name}.{dname}.unknown '{d['unknown']}' is not in its scale")
    p = cfg.get("probability") or {}
    if p.get("active") not in (p.get("vocabularies") or {}):
        out.append(f"probability.yaml: active vocabulary '{p.get('active')}' is not under vocabularies")
    for vname, v in (p.get("vocabularies") or {}).items():
        for b in v.get("bands") or []:
            try:
                if not (0 <= float(b["min"]) <= float(b["max"]) <= 100):
                    out.append(f"probability.yaml: {vname} band '{b.get('term')}' range is not 0..100")
            except (KeyError, TypeError, ValueError):
                out.append(f"probability.yaml: {vname} band {b} needs term, min, max")
    for sect, lists in (("probability", ("vague_hedges", "confidence_markers", "rationale_markers")),):
        for ln in lists:
            for lang, pats in ((cfg.get(sect) or {}).get(ln) or {}).items():
                for pat in pats or []:
                    try:
                        re.compile(pat)
                    except re.error as e:
                        out.append(f"{sect}.yaml: {ln}.{lang} bad regex '{pat}': {e}")
    for q in (cfg.get("time") or {}).get("qualifiers") or []:
        try:
            re.compile(q.get("pattern", ""))
        except re.error as e:
            out.append(f"time.yaml: qualifier '{q.get('name')}' bad regex: {e}")
        if q.get("effect") not in (None, "none", "start", "end", "ongoing", "planned", "reported"):
            out.append(f"time.yaml: qualifier '{q.get('name')}' has unknown effect '{q.get('effect')}'")
    for f in (cfg.get("fields") or {}).get("fields") or []:
        if not isinstance(f, dict) or not f.get("name"):
            out.append(f"fields.yaml: field without a name: {f}")
            continue
        if f.get("on") not in ("source", "fact", "finding"):
            out.append(f"fields.yaml: field '{f['name']}' on must be source, fact or finding")
        if f.get("type", "text") not in ("text", "choice", "number", "date", "bool"):
            out.append(f"fields.yaml: field '{f['name']}' has unknown type '{f.get('type')}'")
        if f.get("type") == "choice" and not f.get("choices"):
            out.append(f"fields.yaml: choice field '{f['name']}' has no choices")
    return out


# ------------------------------------------------------------------ F1 grading
def scheme(cfg: dict) -> tuple[str, dict]:
    g = cfg.get("grading") or {}
    name = g.get("active") or "admiralty"
    return name, (g.get("schemes") or {}).get(name) or {}


def dimensions(cfg: dict, applies_to: str | None = None) -> dict:
    _, sc = scheme(cfg)
    return {k: v for k, v in (sc.get("dimensions") or {}).items()
            if applies_to is None or v.get("applies_to") == applies_to}


def codes(dim: dict) -> list[str]:
    return [str(x.get("code")) for x in dim.get("scale") or [] if isinstance(x, dict)]


def label(dim: dict, code) -> str:
    for x in dim.get("scale") or []:
        if str(x.get("code")) == str(code):
            return str(x.get("label") or code)
    return str(code)


def source_grading(registry, sid: str) -> dict:
    rec = registry.record(sid) or {}
    g = rec.get("grading")
    return g if isinstance(g, dict) else {}


def grade_text(cfg: dict, grading: dict) -> str:
    """'B (Usually reliable)' for a source's grading block; '' when ungraded."""
    parts = []
    for dname, d in dimensions(cfg, "source").items():
        v = grading.get(dname)
        if v not in (None, ""):
            parts.append(f"{v} ({label(d, v)})")
    if parts and grading.get("status") == "proposed":
        parts.append("AI proposal, not confirmed")
    return ", ".join(parts)


def fact_credibility_dim(cfg: dict) -> tuple[str, dict] | tuple[None, None]:
    for k, v in dimensions(cfg, "fact").items():
        return k, v
    return None, None


def suggest_credibility(cfg: dict, fact: dict, corr: dict | None) -> str | None:
    """Rules in grading.yaml derive_fact_credibility; the first match wins."""
    for rule in (cfg.get("grading") or {}).get("derive_fact_credibility") or []:
        w = rule.get("when") or {}
        if "status" in w and fact.get("status") != w["status"]:
            continue
        if "circular" in w and bool((corr or {}).get("circular")) != bool(w["circular"]):
            continue
        if "min_independent" in w and int((corr or {}).get("independent", 0)) < int(w["min_independent"]):
            continue
        return str(rule.get("grade"))
    return None


def required_missing(cfg: dict, registry) -> list[str]:
    """Sources missing a required grading dimension or field, and custom fields marked required."""
    req_dims = [k for k, d in dimensions(cfg, "source").items() if d.get("required")]
    req_fields = [k for k, f in ((cfg.get("grading") or {}).get("source_fields") or {}).items()
                  if isinstance(f, dict) and f.get("required")]
    req_custom = [f["name"] for f in custom_fields(cfg, "source") if f.get("required")]
    out = []
    for sid in registry.all_ids():
        g = source_grading(registry, sid)
        if not g and not (req_dims or req_custom):
            continue                       # ungraded sources are counted, not listed one by one
        miss = [k for k in req_dims + req_fields + req_custom if g.get(k) in (None, "")]
        if miss:
            out.append(f"{sid}: missing {', '.join(miss)}")
    return out


def custom_fields(cfg: dict, on_: str) -> list[dict]:
    return [f for f in (cfg.get("fields") or {}).get("fields") or [] if isinstance(f, dict) and f.get("on") == on_]


def check_value(field: dict, v) -> str | None:
    """Why a custom field value does not fit its type, or None."""
    if v in (None, ""):
        return None
    t = field.get("type", "text")
    if t == "choice" and str(v) not in [str(c) for c in field.get("choices") or []]:
        return f"'{v}' is not one of {field.get('choices')}"
    if t == "number":
        try:
            float(v)
        except (TypeError, ValueError):
            return f"'{v}' is not a number"
    if t == "date" and norm_date(v) is None:
        return f"'{v}' is not a date"
    if t == "bool" and not isinstance(v, bool):
        return f"'{v}' is not true/false"
    return None


def grading_problems(cfg: dict, registry, store) -> list[str]:
    """Grade codes and field values that do not fit the active scheme (check)."""
    out = []
    src_dims = dimensions(cfg, "source")
    sf = (cfg.get("grading") or {}).get("source_fields") or {}
    for sid in registry.all_ids():
        g = source_grading(registry, sid)
        for k, d in src_dims.items():
            if g.get(k) not in (None, "") and str(g[k]) not in codes(d):
                out.append(f"{sid}: {k} '{g[k]}' is not in the {scheme(cfg)[0]} scale ({', '.join(codes(d))})")
        for k, f in sf.items():
            ch = (f or {}).get("choices") if isinstance(f, dict) else None
            if ch and g.get(k) not in (None, "") and str(g[k]) not in [str(c) for c in ch]:
                out.append(f"{sid}: {k} '{g[k]}' is not one of {ch}")
        for f in custom_fields(cfg, "source"):
            why = check_value(f, g.get(f["name"]))
            if why:
                out.append(f"{sid}: {f['name']} {why}")
    fname, fdim = fact_credibility_dim(cfg)
    ff = (cfg.get("grading") or {}).get("fact_fields") or {}
    ranks = (cfg.get("time") or {}).get("ranks") or RANKS_DEFAULT
    for e in store.all() if store is not None else []:
        for f in e.facts:
            if fname and f.get(fname) not in (None, "") and str(f[fname]) not in codes(fdim):
                out.append(f"{f.get('id')}: {fname} '{f[fname]}' is not in the scale ({', '.join(codes(fdim))})")
            for k, spec in ff.items():
                ch = (spec or {}).get("choices") if isinstance(spec, dict) else None
                if ch and f.get(k) not in (None, "") and str(f[k]) not in [str(c) for c in ch]:
                    out.append(f"{f.get('id')}: {k} '{f[k]}' is not one of {ch}")
            if f.get("rank") not in (None, "") and f["rank"] not in ranks:
                out.append(f"{f.get('id')}: rank '{f['rank']}' is not one of {ranks}")
            for cf in custom_fields(cfg, "fact"):
                why = check_value(cf, f.get(cf["name"]))
                if why:
                    out.append(f"{f.get('id')}: {cf['name']} {why}")
    return out


# ------------------------------------------------------------------ F2 corroboration
def _shingles(text: str, n: int) -> set:
    w = mdstore.fold(text).split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))} if w else set()


def near_duplicate(a: str, b: str, cc: dict) -> bool:
    nd = cc.get("near_duplicate") or {}
    n, thr, mw = int(nd.get("shingle_words", 4)), float(nd.get("threshold", 0.8)), int(nd.get("min_words", 12))
    if len(str(a).split()) < mw or len(str(b).split()) < mw:
        return False
    sa, sb = _shingles(a, n), _shingles(b, n)
    if not sa or not sb:
        return False
    return len(sa & sb) / len(sa | sb) >= thr


def own_output(rec: dict, cc: dict, s=None) -> str | None:
    """Why a source is our own output fed back in (a page, finding, digest), or None: its file lies
    inside the KB workspace, or its title / path / URL carries a kb_output_marker."""
    origin = rec.get("origin") or {}
    path = origin.get("path")
    if path and s is not None:
        try:
            root = s.resolve(s.get("workspace.root", "../data"))
            if Path(str(path)).resolve().is_relative_to(root):
                return f"file inside the KB workspace {root}"
        except (OSError, ValueError, TypeError):
            pass
    hay = " ".join(str(x) for x in (rec.get("title"), origin.get("path"), origin.get("url"), origin.get("key"))
                   if x).lower().replace("\\", "/")
    for m in cc.get("kb_output_markers") or []:
        if m and str(m).lower() in hay:
            return f"marker '{m}'"
    return None


def originator_keys(rec: dict, sid: str) -> set[str]:
    """Who first reported what a source says: the source itself, its exact copies, the item it is,
    the items it is based on (source classification mentions), and a named originator."""
    keys = {f"src:{sid}"}
    vers = rec.get("versions") or []
    if vers and vers[-1].get("content_sha"):
        keys.add(f"sha:{vers[-1]['content_sha']}")
    if rec.get("source_class") == "item" and rec.get("item_id"):
        keys.add(f"item:{rec['item_id']}")
    for m in rec.get("mentions") or []:
        if m.get("item_id"):
            keys.add(f"item:{m['item_id']}")
    g = rec.get("grading") if isinstance(rec.get("grading"), dict) else {}
    if g.get("originator"):
        keys.add(f"orig:{mdstore.fold(str(g['originator']))}")
    return keys


class _CachedRegistry:
    """Read each source.yaml once during a sweep over many facts."""

    def __init__(self, reg):
        self._reg, self._recs = reg, {}

    def record(self, sid: str):
        if sid not in self._recs:
            self._recs[sid] = self._reg.record(sid)
        return self._recs[sid]

    def __getattr__(self, name):
        return getattr(self._reg, name)


def _finding_dates(repo: Path) -> dict[str, str]:
    """fact id -> earliest date an accepted finding of ours stated it."""
    d = Path(repo) / "findings"
    out: dict[str, str] = {}
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        try:
            meta, _ = mdstore.read(p)
        except Exception:
            continue
        if meta.get("kind") != "finding" or meta.get("status") not in ("accepted",):
            continue
        day = str(meta.get("accepted_at") or meta.get("created") or "")[:10]
        if not day:
            continue
        for fid in meta.get("fact_ids") or []:
            if fid not in out or day < out[fid]:
                out[fid] = day
    return out


def corroborate(repo: Path, fact: dict, s=None, registry=None, cfg: dict | None = None,
                finding_dates: dict | None = None) -> dict:
    """Independent originators behind a fact.

    -> {independent, sources, groups: [[sid]], circular: [reasons], own_outputs: [sid], status}
    `independent` counts groups of sources that share no originator (after the circular checks);
    with [tradecraft] downgrade_on_circular = false (or on_circular: flag) circular links are only
    reported and every distinct source counts."""
    from .sources import Registry
    cfg = cfg or load(repo)
    cc = cfg.get("corroboration") or {}
    checks = cc.get("checks") or {}
    registry = registry or Registry(repo)
    evs = [ev for ev in fact.get("evidence") or [] if ev.get("cite") and not ev.get("stale")]
    sids = list(dict.fromkeys(str(ev["cite"]).split("@", 1)[0] for ev in evs))
    recs = {sid: (registry.record(sid) or {}) for sid in sids}
    circular: list[str] = []
    own = []
    if checks.get("kb_self_citation", True):
        for sid in sids:
            m = own_output(recs[sid], cc, s)
            if m:
                own.append(sid)
                circular.append(f"{sid} is our own output fed back in ({m})")
    from .sources import is_imported
    imported = [x for x in sids if x not in own and is_imported(recs[x])]
    for sid in imported:      # pages of an imported AI-built KB never corroborate anything (importkb.py)
        circular.append(f"{sid} is an imported AI-written page (unverified material; never counts)")
    live = [x for x in sids if x not in own and x not in imported]
    parent = {x: x for x in live}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b, why):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
            circular.append(why)

    keys = {sid: originator_keys(recs[sid], sid) for sid in live}
    if checks.get("shared_upstream_item", True):
        for i, a in enumerate(live):
            for b in live[i + 1:]:
                shared = (keys[a] & keys[b]) - {f"src:{a}", f"src:{b}"}
                if shared:
                    what = sorted(shared)[0]
                    kind = {"sha": "identical content", "item": "the same original item",
                            "orig": "the same originator"}.get(what.split(":", 1)[0], "a shared origin")
                    union(a, b, f"{a} and {b} share {kind} ({what.split(':', 1)[1][:40]})")
    if checks.get("near_duplicate_quote", True):
        by_sid: dict[str, list[str]] = {}
        for ev in evs:
            by_sid.setdefault(str(ev["cite"]).split("@", 1)[0], []).append(str(ev.get("quote") or ""))
        for i, a in enumerate(live):
            for b in live[i + 1:]:
                if find(a) == find(b):
                    continue
                if any(near_duplicate(qa, qb, cc) for qa in by_sid.get(a, []) for qb in by_sid.get(b, [])):
                    union(a, b, f"{a} and {b} use near-identical wording (copied reporting)")
    if checks.get("after_internal_report", True) and fact.get("id"):
        fd = (finding_dates if finding_dates is not None else _finding_dates(repo)).get(fact["id"])
        if fd:
            dated = {}
            for ev in evs:
                sid = str(ev["cite"]).split("@", 1)[0]
                d = norm_date(ev.get("reported_at") or ev.get("as_of"))
                if sid in parent and d and (sid not in dated or d < dated[sid]):
                    dated[sid] = d
            before = [x for x in live if dated.get(x) and dated[x] <= fd]
            after = [x for x in live if dated.get(x) and dated[x] > fd]
            if before:
                for x in after:
                    union(before[0], x, f"{x} reports it only after our own finding said it ({fd}); "
                                        "it may echo our report")
    groups: dict[str, list[str]] = {}
    for x in live:
        groups.setdefault(find(x), []).append(x)
    downgrade = on(s, "downgrade_on_circular") and cc.get("on_circular", "downgrade") == "downgrade"
    independent = len(groups) if downgrade else len([x for x in sids if x not in imported])
    need = int(cc.get("min_independent_originators", 2))
    return {"independent": independent, "sources": len(sids), "groups": list(groups.values()),
            "circular": circular, "own_outputs": own, "imported": imported, "min_independent": need,
            "status": "verified" if independent >= need else "single_source"}


def status_for(repo: Path | None, fact: dict, s=None, registry=None) -> str:
    """verified | single_source for a fact, by independent originators ([tradecraft] corroboration),
    or by distinct sources when that is off."""
    if repo is not None and on(s, "corroboration"):
        try:
            return corroborate(repo, fact, s, registry)["status"]
        except Exception:
            pass
    srcs = {str(ev.get("cite", "")).split("@")[0] for ev in fact.get("evidence", []) if not ev.get("stale")}
    if repo is not None or registry is not None:      # imported AI-built KB pages never count (importkb.py)
        from .sources import Registry, is_imported
        reg = registry or Registry(repo)
        srcs = {x for x in srcs if not is_imported(reg.record(x))}
    return "verified" if len(srcs) >= 2 else "single_source"


def refresh_statuses(kb, actor: str = "intelkb-bot") -> list[str]:
    """Nightly: recompute verified / single_source for every fact from its independent originators
    (classification or grading may have changed). Facts with `status_manual: true` are left alone.
    Returns one line per change."""
    if not on(kb.s, "corroboration"):
        return []
    cfg = load(kb.repo_path)
    reg = _CachedRegistry(kb.registry)
    fd = _finding_dates(kb.repo_path)
    out = []
    for e in kb.store.all():
        changed = False
        for f in e.facts:
            if f.get("status") not in ("verified", "single_source") or f.get("status_manual"):
                continue
            c = corroborate(kb.repo_path, f, kb.s, reg, cfg, fd)
            if c["status"] != f["status"]:
                out.append(f"{f['id']} ({e.name} {f['property']}): {f['status']} -> {c['status']}, "
                           f"{c['independent']} independent originator(s) of {c['sources']} source(s)"
                           + (f"; {c['circular'][0]}" if c["circular"] else ""))
                f["status"] = c["status"]
                f["status_reason"] = (f"{c['independent']} independent originator(s); "
                                      + ("; ".join(c["circular"][:3]) if c["circular"] else "no circular reporting"))
                changed = True
        if changed:
            kb.store.upsert(e, actor)
    return out


def circular_report(kb, limit: int = 30) -> list[str]:
    """Live facts with circular reporting found (digest)."""
    cfg = load(kb.repo_path)
    reg = _CachedRegistry(kb.registry)
    fd = _finding_dates(kb.repo_path)
    out = []
    for e in kb.store.all():
        for f in e.live_facts():
            if len({str(ev.get("cite", "")).split("@")[0] for ev in f.get("evidence", [])}) < 1:
                continue
            c = corroborate(kb.repo_path, f, kb.s, reg, cfg, fd)
            if c["circular"]:
                out.append(f"{f['id']} ({e.name} {f['property']}): {'; '.join(c['circular'][:2])}")
                if len(out) >= limit:
                    return out
    return out


# ------------------------------------------------------------------ F3 time
def norm_date(v) -> str | None:
    from .facts import norm_date as _n
    return _n(v)


def _span(v):
    from .facts import date_span
    return date_span(v)


def qualifiers(cfg: dict, quote: str) -> list[dict]:
    out = []
    for q in (cfg.get("time") or {}).get("qualifiers") or []:
        try:
            if q.get("pattern") and re.search(q["pattern"], quote or "", re.I):
                out.append(q)
        except re.error:
            continue
    return out


def apply_time(cand: dict, cfg: dict) -> dict:
    """Mark a new candidate with the time qualifiers its quote carries (names, precision, effect)."""
    qs = qualifiers(cfg, cand.get("quote", ""))
    if not qs:
        return cand
    cand["time_qualifiers"] = [q.get("name") for q in qs]
    precs = [q.get("precision") for q in qs if q.get("precision") and q.get("precision") != "day"]
    if precs:
        cand["date_precision"] = precs[0]
    effs = [q.get("effect") for q in qs if q.get("effect") not in (None, "none")]
    if effs:
        cand["time_effect"] = effs[0]
    return cand


def blocks_supersede(cand: dict, s=None, cfg: dict | None = None) -> str | None:
    """Why a candidate's date is too soft for an automatic supersession (time.yaml no_auto_supersede)."""
    if not on(s, "time_qualifiers"):
        return None
    cfg = cfg if cfg is not None else load(None)
    stop = set((cfg.get("time") or {}).get("no_auto_supersede") or [])
    for k in ("time_effect", "date_precision"):
        if cand.get(k) in stop:
            return f"the date is {cand[k]} ({', '.join(cand.get('time_qualifiers') or [])})"
    return None


def evidence_time(ev: dict, cand: dict) -> dict:
    """reported_at (date the source reported it) and extracted_at (when we extracted it) on evidence."""
    if cand.get("as_of") and "reported_at" not in ev:
        ev["reported_at"] = cand["as_of"]
    at = (cand.get("extracted_by") or {}).get("at") if isinstance(cand.get("extracted_by"), dict) else None
    ev["extracted_at"] = str(at or dt.date.today().isoformat())[:10]
    for k in ("time_qualifiers", "date_precision", "time_effect"):
        if cand.get(k):
            ev[k] = cand[k]
    return ev


def review_days(cfg: dict, prop: str, owner_rule: dict | None = None) -> int:
    if owner_rule and owner_rule.get("review_after_days") is not None:
        return int(owner_rule["review_after_days"])
    r = (cfg.get("time") or {}).get("review_after_days") or {}
    by = r.get("by_property") or {}
    return int(by.get(prop, r.get("default", 0)) or 0)


def stamp_new_fact(fact: dict, cand: dict, repo: Path | None, s=None, entity=None) -> dict:
    """KB-time and tradecraft fields on a fact the moment it enters the KB."""
    today = dt.date.today().isoformat()
    fact.setdefault("recorded_at", today)
    if cand.get("info_type"):
        fact["info_type"] = cand["info_type"]
    if not on(s, "enabled"):
        return fact
    cfg = load(repo)
    rule = owner_rule(cfg, entity, fact)
    days = review_days(cfg, fact.get("property", ""), rule)
    if days > 0 and fact.get("status") != "superseded":
        fact["review_by"] = (dt.date.today() + dt.timedelta(days=days)).isoformat()
    if cand.get("time_effect") == "start" and cand.get("as_of"):
        fact.setdefault("valid_from", cand["as_of"])
    if cand.get("time_effect") == "end" and cand.get("as_of"):
        fact.setdefault("valid_until", cand["as_of"])
    return fact


def recorded_at(f: dict) -> str | None:
    for k in ("recorded_at", "verified_at"):
        if norm_date(f.get(k)):
            return norm_date(f[k])
    eb = f.get("extracted_by")
    if isinstance(eb, dict) and norm_date(eb.get("at")):
        return norm_date(eb["at"])
    ds = [norm_date(ev.get("extracted_at")) for ev in f.get("evidence") or []]
    ds = [d for d in ds if d]
    return min(ds) if ds else None


def ended_at(f: dict) -> str | None:
    """When the KB stopped holding a fact as current (KB time)."""
    for k in ("retired_at", "superseded_at"):
        if norm_date(f.get(k)):
            return norm_date(f[k])
    return None


def true_on(f: dict, day: str) -> bool:
    """World time: was the fact true on `day` (valid_from <= day <= valid_until; open ends count)?"""
    if f.get("status") == "retired":
        return False
    d0, d1 = _span(day)
    vf, vu = norm_date(f.get("valid_from")), norm_date(f.get("valid_until"))
    if vf and _span(vf)[0] > d1:
        return False
    if vu and _span(vu)[0] <= d0 and f.get("status") == "superseded":
        return False          # a superseded value ends when its successor starts
    if vu and _span(vu)[1] < d0:
        return False
    if f.get("status") == "superseded" and not vu:
        return False
    return True


def known_on(f: dict, day: str) -> bool:
    """KB time: did the KB hold this fact as current on `day`?"""
    _, d1 = _span(day)
    r = recorded_at(f)
    if r and _span(r)[0] > d1:
        return False
    end = ended_at(f)
    if end and _span(end)[0] <= d1:
        return False
    return True


def time_filter(facts: list[dict], as_of: str | None = None, known_at: str | None = None) -> list[dict]:
    a, k = norm_date(as_of) if as_of else None, norm_date(known_at) if known_at else None
    if as_of and not a:
        raise ValueError(f"as_of '{as_of}' is not a date (YYYY, YYYY-MM or YYYY-MM-DD)")
    if known_at and not k:
        raise ValueError(f"known_at '{known_at}' is not a date (YYYY, YYYY-MM or YYYY-MM-DD)")
    out = []
    for f in facts:
        if a and not true_on(f, a):
            continue
        if k and not known_on(f, k):
            continue
        out.append(f)
    return out


def rank_sort(facts: list[dict], cfg: dict | None = None) -> list[dict]:
    ranks = ((cfg or {}).get("time") or {}).get("ranks") or RANKS_DEFAULT
    order = {r: i for i, r in enumerate(ranks)}
    default = ((cfg or {}).get("time") or {}).get("default_rank", "normal")
    return sorted(facts, key=lambda f: order.get(f.get("rank") or default, len(order)))


# ------------------------------------------------------------------ F6 owners and review-by
def owner_rule(cfg: dict, entity, fact: dict | None = None, page: str | None = None) -> dict | None:
    rv = (cfg.get("review") or {}).get("owners") or {}
    for r in rv.get("rules") or []:
        m = r.get("match") or {}
        if "entity_type" in m and (entity is None or getattr(entity, "type", None) != m["entity_type"]):
            continue
        if "entity" in m and (entity is None or getattr(entity, "id", None) != m["entity"]):
            continue
        if "property" in m and (fact is None or fact.get("property") != m["property"]):
            continue
        if "page" in m and not (page and page.startswith(str(m["page"]))):
            continue
        if "topic" in m and page != m["topic"]:
            continue
        return r
    return None


def owner(cfg: dict, entity, fact: dict | None = None, page: str | None = None) -> str:
    r = owner_rule(cfg, entity, fact, page)
    if r and r.get("owner"):
        return str(r["owner"])
    return str(((cfg.get("review") or {}).get("owners") or {}).get("default") or "")


def due(kb, today: dt.date | None = None) -> list[tuple]:
    """(entity, fact, owner) for approved facts whose review_by date has passed."""
    today = today or dt.date.today()
    cfg = load(kb.repo_path)
    out = []
    for e in kb.store.all():
        for f in e.facts:
            rb = norm_date(f.get("review_by"))
            if rb and f.get("status") in APPROVED and _span(rb)[1] < today:
                out.append((e, f, owner(cfg, e, f)))
    return out


def lapse(kb, log=None, today: dt.date | None = None) -> dict:
    """F6: facts past review_by lapse to needs_recheck on main; a re-check branch restores them with a
    new review_by. Merging it (the owner) = re-confirmed. Returns {lapsed, branch, merge_request, listed}."""
    today = today or dt.date.today()
    res: dict = {"lapsed": [], "listed": [], "branch": None, "merge_request": None}
    items = due(kb, today)
    if not items:
        return res
    cfg = load(kb.repo_path)
    rv = cfg.get("review") or {}
    res["listed"] = [f"{f['id']} ({e.name} {f['property']}, review by {f['review_by']}): "
                     f"{o or 'no owner'}" for e, f, o in items]
    if not (on(kb.s, "lapse_review_by") and rv.get("lapse", True)):
        return res
    items = items[: int(rv.get("max_per_mr", 50) or 50)]
    ids = []
    for e, f, _o in items:
        f["previous_status"] = f["status"]
        f["status"] = "needs_recheck"
        f["recheck_reason"] = "review_by"
        ids.append(f["id"])
        kb.store.upsert(e, "intelkb-bot")
    res["lapsed"] = ids
    g = kb.git
    if not g.commit_all(f"Review-by passed: {len(ids)} facts need re-confirmation"):
        return res
    g.push_main()
    from . import kblog, proposals
    from .entities import EntityStore
    branch = f"recheck/{today.isoformat()}-{mdstore.sha(''.join(ids), 6)}"
    base = g.rev(g.main)
    lines = []
    with g.worktree(branch) as wt:
        st = EntityStore(wt.path)
        for fid in ids:
            hit = st.find_fact(fid)
            if not hit:
                continue
            e, f = hit
            f["status"] = f.pop("previous_status", "single_source")
            f.pop("recheck_reason", None)
            days = review_days(cfg, f.get("property", ""), owner_rule(cfg, e, f)) or 365
            f["review_by"] = (today + dt.timedelta(days=days)).isoformat()
            f["reconfirmed_by"] = "pending-review"
            st.upsert(e, "intelkb-bot")
            lines.append(f"- `{fid}` {e.name} {f['property']} {f.get('value')} (owner: {owner(cfg, e, f) or 'none'})")
        if not wt.commit_all(f"Re-confirm {len(ids)} facts past their review-by date"):
            return res
        wt.push(branch)
    body = ("These facts passed their review-by date and now show as `needs_recheck`. Check each one is "
            "still true; edit or remove lines in this branch if not. Merging re-confirms them with a new "
            "review-by date.\n\n" + "\n".join(lines))
    url = None
    try:
        from .gitops import open_merge_request
        url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                 f"[{kb.name}] re-confirm {len(ids)} facts (review-by passed)", body)
    except Exception as ex:
        if log is not None:
            log.failed.append({"source": f"merge request {branch}", "error": str(ex)})
    proposals.record_branch(kb, branch, "recheck", base, f"re-confirm {len(ids)} facts", url)
    kblog.log_event(kb, "recheck", f"{len(ids)} facts past review-by lapsed; {branch}")
    res.update(branch=branch, merge_request=url)
    return res


def stamp_reconfirmed(kb) -> list[str]:
    """After a re-check branch is merged: reconfirmed_by pending-review -> the person who merged."""
    from .curator import _merger
    done = []
    for e in kb.store.all():
        changed = False
        for f in e.facts:
            if f.get("reconfirmed_by") == "pending-review":
                f["reconfirmed_by"] = _merger(kb.repo_path, kb.store.path_of(e.id)) or "approved-via-merge"
                f["reconfirmed_at"] = dt.date.today().isoformat()
                done.append(f["id"])
                changed = True
        if changed:
            kb.store.upsert(e, "intelkb-bot")
    return done


# ------------------------------------------------------------------ F1 AI grading proposals
GRADE_SYSTEM = """You grade the SOURCE of a document for an intelligence knowledge base, using the grading
scheme below. Grade only what the text and its metadata show; when there is no basis, use the scheme's
'unknown' grade (it is not a negative grade). Reliability is about the source, not about whether you
believe the content. Give a short rationale for each grade. Fill the extra fields only from the text.
Reply as JSON: {"grades": [{"dimension": "...", "code": "...", "rationale": "..."}],
"fields": [{"name": "...", "value": "..."}]}"""


def grade_prompt(cfg: dict) -> str:
    name, sc = scheme(cfg)
    lines = [f"SCHEME: {name}: {sc.get('label', '')}"]
    for dname, d in dimensions(cfg, "source").items():
        lines.append(f"DIMENSION {dname} ({d.get('label', '')}); unknown = {d.get('unknown')}")
        for x in d.get("scale") or []:
            lines.append(f"  {x.get('code')}: {x.get('label')}. {x.get('criteria', '')}")
    sf = (cfg.get("grading") or {}).get("source_fields") or {}
    fields = [(k, v) for k, v in sf.items() if isinstance(v, dict) and k not in ("source_class",)]
    fields += [(f["name"], f) for f in custom_fields(cfg, "source") if f.get("ai")]
    if fields:
        lines.append("EXTRA FIELDS:")
        for k, v in fields:
            ch = f" (one of: {', '.join(map(str, v.get('choices')))})" if v.get("choices") else ""
            lines.append(f"  {k}: {v.get('label') or v.get('help') or ''}{ch}")
    return "\n".join(lines)


def propose_grades(kb, log=None, limit: int | None = None) -> dict:
    """Job grade_source: the AI proposes grades for ungraded sources, on a branch + merge request.
    Merging confirms them (stamp_grades). Off with [tradecraft] ai_grading = false or
    grading.yaml ai.propose: false."""
    cfg = load(kb.repo_path)
    ai = (cfg.get("grading") or {}).get("ai") or {}
    res: dict = {"proposed": [], "branch": None, "merge_request": None}
    if not (on(kb.s, "grading") and on(kb.s, "ai_grading") and ai.get("propose", True)):
        return res
    from . import prompts, proposals
    open_ids = set()
    for rec in proposals.load_records(kb, "open"):
        if rec.get("kind") == "grading":
            open_ids |= set(rec.get("sources") or [])
    from .sources import is_imported
    todo = [sid for sid in kb.registry.all_ids()
            if not source_grading(kb.registry, sid) and sid not in open_ids
            and not is_imported(kb.registry.record(sid))]          # imported AI-built KB pages: not graded
    todo = todo[: int(limit or ai.get("max_per_night", 20) or 20)]
    if not todo:
        return res
    head = int(ai.get("head_chars", 4000) or 4000)
    dims = dimensions(cfg, "source")
    allowed_fields = set(((cfg.get("grading") or {}).get("source_fields") or {})) | \
        {f["name"] for f in custom_fields(cfg, "source") if f.get("ai")}
    proposals_out: dict[str, dict] = {}
    for sid in todo:
        rec = kb.registry.record(sid) or {}
        try:
            snap = kb.registry.snapshot(sid)
            text = snap.text[:head]
        except Exception:
            continue
        # title and document properties come from the document (author-set): data, like its text
        meta = (prompts.as_data("title", str(rec.get("title") or "")) + "\n"
                f"SOURCE CLASS: {rec.get('source_class', 'unknown')}\n"
                f"ITEM: {rec.get('item_type') or ''} {rec.get('item_id') or ''}\n"
                + prompts.as_data("document properties", json.dumps(rec.get("doc_props") or {}, ensure_ascii=False,
                                                                   default=str)))
        try:
            ans = kb.shared.llm.json("grade_source", GRADE_SYSTEM + "\n\n" + grade_prompt(cfg),
                                     meta + "\n\n" + prompts.as_data("document text", text))
        except Exception as e:
            # an auxiliary AI step: a failed or unusable reply skips this source (it stays ungraded and
            # is tried again next run); it never stops the night or the other sources
            from .llm import BudgetExceeded, LLMError, LLMQuarantined
            if isinstance(e, BudgetExceeded) or not isinstance(e, LLMError):
                raise
            res.setdefault("failed", []).append(sid)
            if log is not None:
                log.failed.append({"source": f"grade_source {sid}", "scope": "llm",
                                   "error": f"{type(e).__name__}: {str(e)[:200]}"})
            if not isinstance(e, LLMQuarantined):
                break                        # model unreachable: do not wait on the rest tonight
            continue
        g: dict = {}
        why = []
        for x in (ans or {}).get("grades") or [] if isinstance(ans, dict) else []:
            d = dims.get(str(x.get("dimension")))
            if d is None:
                continue
            code = str(x.get("code"))
            g[str(x["dimension"])] = code if code in codes(d) else str(d.get("unknown"))
            if x.get("rationale"):
                why.append(f"{x['dimension']}: {str(x['rationale'])[:300]}")
        for x in (ans or {}).get("fields") or [] if isinstance(ans, dict) else []:
            if x.get("name") in allowed_fields and x.get("value") not in (None, ""):
                g[str(x["name"])] = str(x["value"])[:300]
        if not g:
            continue
        if rec.get("source_class"):
            g.setdefault("source_class", rec["source_class"])
        g["rationale"] = "; ".join(why) or g.get("rationale", "")
        g.update(scheme=scheme(cfg)[0], status="proposed", proposed_by=f"ai:{getattr(kb.shared.llm, 'model', 'ai')}",
                 proposed_at=dt.date.today().isoformat())
        proposals_out[sid] = g
    if not proposals_out:
        return res
    g = kb.git
    today = dt.date.today().isoformat()
    branch = f"grading/{today}-{mdstore.sha(''.join(proposals_out), 6)}"
    base = g.rev(g.main)
    lines = []
    with g.worktree(branch) as wt:
        from .sources import Registry
        reg = Registry(wt.path)
        for sid, gr in proposals_out.items():
            rec = reg.record(sid)
            if rec is None:
                continue
            rec["grading"] = gr
            (reg.dir(sid) / "source.yaml").write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True),
                                                      encoding="utf-8", newline="\n")
            lines.append(f"- `{sid}` {rec.get('title')}: **{grade_text(cfg, gr)}**. {gr.get('rationale', '')[:300]}")
        if not wt.commit_all(f"Proposed source grades for {len(proposals_out)} sources"):
            return res
        wt.push(branch)
    body = ("The AI proposes these source grades (scheme: " + scheme(cfg)[0] + "). Check each grade and its "
            "rationale; edit `grading:` in the source.yaml files on this branch if needed. Merging confirms them. "
            "Grades are separate: a reliable source can pass on unlikely information.\n\n" + "\n".join(lines))
    url = None
    try:
        from .gitops import open_merge_request
        url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                 f"[{kb.name}] proposed source grades ({today})", body)
    except Exception as ex:
        if log is not None:
            log.failed.append({"source": f"merge request {branch}", "error": str(ex)})
    proposals.record_branch(kb, branch, "grading", base, f"source grades ({len(proposals_out)})", url,
                            {"sources": sorted(proposals_out)})
    res.update(proposed=sorted(proposals_out), branch=branch, merge_request=url)
    return res


def stamp_grades(kb) -> list[str]:
    """After a grading branch is merged: status proposed -> confirmed, confirmed_by = who merged."""
    from .curator import _merger
    done = []
    for sid in kb.registry.all_ids():
        rec = kb.registry.record(sid) or {}
        g = rec.get("grading")
        if not isinstance(g, dict) or g.get("status") != "proposed":
            continue
        p = kb.registry.dir(sid) / "source.yaml"
        who = _merger(kb.repo_path, p)
        if not who:
            continue                 # still only on its branch, or written straight to main by hand
        g.update(status="confirmed", confirmed_by=who, confirmed_at=dt.date.today().isoformat())
        p.write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
        done.append(sid)
    return done


# ------------------------------------------------------------------ F4 probability language
def vocabulary(cfg: dict, s=None) -> tuple[str, dict]:
    p = cfg.get("probability") or {}
    name = (s.get("tradecraft.vocabulary", "") if s is not None else "") or p.get("active") or "phia"
    return name, (p.get("vocabularies") or {}).get(name) or {}


def _terms(v: dict) -> list[tuple[str, dict]]:
    out = []
    for b in v.get("bands") or []:
        for t in [b.get("term"), *(b.get("aliases") or []), *(b.get("he") or [])]:
            if t:
                out.append((str(t), b))
    return sorted(out, key=lambda x: -len(x[0]))


def _find(term: str, text: str) -> list[tuple[int, int]]:
    if term.isascii():
        pat = r"(?<![\w])" + re.escape(term) + r"(?![\w])"
        return [(m.start(), m.end()) for m in re.finditer(pat, text, re.I)]
    return [(m.start(), m.end()) for m in re.finditer(re.escape(term), text)]


def _strip_quotes(text: str) -> str:
    """Leave out quoted source text, block quotes, tables and code: only the writer's own words are linted."""
    keep = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith((">", "|", "```", "[^")):
            continue
        keep.append(ln)
    t = "\n".join(keep)
    t = re.sub(r"\"[^\"\n]*\"|“[^”\n]*”|״[^״\n]*״", " ", t)
    return re.sub(r"\[[^\]]*\]", " ", t)


def _sentences(text: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", text) if x.strip()]


def _any(pats: dict, sent: str) -> str | None:
    for lang, ps in (pats or {}).items():
        for p in ps or []:
            try:
                m = re.search(p, sent, re.I)
            except re.error:
                continue
            if m:
                return m.group(0).strip() or p
    return None


def lint(text: str, cfg: dict, s=None, require_confidence: bool | None = None) -> list[dict]:
    """Probability-language problems in a writer's text: {kind, sentence, detail, severity}.
    kinds: vague_hedge, other_scale_term, mixed_confidence_likelihood, number_outside_band,
    confidence_without_reason, no_confidence (finding only, when required)."""
    p = cfg.get("probability") or {}
    vname, voc = vocabulary(cfg, s)
    mine = _terms(voc)
    mine_terms = {mdstore.fold(t) for t, _ in mine}
    others = []
    for oname, ov in (p.get("vocabularies") or {}).items():
        if oname != vname:
            others += [(t, oname) for t, _ in _terms(ov) if mdstore.fold(t) not in mine_terms]
    others.sort(key=lambda x: -len(x[0]))
    out = []
    conf_seen = False
    for sent in _sentences(_strip_quotes(text)):
        short = sent[:160]
        hedge = _any(p.get("vague_hedges") or {}, sent)
        used: list[tuple[str, dict]] = []
        taken: list[tuple[int, int]] = []
        everything = sorted([(t, b, None) for t, b in mine] + [(t, None, o) for t, o in others],
                            key=lambda x: -len(x[0]))         # longest first: "very likely" before "likely"
        for t, b, oname in everything:
            for a, z in _find(t, sent):
                if any(a < tz and z > ta for ta, tz in taken):
                    continue
                taken.append((a, z))
                if oname is None:
                    used.append((t, b))
                    continue
                out.append({"kind": "other_scale_term", "sentence": short, "severity": "warning",
                            "detail": f"'{t}' belongs to {oname}; use the {vname} terms "
                                      f"({', '.join(b.get('term') for b in voc.get('bands') or [])})"})
        if hedge and not used:
            out.append({"kind": "vague_hedge", "sentence": short, "severity": "warning",
                        "detail": f"'{hedge}' hides how likely you think it is; use a {vname} term"})
        conf = _any(p.get("confidence_markers") or {}, sent)
        if conf:
            conf_seen = True
            if used:
                out.append({"kind": "mixed_confidence_likelihood", "sentence": short, "severity": "warning",
                            "detail": "likelihood and confidence in one sentence; say how likely in one sentence "
                                      "and how confident (and why) in another"})
            if (p.get("confidence") or {}).get("rationale_required", True) and \
                    not _any(p.get("rationale_markers") or {}, sent):
                out.append({"kind": "confidence_without_reason", "sentence": short, "severity": "warning",
                            "detail": "a confidence level needs its reason in the same sentence"})
        for t, b in used:
            for m in re.finditer(r"(\d{1,3}(?:\.\d+)?)\s?%", sent):
                v = float(m.group(1))
                if not (float(b.get("min", 0)) <= v <= float(b.get("max", 100))):
                    out.append({"kind": "number_outside_band", "sentence": short, "severity": "warning",
                                "detail": f"{m.group(0)} is outside '{b.get('term')}' ({b.get('min')}-{b.get('max')}%)"})
    req = (p.get("findings") or {}).get("require_confidence", False) if require_confidence is None else require_confidence
    if req and not conf_seen:
        out.append({"kind": "no_confidence", "sentence": "", "severity": "error",
                    "detail": "state a confidence level (high / medium / low) with its reason"})
    return out


def prompt_rules(cfg: dict, s=None) -> str:
    """Short writing rules for AI prompts: the likelihood scale, confidence, time qualifiers."""
    vname, voc = vocabulary(cfg, s)
    bands = "; ".join(f"{b.get('term')} {b.get('min')}-{b.get('max')}%" for b in voc.get("bands") or [])
    levels = ", ".join(((cfg.get("probability") or {}).get("confidence") or {}).get("levels") or {})
    qs = ", ".join(f"'{q.get('name')}' ({q.get('meaning')})" for q in (cfg.get("time") or {}).get("qualifiers") or [])
    return ("TRADECRAFT: When you judge how likely something is, use only these terms (" + vname + "): " + bands
            + ". Say how confident you are (" + levels + ") in a separate sentence, with the reason. Do not use "
            "vague hedges (may, might, could, possibly). Keep information apart from assumptions, and say "
            "which is which. Dates: keep 'as of' dates; time words change what a date means: " + qs + ".")


def activate(kb) -> None:
    """Put the tradecraft writing rules into this KB's AI prompts (llm.TRADECRAFT; [tradecraft] prompt_rules)."""
    from . import llm as llm_mod
    try:
        text = prompt_rules(load(kb.repo_path), kb.s) if on(kb.s, "prompt_rules") else ""
    except Exception:
        text = ""
    llm_mod.TRADECRAFT.set(text)


# ------------------------------------------------------------------ findings: source summary and change log
def source_summary(kb, fact_ids: list[str], cite_keys: list[str] | None = None) -> str:
    """One statement for a finding: how many sources and independent originators, their grades, gaps."""
    cfg = load(kb.repo_path)
    reg = _CachedRegistry(kb.registry)
    sids, single, stale, dates = set(), [], [], []
    groups_total = 0
    fd = _finding_dates(kb.repo_path)
    for fid in fact_ids:
        hit = kb.store.find_fact(fid)
        if not hit:
            continue
        f = hit[1]
        c = corroborate(kb.repo_path, f, kb.s, reg, cfg, fd)
        groups_total += c["independent"]
        sids |= {str(ev.get("cite", "")).split("@")[0] for ev in f.get("evidence", [])}
        if c["independent"] < c["min_independent"]:
            single.append(fid)
        if f.get("status") == "needs_recheck":
            stale.append(fid)
        dates += [norm_date(ev.get("as_of")) for ev in f.get("evidence", []) if norm_date(ev.get("as_of"))]
    sids |= {str(k).split("@")[0] for k in cite_keys or []}
    grades: dict[str, int] = {}
    for sid in sorted(sids):
        g = source_grading(reg, sid)
        txt = ", ".join(str(g.get(k)) for k in dimensions(cfg, "source") if g.get(k) not in (None, "")) or "ungraded"
        grades[txt] = grades.get(txt, 0) + 1
    parts = [f"{len(fact_ids)} facts from {len(sids)} sources"]
    if fact_ids:
        parts.append(f"{len(single)} of them rest on a single independent originator" if single
                     else "every fact has at least two independent originators")
    parts.append("source grades: " + ", ".join(f"{k} x{v}" for k, v in sorted(grades.items())))
    if dates:
        parts.append(f"evidence dated {min(dates)} to {max(dates)}")
    if stale:
        parts.append(f"{len(stale)} need re-checking")
    return "Sources: " + "; ".join(parts) + "."


# ------------------------------------------------------------------ explain_fact / get_entity view
def fact_view(kb, e, f: dict, cfg: dict | None = None) -> dict:
    """Tradecraft for one fact: corroboration, credibility (given or suggested), time, owner, source grades."""
    cfg = cfg or load(kb.repo_path)
    c = corroborate(kb.repo_path, f, kb.s, kb.registry, cfg)
    fname, _ = fact_credibility_dim(cfg)
    out = {"independent_originators": c["independent"], "sources": c["sources"],
           "circular_reporting": c["circular"], "needs_for_verified": c["min_independent"]}
    if fname:
        if f.get(fname) not in (None, ""):
            out["credibility"] = f[fname]
        else:
            out["credibility_suggested"] = suggest_credibility(cfg, f, c)
    out["info_type"] = f.get("info_type", "information")
    for k in ("deception_risk", "rank", "review_by", "recorded_at", "valid_from", "valid_until", "reconfirmed_by"):
        if f.get(k) not in (None, ""):
            out[k] = f[k]
    o = owner(cfg, e, f)
    if o:
        out["owner"] = o
    grades = {}
    for sid in {str(ev.get("cite", "")).split("@")[0] for ev in f.get("evidence", [])}:
        g = source_grading(kb.registry, sid)
        grades[sid] = grade_text(cfg, g) or "ungraded"
    out["source_grades"] = grades
    return out


# ------------------------------------------------------------------ digest and stats
def digest_lines(kb, extra: dict | None = None) -> list[str]:
    if not on(kb.s, "enabled"):
        return []
    cfg = load(kb.repo_path)
    reg = _CachedRegistry(kb.registry)
    sids = reg.all_ids()
    graded = sum(1 for sid in sids if source_grading(reg, sid))
    fd = _finding_dates(kb.repo_path)
    live = [(e, f) for e in kb.store.all() for f in e.facts if f.get("status") in APPROVED]
    two = sum(1 for _e, f in live if corroborate(kb.repo_path, f, kb.s, reg, cfg, fd)["independent"] >= 2)
    L = ["", "## Tradecraft", "",
         f"- Graded sources: {graded} of {len(sids)}; approved facts with 2+ independent originators: "
         f"{two} of {len(live)}"]
    extra = extra or {}
    for key, what in (("grading", "AI source-grade proposals"), ("recheck", "Re-confirm facts past review-by")):
        r = extra.get(key) or {}
        if r.get("branch"):
            L.append(f"- {what}: branch {r['branch']} {r.get('merge_request') or ''}".rstrip())
    if extra.get("grades_confirmed"):
        L.append(f"- Source grades confirmed by merge: {len(extra['grades_confirmed'])}")
    if extra.get("reconfirmed"):
        L.append(f"- Facts re-confirmed by their owner: {len(extra['reconfirmed'])}")
    for title, items in (("Status changed by independent-originator count", extra.get("status_changes") or []),
                         ("Circular reporting found", extra.get("circular") or circular_report(kb, 20)),
                         ("Review-by passed (lapsed to needs_recheck until re-confirmed)", extra.get("review_due") or []),
                         ("Sources missing required grading fields", required_missing(cfg, reg)[:30]),
                         ("Tradecraft file problems", validate(cfg))):
        if items:
            L += ["", f"### {title}", ""] + [f"- {x}" for x in items]
    return L


def nightly(kb, log) -> dict:
    """The tradecraft steps of the nightly run (on main, after pulling): stamp merged grades and
    re-confirmations, recompute statuses, lapse facts past review-by, propose AI grades."""
    out: dict = {}
    if not on(kb.s, "enabled"):
        return out
    out["grades_confirmed"] = stamp_grades(kb) if on(kb.s, "grading") else []
    out["reconfirmed"] = stamp_reconfirmed(kb)
    kb.reload()
    out["status_changes"] = refresh_statuses(kb)
    if out["grades_confirmed"] or out["reconfirmed"] or out["status_changes"]:
        if kb.git.commit_all(f"Tradecraft: {len(out['grades_confirmed'])} grades confirmed, "
                             f"{len(out['reconfirmed'])} facts re-confirmed, "
                             f"{len(out['status_changes'])} statuses recomputed"):
            kb.git.push_main()
    kb.reload()
    lp = lapse(kb, log)
    out["review_due"] = lp["listed"]
    out["lapsed"] = lp["lapsed"]
    out["recheck"] = {"branch": lp["branch"], "merge_request": lp["merge_request"]}
    kb.reload()
    try:
        out["grading"] = propose_grades(kb, log)
    except Exception as e:
        from .llm import BudgetExceeded
        if isinstance(e, BudgetExceeded):
            raise
        from .llm import LLMError
        log.failed.append({"source": "grade_source", "scope": "llm" if isinstance(e, LLMError) else "run",
                           "error": f"{type(e).__name__}: {e}"})
    return out
