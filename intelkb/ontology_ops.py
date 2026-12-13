"""Ontology method (research group C): relation queue (C3), one-value rules from data (C4),
version stamps and migration (C5). Competency questions (C1) are in questions.py; the standard
vocabularies (C2) in ontology.py. See docs/ONTOLOGY_GUIDE.md.
"""
from __future__ import annotations

import collections
import datetime as dt
from pathlib import Path

import yaml

from . import mdstore
from .ontology import Ontology, fold_name

QUEUE_FILE = "ontology/candidate_properties.yaml"


# ------------------------------------------------------------------ helpers
def _get(s, key, default):
    try:
        return s.get(key, default) if s is not None else default
    except Exception:
        return default


def propose_branch(kb, stem: str, write, title: str, body: str, log=None) -> dict:
    """Make a change on a new branch from main (never main), push it, open a merge request.
    write(repo_path) -> list of changed relative paths. Returns {branch, merge_request, changed}."""
    from . import proposals
    from .gitops import open_merge_request
    g = kb.git
    branch, n = stem, 2
    while g.remote_head(branch) is not None or g.rev(branch) is not None:
        branch, n = f"{stem}-{n}", n + 1
    base_commit = g.rev(g.main)
    url = None
    with g.worktree(branch) as wt:
        changed = write(Path(wt.path)) or []
        if not wt.commit_all(title):
            return {"branch": None, "merge_request": None, "changed": []}
        wt.push(branch)
        full = body + proposals.footer(proposals.describe_base(g, base_commit, branch))
        try:
            url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                     f"[{kb.name}] {title}", full)
        except Exception as e:
            if log is not None:
                log.failed.append({"source": f"merge request {branch}", "error": str(e)})
    proposals.record_branch(kb, branch, "ontology", base_commit, title, url)
    return {"branch": branch, "merge_request": url, "changed": changed}


# ------------------------------------------------------------------ C3: relation names fixed after approval
def map_relation(onto: Ontology, f: dict, s=None, llm=None) -> tuple[str | None, str]:
    """The approved property for an extracted fact's relation name: (property or None, how).
    how: exact | deprecated | label | similar | llm | none. Names and labels first (no model call);
    with [ontology] canonicalize_llm = true the model confirms a similar name or picks one for an
    unknown name (EDC "canonicalize" step), else unknown names go to the candidate-property queue."""
    name = str(f.get("property") or "")
    prop, how = onto.canonical_property(name, float(_get(s, "ontology.canonicalize_min", 90)))
    if how in ("exact", "deprecated", "label"):
        return prop, how
    if llm is None or not bool(_get(s, "ontology.canonicalize_llm", False)):
        return prop, how
    from . import prompts
    opts = "\n".join(f"- {p.name}: {p.comment}" for p in onto.props.values() if p.name not in onto.deprecated)
    try:
        ans = llm.json("relation_map", prompts.RELATION_MAP_SYSTEM,
                       f"RELATION NAME: {name}\nPROPERTIES:\n{opts}\n\n"
                       + prompts.as_data("statement", f"{f.get('subject')} | {name} | {f.get('object')}\n"
                                                      f"QUOTE: {f.get('quote', '')}"))
    except Exception as e:
        from .llm import BudgetExceeded
        if isinstance(e, BudgetExceeded):
            raise
        return prop, how
    pick = str((ans or {}).get("property") or "") if isinstance(ans, dict) else ""
    if pick in onto.props and pick not in onto.deprecated:
        return pick, "llm"
    return None, "none"


