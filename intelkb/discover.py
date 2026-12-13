"""Discovery: study a sample of the real sources and propose the KB's configuration.

Writes, on a review branch:
  discovery/DISCOVERY_REPORT.md      profile, proposals, reasoning, evidence
  discovery/proposed_core.ttl        proposed ontology (replace ontology/core.ttl after review)
  discovery/ontology_trace.md        each proposed term: the questions it serves, its evidence, what was cut

Ontology method (research C1-C4, docs/ONTOLOGY_GUIDE.md): with approved competency questions
(ontology/competency_questions.yaml) the model works ONE question at a time ([ontology] discovery =
"questions"), may only specialise the standard vocabularies (ontology/vocab), and every term must
serve a question and appear in >= [ontology] min_docs sample documents. Size caps: max_classes,
max_properties, max_depth, max_children (topic tree). Single-valued properties are never taken
from the AI: `intelkb ontology-stats` decides them from extracted data.
  discovery/proposed_tree.yaml       proposed topic tree (copy to wiki/_tree.yaml after review)
  discovery/proposed_settings.toml   suggested setting changes
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import random
import re
from pathlib import Path

import yaml

from . import mdstore, parsers, prompts, rag_client
from .kb import KB
from .pipeline import scan_files, watchlist


def _profile(kb: KB, files: list[Path]) -> dict:
    by_ext = collections.Counter(p.suffix.lower() for p in files)
    sizes = [p.stat().st_size for p in files]
    ocr = [str(p) for p in files if p.suffix.lower() in (".pdf", *parsers.IMAGE_EXT) and parsers.needs_ocr(p, kb.s)]
    hashes = collections.Counter(mdstore.file_sha(p) for p in files)
    return {"files": len(files), "by_type": dict(by_ext.most_common()),
            "total_mb": round(sum(sizes) / 2**20, 1), "median_kb": round(sorted(sizes)[len(sizes) // 2] / 1024, 1) if sizes else 0,
            "need_ocr": len(ocr), "need_ocr_examples": ocr[:10],
            "exact_duplicates": sum(c - 1 for c in hashes.values() if c > 1)}


def _sample(files: list[Path], n: int) -> list[Path]:
    by_folder = collections.defaultdict(list)
    for p in files:
        by_folder[(p.parent, p.suffix.lower())].append(p)
    groups = list(by_folder.values())
    random.Random(7).shuffle(groups)
    out = []
    while len(out) < n and any(groups):
        for g in groups:
            if g and len(out) < n:
                out.append(g.pop(random.Random(len(out)).randrange(len(g))))
    return out


def run(kb: KB, sample_size: int = 40, rag_queries: list[str] | None = None) -> Path:
    s, llm = kb.s, kb.shared.llm
    files = scan_files(kb)
    profile = _profile(kb, files)
    samples, texts = [], []
    for i, p in enumerate(_sample(files, sample_size)):
        try:
            parsed = parsers.parse(p, s)
            text = parsed.text
        except Exception as e:
            text = f"(could not parse: {e})"
            parsed = None
        lengths = len(text)
        samples.append({"id": f"S{i + 1}", "path": str(p), "chars": lengths,
                        "parser": parsed.parser if parsed else None,
                        "ocr_pages": parsed.ocr_pages if parsed else 0})
        texts.append(f"=== SAMPLE S{i + 1}: {p.name} ===\n{text[:3500]}")
    rag = []
    for q in rag_queries or []:
        try:
            for h in rag_client.search(s, q, 5):
                rag.append(f"=== CONFLUENCE (query '{q}'): {h['title']} ===\n{h['text'][:1500]}")
        except Exception as e:
            rag.append(f"(Confluence RAG unavailable: {e})")
    corpus = "\n\n".join(texts + rag)
    budget = int(s.get("llm.max_input_chars", 60000))
    proposal = llm.json("discover", prompts.DISCOVER_SYSTEM,
                        f"CURRENT ONTOLOGY:\n{kb.ontology.prompt_text()}\n\nWATCHLIST: {json.dumps(watchlist(kb))}\n"
                        f"PROFILE: {json.dumps(profile)}\n\nSAMPLES:\n" + prompts.as_data("document samples", corpus[:budget]))
    out = kb.repo_path / "discovery"
    out.mkdir(parents=True, exist_ok=True)
    from . import questions as cq_mod
    cqs = cq_mod.active(cq_mod.load(kb.repo_path, s), include_starter=False)
    mode = str(s.get("ontology.discovery", "questions"))
    if mode == "questions" and cqs:
        model = model_by_questions(kb, cqs, corpus[:budget], len(samples))
    else:
        model = from_proposal(proposal, kb)
        model["mode"] = "whole" if mode != "questions" else "whole (no approved competency questions yet)"
    (out / "proposed_core.ttl").write_text(_ttl(model, kb.ontology.version), encoding="utf-8", newline="\n")
    (out / "ontology_trace.md").write_text(_trace(model), encoding="utf-8", newline="\n")
    max_children = int(s.get("ontology.max_children", 7))
    tree = [{"id": mdstore.slug(t.get("topic", "topic")), "title": t.get("topic"), "parent": None,
             "keywords": [t.get("topic")]} for t in proposal.get("topic_tree") or [] if isinstance(t, dict)]
    for t in list(proposal.get("topic_tree") or []):
        if not isinstance(t, dict):
            continue
        for sub in (t.get("subtopics") or [])[:max_children]:
            name = sub if isinstance(sub, str) else sub.get("topic", "")
            tree.append({"id": mdstore.slug(f"{t.get('topic')}-{name}"), "title": name,
                         "parent": mdstore.slug(t.get("topic", "topic")), "keywords": [name]})
    (out / "proposed_tree.yaml").write_text(yaml.safe_dump({"topics": tree}, sort_keys=False, allow_unicode=True),
                                            encoding="utf-8")
    (out / "proposed_settings.toml").write_text(
        "# Suggested changes; merge into config/settings.toml after review\n[cards]\nfields = "
        + json.dumps(proposal.get("card_fields") or s.get("cards.fields")) + "\n"
        + f"# chunking advice: {proposal.get('chunking', '')}\n", encoding="utf-8")
    L = [f"# Discovery report: {kb.name}, {dt.date.today().isoformat()}", "",
         "Proposals below are AI-generated from a sample. Review, edit, then copy the approved files into place "
         "(see DISCOVERY_TASK.md).", "", "## Source profile", "", "```json", json.dumps(profile, indent=1), "```", "",
         "## Samples read", ""] + [f"- {x['id']}: {x['path']} ({x['chars']} chars, {x['parser']}"
                                   f"{', OCR ' + str(x['ocr_pages']) if x['ocr_pages'] else ''})" for x in samples]
    L += ["", "## Ontology", "", f"Method: {model['mode']}. {len(model['classes'])} classes, "
          f"{len(model['properties'])} properties proposed; {len(model['cut'])} cut (evidence, caps, structure). "
          "Details per term: `discovery/ontology_trace.md`. Single-valued properties: run "
          "`intelkb ontology-stats` after a pilot extraction (decided from data, not by the AI)."]
    for key, title in (("alias_patterns", "Alias patterns"), ("ingest_first", "Ingest first"),
                       ("risks", "Risks and caveats")):
        L += ["", f"## {title}", ""]
        for it in proposal.get(key) or []:
            L.append(f"- {json.dumps(it, ensure_ascii=False) if isinstance(it, dict) else it}")
    L += ["", "## Topic tree", ""] + [("  " if t["parent"] else "") + f"- {t['title']}" for t in tree]
    # --- glossary for SCHEMA.md (schema.py): new terms only; a person adds them (review kind schema)
    from . import schema as schema_mod
    gl = schema_mod.glossary_proposal(schema_mod.load(kb.repo_path), proposal.get("glossary") or [])
    (out / "proposed_glossary.md").write_text(
        "# Proposed glossary entries for SCHEMA.md\n\nAI-proposed from the sample. Check each, then add the "
        "good ones under '## 8. Glossary' in SCHEMA.md through a merge request.\n\n" + "\n".join(gl) + "\n",
        encoding="utf-8", newline="\n")
    L += ["", "## Glossary (proposed for SCHEMA.md)", ""] + (gl or ["(no new terms)"])
    L += ["", "## Card fields", "", ", ".join(map(str, proposal.get("card_fields") or [])), "",
          "## Chunking", "", str(proposal.get("chunking", "")), "", "## Notes", "", str(proposal.get("notes", ""))]
    (out / "DISCOVERY_REPORT.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    return out / "DISCOVERY_REPORT.md"


# ------------------------------------------------------------------ ontology modelling (C1-C4)
def _cls_name(n: str) -> str:
    n = str(n or "").strip()
    if ":" in n:
        return n
    return "".join(w[:1].upper() + w[1:] for w in re.split(r"[^\w]+", n) if w) or "Thing"


def _prop_name(n: str) -> str:
    return mdstore.slug(re.sub(r"([a-z])([A-Z])", r"\1_\2", str(n or ""))).replace("-", "_") or "related"


DATA_RANGES = {"string": "xsd:string", "text": "xsd:string", "literal": "xsd:string", "value": "xsd:string",
               "date": "xsd:date", "datetime": "xsd:dateTime", "number": "xsd:decimal", "integer": "xsd:integer",
               "boolean": "xsd:boolean", "year": "xsd:gYear"}


def _merge(model: dict, kind: str, item: dict, cq: str | None) -> None:
    name = _cls_name(item.get("name")) if kind == "classes" else _prop_name(item.get("name"))
    if ":" in name:                                   # a standard term itself: reuse, do not redefine
        return
    cur = model[kind].setdefault(name, {"name": name, "questions": [], "evidence": set(), "definition": "",
                                        "parent": None, "domain": [], "range": [], "example": ""})
    if cq and cq not in cur["questions"]:
        cur["questions"].append(cq)
    cur["evidence"] |= {str(e) for e in item.get("evidence") or []}
    for k in ("definition", "example"):
        if item.get(k) and not cur[k]:
            cur[k] = " ".join(str(item[k]).split())[:300]
    if item.get("parent") and not cur["parent"]:
        cur["parent"] = str(item["parent"]).strip()
    for k in ("domain", "range"):
        v = item.get(k)
        if v and str(v) not in cur[k]:
            cur[k].append(str(v))


def model_by_questions(kb, cqs: list[dict], corpus: str, n_samples: int) -> dict:
    """One call per approved competency question (memoryless apart from the names of terms so far),
    then merge, check and cap (C1). The model only specialises standard vocabulary terms (C2)."""
    s, llm = kb.s, kb.shared.llm
    vocab = kb.ontology.vocab()
    model = {"mode": f"questions ({len(cqs)} approved)", "classes": {}, "properties": {}, "cut": []}
    std = vocab.prompt_text(int(s.get("ontology.vocab_prompt_terms", 200)))
    per_q = max(4000, len(corpus) // 2)
    for q in cqs:
        so_far = ", ".join(sorted(model["classes"])) + " | " + ", ".join(sorted(model["properties"]))
        try:
            ans = llm.json("discover_cq", prompts.DISCOVER_CQ_SYSTEM,
                           f"QUESTION {q['id']}: {q['question']}\n\nTERMS SO FAR: {so_far or '(none)'}\n\n{std}\n\n"
                           "SAMPLES:\n" + prompts.as_data("document samples", corpus[:per_q]))
        except Exception as e:
            from .llm import BudgetExceeded
            if isinstance(e, BudgetExceeded):
                raise
            model["cut"].append({"term": q["id"], "why": f"model call failed: {type(e).__name__}"})
            continue
        for it in (ans.get("classes") or []) if isinstance(ans, dict) else []:
            if isinstance(it, dict) and it.get("name"):
                _merge(model, "classes", it, q["id"])
        for it in (ans.get("properties") or []) if isinstance(ans, dict) else []:
            if isinstance(it, dict) and it.get("name"):
                _merge(model, "properties", it, q["id"])
    return check_model(model, s, vocab, n_samples)


def from_proposal(p: dict, kb) -> dict:
    """The one-shot proposal ([ontology] discovery = "whole", or no approved questions yet) in the same
    shape, through the same checks and caps."""
    model = {"mode": "whole", "classes": {}, "properties": {}, "cut": []}
    for c in p.get("entity_types") or []:
        if isinstance(c, dict) and c.get("name"):
            _merge(model, "classes", c, None)
    for pr in p.get("properties") or []:
        if isinstance(pr, dict) and pr.get("name"):
            _merge(model, "properties", pr, None)
    return check_model(model, kb.s, kb.ontology.vocab(), None)


def check_model(model: dict, s, vocab, n_samples: int | None) -> dict:
    """Evidence, structure and size caps. Everything removed is listed in model['cut'] with the reason."""
    min_docs = int(s.get("ontology.min_docs", 3))
    cut = model["cut"]
    classes, props = model["classes"], model["properties"]
    if n_samples is not None and n_samples >= min_docs:
        for kind in ("classes", "properties"):
            for name in list(model[kind]):
                n = len(model[kind][name]["evidence"])
                if n < min_docs:
                    cut.append({"term": name, "why": f"seen in {n} sample documents (< {min_docs})"})
                    del model[kind][name]
    for name, c in classes.items():                    # parent: a standard term or a proposed class
        par = c["parent"]
        if par and ":" not in par:
            par = _cls_name(par)
        if par and not (par in classes and par != name) and not vocab.has(par):
            if par not in (None, "Thing", "owl:Thing"):
                cut.append({"term": name, "why": f"parent {par} unknown; parent dropped"})
            par = None
        c["parent"] = par
    for name in list(classes):                          # no cycles, depth cap
        seen, cur, d = set(), name, 0
        while cur in classes and cur not in seen:
            seen.add(cur)
            d += 1
            cur = classes[cur]["parent"]
        if cur in seen:
            cut.append({"term": name, "why": "subclass cycle; parent dropped"})
            classes[name]["parent"] = None
        elif d > int(s.get("ontology.max_depth", 3)):
            cut.append({"term": name, "why": f"depth {d} > {s.get('ontology.max_depth', 3)}; parent dropped"})
            classes[name]["parent"] = None
    for name, p in list(props.items()):                # one domain, one range
        dom = [_cls_name(d) for d in p["domain"]]
        rng = [r for r in p["range"]]
        if len(dom) > 1:
            cut.append({"term": name, "why": f"several domains {dom}; kept {dom[0]}"})
        if len(rng) > 1:
            cut.append({"term": name, "why": f"several ranges {rng}; kept {rng[0]}"})
        p["domain"] = [d for d in dom[:1] if d in classes]
        r = rng[0] if rng else ""
        if r.lower() in DATA_RANGES:
            p["kind"], p["range"] = "data", [DATA_RANGES[r.lower()]]
        else:
            p["kind"] = "object"
            p["range"] = [_cls_name(r)] if r and _cls_name(r) in classes else []
        if p.get("parent") and not vocab.has(p["parent"]) and _prop_name(p["parent"]) not in props:
            p["parent"] = None
    for kind, cap_key, cap in (("classes", "ontology.max_classes", 25), ("properties", "ontology.max_properties", 40)):
        cap = int(s.get(cap_key, cap))
        items = sorted(model[kind].values(), key=lambda x: (-len(x["questions"]), -len(x["evidence"]), x["name"]))
        for x in items[cap:]:
            cut.append({"term": x["name"], "why": f"over the cap of {cap} {kind}"})
            del model[kind][x["name"]]
    for p in props.values():                            # a domain or range cut above: drop the reference
        p["domain"] = [d for d in p["domain"] if d in classes]
        if p["kind"] == "object":
            p["range"] = [r for r in p["range"] if r in classes]
    return model


def _ttl(model: dict, current_version: str = "0") -> str:
    """Proposed core.ttl. Never marks owl:FunctionalProperty (C4: the data decides)."""
    ver = current_version if re.match(r"^\d+\.\d+\.\d+$", str(current_version)) else "0.1.0"
    major, minor, _ = (int(x) for x in ver.split("."))
    new_ver = f"{major}.{minor + 1}.0"
    L = ["@prefix : <https://intel-kb.local/ontology#> .", "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
         "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .", "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
         "@prefix skos: <http://www.w3.org/2004/02/skos/core#> .",
         "@prefix dcterms: <http://purl.org/dc/terms/> .", "@prefix org: <http://www.w3.org/ns/org#> .",
         "@prefix prov: <http://www.w3.org/ns/prov#> .", "@prefix foaf: <http://xmlns.com/foaf/0.1/> .",
         "@prefix schema: <https://schema.org/> .", "@prefix time: <http://www.w3.org/2006/time#> .",
         "@prefix gn: <https://www.geonames.org/ontology#> .", "@prefix local: <https://intel-kb.local/local#> .",
         "", f"# Proposed by discovery {dt.date.today().isoformat()} ({model['mode']}). Review, then copy to "
         "ontology/core.ttl through a merge request.",
         "# Single-valued properties are NOT marked here: run `intelkb ontology-stats` after a pilot extraction",
         "# and add owl:FunctionalProperty where the data says so (research C4).",
         f': a owl:Ontology ; owl:versionInfo "{new_ver}" ; owl:versionIRI <https://intel-kb.local/ontology/{new_ver}> .',
         ':fromQuestion a owl:AnnotationProperty ; rdfs:comment "Id of a competency question this term is needed for." .',
         ""]
    esc = lambda t: str(t or "").replace("\\", " ").replace('"', "'").replace("\n", " ")

    def ref(n):
        return n if ":" in n else f":{n}"

    def qs(x):
        return "".join(f' ; :fromQuestion "{q}"' for q in x["questions"])
    for name, c in sorted(model["classes"].items()):
        par = f" ; rdfs:subClassOf {ref(c['parent'])}" if c.get("parent") else ""
        L.append(f':{name} a owl:Class{par} ; rdfs:comment "{esc(c["definition"]) or name}"{qs(c)} .')
    L.append("")
    for name, p in sorted(model["properties"].items()):
        t = "owl:DatatypeProperty" if p.get("kind") == "data" else "owl:ObjectProperty"
        parts = [f":{name} a {t}"]
        if p.get("parent"):
            parts.append(f"rdfs:subPropertyOf {ref(p['parent']) if ':' in p['parent'] else ':' + _prop_name(p['parent'])}")
        if p["domain"]:
            parts.append(f"rdfs:domain :{p['domain'][0]}")
        if p["range"]:
            parts.append(f"rdfs:range {p['range'][0] if ':' in p['range'][0] else ':' + p['range'][0]}")
        parts.append(f'rdfs:comment "{esc(p["definition"]) or name}"')
        L.append(" ; ".join(parts) + qs(p) + " .")
    return "\n".join(L) + "\n"


def _trace(model: dict) -> str:
    L = [f"# Ontology trace ({model['mode']})", "",
         "Every proposed term with the competency questions it serves and the sample documents it was seen in. "
         "Terms that serve no question should not be added.", "",
         "| Term | Kind | Questions | Evidence (samples) | Parent | Definition |", "| --- | --- | --- | --- | --- | --- |"]
    for kind in ("classes", "properties"):
        for name, x in sorted(model[kind].items()):
            L.append(f"| {name} | {kind[:-2] if kind == 'classes' else 'property'} | {', '.join(x['questions']) or '-'} | "
                     f"{len(x['evidence'])} | {x.get('parent') or '-'} | {x['definition']} |")
    L += ["", "## Cut", ""] + ([f"- {c['term']}: {c['why']}" for c in model["cut"]] or ["(nothing)"])
    return "\n".join(L) + "\n"