def queue_relations(repo: Path, source_id: str, items: list[dict], onto: Ontology | None = None) -> int:
    """Add relation names that fit no approved property to ontology/candidate_properties.yaml
    (the queue for the next ontology version; a person decides). items: {property|suggested_property,
    statement|quote, subject, object}. Returns how many entries were added or updated."""
    items = [i for i in items if isinstance(i, dict) and (i.get("property") or i.get("suggested_property"))]
    if not items:
        return 0
    p = Path(repo) / QUEUE_FILE
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None
    data = data if isinstance(data, dict) else {}
    rows = {r["name"]: r for r in data.get("properties") or [] if isinstance(r, dict) and r.get("name")}
    today = dt.date.today().isoformat()
    n = 0
    for it in items:
        raw = str(it.get("property") or it.get("suggested_property"))
        name = mdstore.slug(fold_name(raw)).replace("-", "_")[:60] or "unnamed"
        r = rows.setdefault(name, {"name": name, "status": "open", "seen": 0, "first_seen": today,
                                   "sources": [], "examples": []})
        if r.get("status") != "open":
            continue
        r["last_seen"] = today
        if source_id not in r["sources"]:          # seen = number of documents (re-extraction does not count)
            r["seen"] = int(r.get("seen", 0)) + 1
            r["sources"].append(source_id)
            r["sources"] = r["sources"][-20:]
        ex = str(it.get("statement") or it.get("quote") or
                 f"{it.get('subject', '')} {raw} {it.get('object', '')}").strip()[:300]
        if ex and ex not in r["examples"] and len(r["examples"]) < 5:
            r["examples"].append(ex)
        if onto is not None and "nearest" not in r:
            prop, how = onto.canonical_property(raw, 0)
            if prop:
                from rapidfuzz import fuzz
                r["nearest"] = f"{prop} ({int(fuzz.ratio(fold_name(raw), fold_name(prop)))}%)"
        n += 1
    out = {"note": "Relation names that fit no approved property (research C3). A person decides at the next "
                   "ontology version: add a property to core.ttl (status: added), map it to an existing one "
                   "(add the name as skos:altLabel of that property; status: mapped) or reject it (status: rejected).",
           "properties": sorted(rows.values(), key=lambda r: (-int(r.get("seen", 0)), r["name"]))}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8", newline="\n")
    return n


def load_queue(repo: Path) -> list[dict]:
    p = Path(repo) / QUEUE_FILE
    if not p.exists():
        return []
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return [r for r in d.get("properties") or [] if isinstance(r, dict)]


# ------------------------------------------------------------------ C4: one-value rules from data
def cardinality(kb, include_candidates: bool = True) -> dict:
    """For each property: on how many subjects it has one value vs several (current facts, plus the
    extracted candidates when include_candidates). Suggests owl:FunctionalProperty from the data, not the AI:
    'single' when at least [ontology] functional_min_share of subjects (and at least functional_min_entities)
    have one value; 'multi' when fewer. A person confirms by editing core.ttl through a merge request."""
    s, onto = kb.s, kb.ontology
    min_share = float(_get(s, "ontology.functional_min_share", 0.95))
    min_ent = int(_get(s, "ontology.functional_min_entities", 5))
    values: dict[str, dict[str, set]] = collections.defaultdict(lambda: collections.defaultdict(set))
    for e in kb.store.all():
        for f in e.live_facts():
            if f.get("status") in ("superseded", "retired"):
                continue
            values[f["property"]][e.id].add(mdstore.fold(str(f["value"])))
    if include_candidates:
        from . import facts
        by_source: dict[tuple, set] = collections.defaultdict(set)
        for c in facts.load_candidates(kb.repo_path):
            subj = mdstore.fold(str(c.get("subject", "")))
            if not subj:
                continue
            # one document stating two values at the same time is the strongest evidence of 'multi';
            # values from different documents may be changes over time, so they count per document
            src = str(c.get("cite", "")).split("@")[0]
            by_source[(c.get("property"), subj, src)].add(mdstore.fold(str(c.get("object", ""))))
        for (prop, subj, _src), vals in by_source.items():
            key = f"cand:{subj}"
            if len(vals) > 1 or key not in values[prop]:
                values[prop][key] |= vals if len(vals) > 1 else set(list(vals)[:1])
    rows = []
    for prop in sorted(set(values) | set(onto.props)):
        subj = values.get(prop, {})
        n = len(subj)
        multi = sum(1 for v in subj.values() if len(v) > 1)
        share = (n - multi) / n if n else None
        if n < min_ent:
            suggest = "not enough data"
        elif share >= min_share:
            suggest = "single"
        else:
            suggest = "multi"
        declared = onto.functional(prop) if prop in onto.props else None
        change = None
        if suggest == "single" and declared is False:
            change = "make single-valued (owl:FunctionalProperty)"
        elif suggest == "multi" and declared:
            change = "remove owl:FunctionalProperty"
        examples = [k for k, v in subj.items() if len(v) > 1][:3]
        rows.append({"property": prop, "in_ontology": prop in onto.props, "subjects": n, "with_several_values": multi,
                     "share_single": round(share, 3) if share is not None else None, "declared_single": declared,
                     "data_says": suggest, "suggested_change": change, "examples": examples})
    return {"min_share": min_share, "min_entities": min_ent, "properties": rows}


def cardinality_report(kb, out: Path | None = None) -> Path:
    r = cardinality(kb)
    lines = [f"# One-value rules from the data: {kb.name}, {dt.date.today().isoformat()}", "",
             "Which properties can have only one value per subject (owl:FunctionalProperty), decided from what was "
             "extracted, not from the AI (research C4). A person confirms each change in `ontology/core.ttl` "
             "through a merge request.", "",
             f"Rule: single when at least {r['min_share']:.0%} of subjects have one value and at least "
             f"{r['min_entities']} subjects are known.", "",
             "| Property | Subjects | With several values | Data says | Declared single | Suggested change |",
             "| --- | --- | --- | --- | --- | --- |"]
    for x in r["properties"]:
        lines.append(f"| {x['property']}{'' if x['in_ontology'] else ' (not in ontology)'} | {x['subjects']} | "
                     f"{x['with_several_values']} | {x['data_says']} | {x['declared_single']} | "
                     f"{x['suggested_change'] or '-'} |")
    p = out or (kb.repo_path / "discovery" / "cardinality.md")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return p


# ------------------------------------------------------------------ C5: migration after a new version
def migration_plan(store, onto: Ontology) -> dict:
    """What a migration would re-map: entity types and fact properties that are deprecated with a
    replacement. Facts whose term is deprecated without a replacement are listed for a person."""
    plan = {"types": [], "properties": [], "no_replacement": []}
    for e in store.all():
        if e.type in onto.deprecated:
            rep = onto.current(e.type)
            (plan["types"] if rep else plan["no_replacement"]).append(
                {"entity": e.id, "from": e.type, "to": rep})
        for f in e.facts:
            prop = f.get("property")
            if prop in onto.deprecated:
                rep = onto.current(prop)
                (plan["properties"] if rep else plan["no_replacement"]).append(
                    {"entity": e.id, "fact": f.get("id"), "from": prop, "to": rep})
    return plan


def _apply_migration(repo: Path, onto: Ontology, actor: str) -> list[str]:
    from .entities import EntityStore
    store = EntityStore(repo)
    changed = []
    for e in store.all():
        touched = False
        if e.type in onto.deprecated and onto.current(e.type):
            e.meta.setdefault("type_history", []).append({"from": e.type, "at": dt.date.today().isoformat(),
                                                          "ontology_version": onto.version})
            e.type = onto.current(e.type)
            touched = True
        for f in e.facts:
            prop = f.get("property")
            rep = onto.current(prop) if prop in onto.deprecated else None
            if rep:
                # the fact id stays the same: wiki pages, findings and usage counts cite it
                f["property_before_migration"] = prop
                f["property"] = rep
                f["migrated_to_ontology"] = onto.version
                touched = True
        if touched:
            store.upsert(e, actor)
            changed.append(store.path_of(e.id).relative_to(repo).as_posix())
    return changed


def migrate(kb, dry_run: bool = False, log=None) -> dict:
    """Re-map facts and entity types from deprecated terms to their replacements (dcterms:isReplacedBy),
    on a branch with a merge request (never main). Old values are kept on each fact for the record."""
    onto = kb.ontology
    plan = migration_plan(kb.store, onto)
    res = {"kb": kb.name, "ontology_version": onto.version, "types": len(plan["types"]),
           "properties": len(plan["properties"]), "no_replacement": plan["no_replacement"][:50],
           "dry_run": dry_run, "branch": None, "merge_request": None}
    if dry_run or not (plan["types"] or plan["properties"]):
        res["plan"] = {k: v[:50] for k, v in plan.items()}
        return res
    today = dt.date.today().isoformat()
    body = (f"Re-maps facts and entity types from deprecated ontology terms to their replacements "
            f"(ontology {onto.version}). Each changed fact keeps `property_before_migration`; each entity "
            f"keeps `type_history`.\n\n- entity types: {len(plan['types'])}\n- fact properties: "
            f"{len(plan['properties'])}\n- deprecated without replacement (left for a person): "
            f"{len(plan['no_replacement'])}\n")
    made = propose_branch(kb, f"ontology/migrate-{onto.version}-{today}",
                          lambda repo: _apply_migration(repo, onto, "intelkb-bot"),
                          f"Ontology migration to {onto.version}", body, log)
    res.update(branch=made["branch"], merge_request=made["merge_request"], files=len(made["changed"]))
    try:
        from . import kblog
        kblog.log_event(kb, "ontology", f"migration to {onto.version}: {made['branch']}")
    except Exception:
        pass
    return res
