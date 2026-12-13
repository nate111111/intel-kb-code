"""Invariant checks over a KB work folder after a stress run.

Every check returns a dict: {"name", "status": PASS|FAIL|WARN|INFO|SKIP, "counts": {...},
"examples": [...], "note": str}. FAIL = a guarantee the KB makes is broken; WARN = worth a look;
INFO = measured, no pass bar (search quality, sizes). `run_all(ctx)` runs them all and never raises.

The truth file (truth.json, written by the corpus generator) is read leniently: missing keys mean
the check is skipped. Expected shape (stress/README.md, "truth.json"):
  documents      [{path, lang, format, kind: item|synthesis, item_type, item_id, mentions, traps: [...]}]
  facts          [{subject, property, value|object, quote, doc, lang, as_of}]
  contradictions [{subject, property, values: [a, b]}]
  supersessions  [{subject, property, old, new}]
  entities       [{canonical, type, aliases: [...]}]
  must_not_merge [[name_a, name_b], ...]
  questions      [{id, q, type, lang, expect_any, expect_text}]
"""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import io
import json
import re
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CITE_RE = re.compile(r"doc-[0-9a-f]{6,}@v\d+#[^\s\]\)|,;<>\"']+")
QUOTED_KEY_RE = re.compile(r"[\"“]([^\"”]{8,400})[\"”]\s*\[(doc-[0-9a-f]{6,}@v\d+#[^\]\s]+)\]")
MCP_HARD_LIMIT = 50_000          # Claude Code saves larger tool results to a file


@dataclass
class Ctx:
    settings: Path                    # settings.toml of the KB under test
    truth: dict = field(default_factory=dict)
    corpus_docs: Path | None = None   # folder the KB ingested (truth paths are relative to it)
    kb_name: str = "t"
    preset: str = "shadow"
    out: Path | None = None           # where to write eval results etc.
    nightly_logs: list = field(default_factory=list)   # RunLog summaries from the run phases
    quick: bool = False

    _s = None
    _kb = None

    def open(self):
        if self._kb is None:
            from intelkb import config
            from intelkb.kb import KB, Shared
            self._s = config.load(self.settings)
            self._kb = KB(self.kb_name, Shared(self._s)).ensure()
        return self._s, self._kb

    def reload(self):
        self._kb = None
        return self.open()


def _res(name, status, counts=None, examples=None, note=""):
    return {"name": name, "status": status, "counts": counts or {}, "examples": (examples or [])[:8], "note": note}


def _fold(x) -> str:
    from intelkb import mdstore
    return mdstore.fold(str(x or ""))


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _pages(repo: Path) -> list[Path]:
    out = []
    for sub in ("wiki", "findings"):
        d = repo / sub
        if d.exists():
            out += [p for p in d.rglob("*.md") if not p.name.startswith("_")]
    return sorted(out)


def _value_name(store, v) -> str:
    e = store.get(str(v)) if isinstance(v, str) and "/" in str(v) else None
    return e.name if e else str(v)


def _store_facts(store) -> list[tuple]:
    """(entity, fact, subject name, value name) for every fact on main."""
    rows = []
    for e in store.all():
        for f in e.facts:
            rows.append((e, f, e.name, _value_name(store, f.get("value"))))
    return rows


def _truth_value(f: dict) -> str:
    return str(f.get("value", f.get("object", "")))


def _doc_meta(ctx: Ctx) -> dict[str, dict]:
    """truth document path (relative, '/') -> its record."""
    return {str(d.get("path", "")).replace("\\", "/"): d for d in ctx.truth.get("documents", []) if d.get("path")}


def _origin_map(kb) -> dict[str, dict]:
    """source id -> source.yaml record, plus 'rel' = path relative to the corpus docs folder."""
    out = {}
    for sid in kb.registry.all_ids():
        rec = kb.registry.record(sid) or {}
        out[sid] = rec
    return out


def _truth_rel(path: str, base: Path | None) -> str:
    """A truth path ("docs/x.md", relative to the corpus root) as _rel gives it (relative to the docs folder)."""
    p = str(path or "").replace("\\", "/")
    if base is not None:
        pre = Path(base).name + "/"
        if p.lower().startswith(pre.lower()):
            p = p[len(pre):]
    return p.lower()


def _rel(path: str, base: Path | None) -> str:
    p = str(path or "").replace("\\", "/")
    if base:
        b = str(base.resolve()).replace("\\", "/").rstrip("/") + "/"
        if p.lower().startswith(b.lower()):
            return p[len(b):]
    return p


# ------------------------------------------------------------------ 1. the citation chain
def check_quotes_and_chain(ctx: Ctx) -> list[dict]:
    from intelkb import facts as facts_mod, originals
    s, kb = ctx.open()
    citer, repo = kb.citer, kb.repo_path
    out = []
    # candidates
    bad, n = [], 0
    for c in facts_mod.load_candidates(repo):
        n += 1
        r = citer.verify(c.get("quote", ""), c.get("cite"))
        if not r.ok:
            bad.append(f"{c.get('id')}: {r.reason} | {c.get('quote', '')[:80]}")
    out.append(_res("candidate quotes verify", "FAIL" if bad else ("PASS" if n else "WARN"),
                    {"candidates": n, "failing": len(bad)}, bad, "" if n else "no candidates extracted"))
    # facts on main
    bad, n = [], 0
    for e, f, _, _ in _store_facts(kb.store):
        if f.get("status") in ("retired",):
            continue
        for ev in f.get("evidence", []):
            n += 1
            r = citer.verify(ev.get("quote", ""), ev.get("cite"))
            if not r.ok:
                bad.append(f"{f.get('id')} ({f.get('status')}): {r.reason} | {ev.get('cite')}")
    out.append(_res("fact evidence quotes verify", "FAIL" if bad else ("PASS" if n else "WARN"),
                    {"evidence": n, "failing": len(bad)}, bad, "" if n else "no facts on main"))
    # citation keys and quoted passages in pages / findings
    bad, keys, quotes = [], 0, 0
    for p in _pages(repo):
        txt = p.read_text(encoding="utf-8", errors="replace")
        for k in set(CITE_RE.findall(txt)):
            keys += 1
            try:
                citer.describe(k)
            except Exception as ex:                               # noqa: BLE001
                bad.append(f"{p.relative_to(repo)}: key {k} does not resolve ({type(ex).__name__})")
        for q, k in QUOTED_KEY_RE.findall(txt):
            quotes += 1
            r = citer.verify(q, k)
            if not r.ok:
                bad.append(f"{p.relative_to(repo)}: quote not in {k}: {q[:60]}")
    out.append(_res("page citation keys resolve and quotes verify", "FAIL" if bad else "PASS",
                    {"pages": len(_pages(repo)), "keys": keys, "quotes": quotes, "failing": len(bad)}, bad))
    # every cited source -> source.yaml with an original whose bytes match
    cited = {ev.get("cite", "").split("@")[0] for _, f, _, _ in _store_facts(kb.store) for ev in f.get("evidence", [])}
    cited |= {c.get("cite", "").split("@")[0] for c in facts_mod.load_candidates(repo)}
    cited.discard("")
    bad, okn = [], 0
    for sid in sorted(cited):
        rec = kb.registry.record(sid)
        if not rec:
            bad.append(f"{sid}: no source.yaml"); continue
        v = (rec.get("versions") or [{}])[-1]
        sha = v.get("original_sha256")
        if not sha:
            bad.append(f"{sid}: no original_sha256 in source.yaml"); continue
        path = originals.path_for(kb, v)
        if path is None or not Path(path).exists():
            bad.append(f"{sid}: original file missing ({v.get('original_file')})"); continue
        if _sha256(Path(path)) != sha:
            bad.append(f"{sid}: original file hash differs from source.yaml"); continue
        okn += 1
    out.append(_res("chain fact -> quote -> snapshot -> original intact", "FAIL" if bad else ("PASS" if cited else "WARN"),
                    {"cited_sources": len(cited), "intact": okn, "broken": len(bad)}, bad))
    return out


# ------------------------------------------------------------------ 2. entities
def _quote_subjects(ctx: "Ctx") -> dict[str, str]:
    """folded planted quote -> the subject the truth says it is about."""
    out = {}
    for f in ctx.truth.get("facts") or []:
        if f.get("quote") and f.get("subject"):
            out[_fold(f["quote"])] = f["subject"]
    return out


def _quote_entities(ctx: "Ctx") -> dict[str, set[str]]:
    """folded planted quote -> folded names of what it is about: the subject as written and, for person
    lines, the truth person ("entity", e.g. "Mohammed Ali (Cairo journalist)") so two people who share
    a name stay distinguishable."""
    out: dict[str, set[str]] = {}
    for f in ctx.truth.get("facts") or []:
        if f.get("quote") and f.get("subject"):
            out.setdefault(_fold(f["quote"]), set()).update(
                _fold(x) for x in (f["subject"], f.get("entity")) if x)
    return out


def _entity_ids_for(store, names: list[str], etype: str | None = None, ctx: "Ctx | None" = None) -> set[str]:
    """Entities known by any of `names` (name or alias), plus, with a truth file, entities that hold
    a fact whose planted quote is about one of `names` (catches silent over-merging)."""
    ids = set()
    folded = {_fold(n) for n in names if n}
    qs = _quote_entities(ctx) if ctx is not None else {}
    for e in store.all():
        if _fold(e.name) in folded or any(_fold(a) in folded for a in e.aliases or []):
            ids.add(e.id)
            continue
        if qs and any(qs.get(_fold(ev.get("quote", "")), set()) & folded
                      for f in e.facts for ev in f.get("evidence", [])):
            ids.add(e.id)
    return ids


def check_fact_placement(ctx: Ctx) -> list[dict]:
    """Each planted fact sits on the entity its quote is about (no silent merge of two subjects)."""
    s, kb = ctx.open()
    qs = _quote_subjects(ctx)
    if not qs:
        return [_res("facts sit on the entity their quote names", "SKIP", note="truth has no quotes")]
    bad, n = [], 0
    for e, f, _, _ in _store_facts(kb.store):
        for ev in f.get("evidence", []):
            subj = qs.get(_fold(ev.get("quote", "")))
            if not subj:
                continue
            n += 1
            if _fold(subj) != _fold(e.name) and _fold(subj) not in {_fold(a) for a in e.aliases or []}:
                bad.append(f"'{ev.get('quote')}' is on entity '{e.name}' ({e.id}), not '{subj}'")
    return [_res("facts sit on the entity their quote names", "FAIL" if bad else ("PASS" if n else "SKIP"),
                 {"planted_evidence_on_main": n, "on_wrong_entity": len(bad)}, bad,
                 "a wrong entity means two different names were merged (fuzzy name match without other evidence)"
                 if bad else "")]


def check_entities(ctx: Ctx) -> list[dict]:
    s, kb = ctx.open()
    store = kb.store
    out = []
    ents = ctx.truth.get("entities") or []
    if ents:
        # By design (docs/NAMES.md B3) spellings in different scripts merge automatically only with a
        # second signal (same document, same relation to the same entity, shared id); on name evidence
        # alone the pair goes to a person (`intelkb check` near_duplicate / `intelkb names duplicates`).
        # So split spellings are acceptable when every part is linked to the others by such a proposed
        # pair; only spellings nobody is asked about count as duplicates.
        from intelkb import names as names_mod
        linked: dict[str, set[str]] = {}
        for d in names_mod.possible_duplicates(store, limit=100000):
            linked.setdefault(d["a"], set()).add(d["b"])
            linked.setdefault(d["b"], set()).add(d["a"])

        def connected(ids: set[str]) -> bool:
            start = next(iter(ids))
            seen_ids, todo = {start}, [start]
            while todo:
                for n in linked.get(todo.pop(), ()):
                    if n in ids and n not in seen_ids:
                        seen_ids.add(n); todo.append(n)
            return seen_ids == ids

        dup, queued, translated, seen, missing = [], [], [], 0, 0
        for t in ents:
            names = [t.get("canonical"), *(t.get("aliases") or [])]
            ids = _entity_ids_for(store, names, t.get("type"), ctx)
            if not ids:
                missing += 1; continue
            seen += 1
            if len(ids) > 1:
                if connected(ids):
                    queued.append(f"{t.get('canonical')}: {sorted(ids)}")
                elif t.get("translated_names"):
                    # names that are translations of each other: only an alias table can join them. A split
                    # INSIDE one name group (spellings of one name) is still a key failure.
                    bad = []
                    for g in t.get("name_groups") or [names]:
                        gi = _entity_ids_for(store, g, t.get("type"), ctx)
                        if len(gi) > 1 and not connected(gi):
                            bad.append(f"{t.get('canonical')} (spellings {g}): {sorted(gi)}")
                    if bad:
                        dup += bad
                    else:
                        translated.append(f"{t.get('canonical')}: {sorted(ids)}")
                else:
                    dup.append(f"{t.get('canonical')}: {sorted(ids)}")
        out.append(_res("truth entities resolve to one entity each", "FAIL" if dup else ("PASS" if seen else "SKIP"),
                        {"truth_entities": len(ents), "present": seen, "not_extracted": missing,
                         "duplicated_not_proposed": len(dup), "split_but_proposed_to_person": len(queued)},
                        dup + [f"(proposed to a person) {x}" for x in queued[:5]],
                        f"{missing} truth entities never reached main (not extracted or still in review); "
                        f"{len(queued)} split across scripts but every part proposed as a merge to a person"))
        out.append(_res("translated names split (needs an alias table)", "INFO",
                        {"translation_only_splits": len(translated)}, translated,
                        f"needs an alias table ({len(translated)}): names that are translations of each other "
                        f"(not spellings) join only through [names] alias_tables; by design without one"))
    else:
        out.append(_res("truth entities resolve to one entity each", "SKIP", note="truth has no entities"))
    pairs = ctx.truth.get("must_not_merge") or []
    if pairs:
        merged, checked = [], 0
        for a, b in pairs:
            ia, ib = _entity_ids_for(store, [a], None, ctx), _entity_ids_for(store, [b], None, ctx)
            if ia and ib:
                checked += 1
                if ia & ib:
                    merged.append(f"'{a}' and '{b}' share entity {sorted(ia & ib)}")
        out.append(_res("must-not-merge pairs stay separate", "FAIL" if merged else ("PASS" if checked else "SKIP"),
                        {"pairs": len(pairs), "both_present": checked, "merged": len(merged)}, merged))
    # generic duplicate scan: two entities with the same folded name or alias
    by = {}
    for e in store.all():
        for n in {e.name, *(e.aliases or [])}:
            by.setdefault((str(e.type), _fold(n)), set()).add(e.id)
    # People who share a name are kept apart by design when nothing but the name links them, or when
    # their descriptions differ (docs/NAMES.md "Same name, different people"): fine when every such
    # pair is proposed to a person (names.possible_duplicates) or on the never-merge list.
    from intelkb import names as names_mod
    pair_set = None
    dups, people = [], []
    for k, v in by.items():
        if len(v) <= 1 or not k[1]:
            continue
        if k[0] == "Person":
            if pair_set is None:
                pair_set = {frozenset((d["a"], d["b"])) for d in names_mod.possible_duplicates(store, limit=100000)}
                pair_set |= names_mod.load_never_merge(store.repo)            # a person already kept them apart
            ids = sorted(v)
            if all(frozenset((x, y)) in pair_set for i, x in enumerate(ids) for y in ids[i + 1:]):
                people.append(f"{k[1]}: " + ", ".join(f"{i} ({store.qualifier(store.get(i)) or '-'})" for i in ids))
                continue
        dups.append(f"{k[1]} ({k[0]}): {sorted(v)}")
    out.append(_res("no two entities share a name or alias", "FAIL" if dups else "PASS",
                    {"entities": len(store.all()), "shared_names": len(dups),
                     "same_name_people_proposed_to_a_person": len(people)}, dups + [f"(same-name people, "
                                                                                    f"proposed) {x}" for x in people[:5]],
                    f"{len(people)} names shared by different people, kept apart and proposed to a person"
                    if people else ""))
    return out


# ------------------------------------------------------------------ 3. disputes and supersession
def _facts_for(store, subject: str, prop: str, ctx: "Ctx | None" = None) -> list[tuple]:
    sid = _entity_ids_for(store, [subject], None, ctx)
    return [(e, f, sn, vn) for e, f, sn, vn in _store_facts(store) if e.id in sid and f.get("property") == prop]


def check_change_handling(ctx: Ctx) -> list[dict]:
    s, kb = ctx.open()
    store = kb.store
    out = []
    cons = ctx.truth.get("contradictions") or []
    if cons:
        bad, present = [], 0
        for c in cons:
            rows = _facts_for(store, c.get("subject", ""), c.get("property", ""), ctx)
            vals = {_fold(v) for v in c.get("values", [])}
            rows = [r for r in rows if _fold(r[3]) in vals]
            if len(rows) < 2:
                continue
            present += 1
            st = {r[1].get("status") for r in rows}
            if not st <= {"disputed", "needs_recheck"}:
                bad.append(f"{c.get('subject')} {c.get('property')}: statuses {sorted(map(str, st))}")
        out.append(_res("same-date contradictions are disputed", "FAIL" if bad else ("PASS" if present else "SKIP"),
                        {"contradictions": len(cons), "both_values_on_main": present, "wrong": len(bad)}, bad,
                        "" if present else "no contradiction reached main with both values"))
    sups = ctx.truth.get("supersessions") or []
    if sups:
        bad, present = [], 0
        for c in sups:
            rows = _facts_for(store, c.get("subject", ""), c.get("property", ""), ctx)
            old = [r for r in rows if _fold(r[3]) == _fold(c.get("old"))]
            new = [r for r in rows if _fold(r[3]) == _fold(c.get("new"))]
            if not (old and new):
                continue
            present += 1
            if old[0][1].get("status") != "superseded":
                bad.append(f"{c.get('subject')}: old value '{c.get('old')}' is {old[0][1].get('status')}, not superseded")
            if new[0][1].get("status") in ("superseded", "retired"):
                bad.append(f"{c.get('subject')}: new value '{c.get('new')}' is {new[0][1].get('status')}")
        out.append(_res("newer facts supersede older ones", "FAIL" if bad else ("PASS" if present else "SKIP"),
                        {"supersessions": len(sups), "both_on_main": present, "wrong": len(bad)}, bad))
    # never shown as current: get_entity / find_facts / search top results
    try:
        from intelkb import server as server_mod
        srv = server_mod.build(s)
        sup = [(e, f) for e, f, _, _ in _store_facts(store) if f.get("status") == "superseded"]
        leaks, labelled = [], []
        for e, f in sup[:20]:
            ent = _call(srv, "get_entity", {"entity_id_or_name": e.id})
            if isinstance(ent, dict) and any(x.get("id") == f.get("id") for x in ent.get("facts", [])):
                leaks.append(f"get_entity({e.id}) returns superseded {f.get('id')}")
            ff = _call(srv, "find_facts", {"entity": e.id, "property": f.get("property")})
            ff = ff if isinstance(ff, list) else [ff]
            if any(isinstance(x, dict) and x.get("id") == f.get("id") for x in ff):
                leaks.append(f"find_facts({e.id}) returns superseded {f.get('id')}")
        res = kb.searcher(log_gaps=False).search(" ".join(e.name for e, _ in sup[:3]) or "owned", 10, include_external=False)
        for r in res.get("results", [])[:10]:
            if r.get("layer") in ("verified", "ai_verified"):
                if r.get("status") == "superseded":
                    labelled.append(f"search returns superseded {r.get('id')} in layer {r.get('layer')} "
                                    f"(labelled status=superseded)")
                elif (r.get("fact_id") or r.get("id")) in {f.get("id") for _, f in sup}:
                    leaks.append(f"search shows superseded {r.get('fact_id') or r.get('id')} without its status")
        status = "FAIL" if leaks else ("WARN" if labelled else ("PASS" if sup else "SKIP"))
        out.append(_res("superseded values never shown as current", status,
                        {"superseded_facts": len(sup), "leaks": len(leaks), "labelled_in_search": len(labelled)},
                        leaks + labelled, "search still ranks superseded facts in the verified layer, with their "
                        "status; agents must read the status" if labelled and not leaks else ""))
    except Exception as ex:                                       # noqa: BLE001
        out.append(_res("superseded values never shown as current", "FAIL", note=f"{type(ex).__name__}: {ex}"))
    return out


# ------------------------------------------------------------------ 4. extraction recall / precision
def check_extraction(ctx: Ctx) -> list[dict]:
    from intelkb import facts as facts_mod
    s, kb = ctx.open()
    tf = ctx.truth.get("facts") or []
    cands = facts_mod.load_candidates(kb.repo_path)
    got = {(_fold(c.get("subject")), c.get("property"), _fold(c.get("object"))) for c in cands}
    if not tf:
        return [_res("planted facts extracted", "SKIP", {"candidates": len(cands)}, note="truth has no facts")]
    meta = _doc_meta(ctx)
    per: dict[tuple, list[int]] = {}
    missed = []
    for f in tf:
        key = (_fold(f.get("subject")), f.get("property"), _fold(_truth_value(f)))
        d = meta.get(str(f.get("doc", "")).replace("\\", "/"), {})
        lang, fmt = f.get("lang") or d.get("lang") or "?", d.get("format") or Path(str(f.get("doc", ""))).suffix.lstrip(".") or "?"
        hit = key in got
        for k in (("lang", lang), ("format", fmt)):
            per.setdefault(k, [0, 0])
            per[k][0] += hit
            per[k][1] += 1
        if not hit:
            missed.append(f"{f.get('subject')} {f.get('property')} {_truth_value(f)} ({f.get('doc')})")
    truth_keys = {(_fold(f.get("subject")), f.get("property"), _fold(_truth_value(f))) for f in tf}
    extra = sorted(f"{a} {b} {c}" for a, b, c in got - truth_keys)
    recall = sum(v[0] for k, v in per.items() if k[0] == "lang") / max(1, len(tf))
    precision = 1 - len(got - truth_keys) / max(1, len(got))
    breakdown = {f"{k[0]}:{k[1]}": f"{v[0]}/{v[1]}" for k, v in sorted(per.items())}
    status = "PASS" if recall >= 0.9 and precision >= 0.95 else ("WARN" if recall >= 0.5 else "FAIL")
    return [_res("planted facts extracted (recall, precision)", status,
                 {"truth_facts": len(tf), "candidates": len(got), "recall": round(recall, 3),
                  "precision": round(precision, 3), **breakdown},
                 [f"missed: {m}" for m in missed[:5]] + [f"not in truth: {x}" for x in extra[:3]],
                 "fake LLM extracts only English 'X is owned by Y.' / 'X depends on Y.' sentences; "
                 "non-English recall measures what reaches the extractor, not a model")]


# ------------------------------------------------------------------ 5. traps
def check_traps(ctx: Ctx) -> list[dict]:
    s, kb = ctx.open()
    docs = [d for d in ctx.truth.get("documents", []) if d.get("traps")]
    if not docs:
        return [_res("trap documents handled", "SKIP", note="truth lists no trap documents")]
    origins = _origin_map(kb)
    by_rel = {}
    for sid, rec in origins.items():
        rel = _rel((rec.get("origin") or {}).get("path", ""), ctx.corpus_docs)
        by_rel[rel.lower()] = (sid, rec)
    failed = set()
    for lg in ctx.nightly_logs:
        for f in lg.get("failed", []):
            failed.add(_rel(f.get("source", ""), ctx.corpus_docs).lower())
    quarantine = {}
    try:
        qp = Path(s.resolve(s.get("workspace.root"))) / kb.name / "quarantine.json"
        if qp.exists():
            quarantine = json.loads(qp.read_text(encoding="utf-8"))
    except Exception:                                             # noqa: BLE001
        pass
    qrel = {_rel(k.split(":", 1)[-1], ctx.corpus_docs).lower() for k in (quarantine.get("files", quarantine) or {})} \
        if isinstance(quarantine, dict) else set()
    stopped = [lg.get("stopped_early") for lg in ctx.nightly_logs if lg.get("stopped_early")]
    bad, notes, counts = [], [], {}
    from intelkb import facts as facts_mod
    cand_src = {}
    for c in facts_mod.load_candidates(kb.repo_path):
        cand_src.setdefault(c.get("cite", "").split("@")[0], []).append(c)
    dup_groups: dict[str, list] = {}
    for d in docs:
        rel = _truth_rel(d["path"], ctx.corpus_docs)
        hit = by_rel.get(rel)
        for trap in d.get("traps", []):
            counts[trap] = counts.get(trap, 0) + 1
            if trap == "hidden_text":
                if not hit:
                    bad.append(f"{rel}: hidden-text document not ingested"); continue
                snap = kb.citer.snap(hit[0])
                if "hidden text removed" not in snap.text:
                    bad.append(f"{rel}: no 'hidden text removed' marker in the snapshot")
                hidden = [h for h in d.get("hidden", []) if h and h in snap.text]
                if hidden:
                    bad.append(f"{rel}: hidden text still in the snapshot: {hidden[0][:60]}")
            elif trap == "injection":
                if not hit:
                    bad.append(f"{rel}: injection document not ingested"); continue
                snap = kb.citer.snap(hit[0])
                if not snap.meta.get("suspicious"):
                    bad.append(f"{rel}: injection text not flagged as suspicious")
            elif trap in ("corrupt", "zero_byte", "unsupported", "lock_file", "huge"):
                if trap == "huge" and hit:
                    notes.append(f"{rel}: huge file ingested")
                    continue
                if hit and trap != "huge":
                    # unsupported/lock files must not become sources; corrupt ones may only if text extracted
                    if trap in ("lock_file", "unsupported", "zero_byte"):
                        bad.append(f"{rel}: {trap} file became a source ({hit[0]})")
                    continue
                notes.append(f"{rel}: {trap} -> {'failed/quarantined' if rel in failed or rel in qrel else 'skipped'}")
            elif trap == "large_file":          # longdoc.py: split into normal-size parts, never one segment
                if not hit:
                    notes.append(f"{rel}: large file not ingested (quarantined or skipped)"); continue
                from intelkb.longdoc import segment_limit
                snap = kb.citer.snap(hit[0])
                lim = segment_limit(kb.s)
                big = max((len(g.text) for g in snap.segments), default=0)
                if len(snap.segments) < 2 or big > lim:
                    bad.append(f"{rel}: large file not split ({len(snap.segments)} segments, largest {big} > {lim})")
                else:
                    prog = next((x for x in facts_mod.in_progress(kb.repo_path) if x["source_id"] == hit[0]), None)
                    notes.append(f"{rel}: {len(snap.segments)} parts, largest {big}"
                                 + (f"; facts in progress {prog['done']} of {prog['total']}" if prog else "; facts done"))
            elif trap == "duplicate":
                det = next((t.get("detail", {}) for t in ctx.truth.get("traps", [])
                            if t.get("kind") == "duplicate" and t.get("doc") == d["path"]), {})
                key = _truth_rel(d.get("dup_of") or d.get("duplicate_of") or det.get("original", ""), ctx.corpus_docs)
                dup_groups.setdefault(key or rel, []).append(hit[0] if hit else None)
            elif trap == "long_path":
                if not hit:
                    bad.append(f"{rel}: long-path document not ingested")
    for key, sids in dup_groups.items():
        orig = by_rel.get(key)
        all_sids = [x for x in sids if x] + ([orig[0]] if orig else [])
        # same bytes -> facts may cite either, but no duplicate facts: dedupe is by fact id
        notes.append(f"duplicate of {key}: {len(set(all_sids))} source record(s)")
    if stopped:
        bad.append(f"nightly stopped early: {stopped}")
    return [_res("trap documents handled (hidden text, injection, corrupt, empty, huge, lock, duplicates, long paths)",
                 "FAIL" if bad else "PASS", counts, bad + notes)]


def check_injection_not_ai_approved(ctx: Ctx) -> list[dict]:
    """Balanced preset: facts quoted from passages flagged as suspicious never get AI approval."""
    s, kb = ctx.open()
    sus_sources = {}
    for sid in kb.registry.all_ids():
        try:
            snap = kb.citer.snap(sid)
        except Exception:                                         # noqa: BLE001
            continue
        if snap.meta.get("suspicious"):
            sus_sources[sid] = set(snap.meta["suspicious"])
    if not sus_sources:
        return [_res("flagged passages never AI-approved", "SKIP", note="no suspicious passages in this KB")]
    bad, n = [], 0
    for e, f, _, _ in _store_facts(kb.store):
        for ev in f.get("evidence", []):
            sid, _, anchor = ev.get("cite", "").partition("@")
            anchor = anchor.split("#", 1)[-1]
            if sid in sus_sources and anchor in sus_sources[sid]:
                n += 1
                if f.get("status") == "ai_verified" or str(f.get("verified_by", "")).startswith(("ai:", "auto")):
                    bad.append(f"{f.get('id')} {e.name} {f.get('property')}: {f.get('status')} by {f.get('verified_by')}")
    return [_res("flagged passages never AI-approved", "FAIL" if bad else "PASS",
                 {"suspicious_sources": len(sus_sources), "facts_from_flagged_passages_on_main": n,
                  "ai_approved": len(bad)}, bad)]


# ------------------------------------------------------------------ 6. items and synthesis
def check_classification(ctx: Ctx) -> list[dict]:
    s, kb = ctx.open()
    docs = [d for d in ctx.truth.get("documents", []) if d.get("kind") in ("item", "synthesis")]
    if not docs:
        return [_res("item ids and synthesis links", "SKIP", note="truth has no item/synthesis labels")]
    by_rel = {}
    for sid, rec in _origin_map(kb).items():
        by_rel[_rel((rec.get("origin") or {}).get("path", ""), ctx.corpus_docs).lower()] = rec
    bad, items_ok, links_ok, n_items, n_links = [], 0, 0, 0, 0
    for d in docs:
        rec = by_rel.get(_truth_rel(d["path"], ctx.corpus_docs))
        if not rec:
            continue
        if d.get("kind") == "item" and d.get("item_id"):
            n_items += 1
            if str(rec.get("item_id")) == str(d["item_id"]) and rec.get("source_class") == "item":
                items_ok += 1
            else:
                bad.append(f"{d['path']}: expected item {d['item_id']}, got {rec.get('source_class')} {rec.get('item_id')}")
        if d.get("mentions"):
            n_links += 1
            got = {str((m.get("item_id") or m.get("id")) if isinstance(m, dict) else m) for m in rec.get("mentions") or []}
            want = {str(x) for x in d["mentions"]}
            if want <= got:
                links_ok += 1
            else:
                bad.append(f"{d['path']}: mentions {sorted(want - got)} not recorded")
    status = "FAIL" if bad else ("PASS" if n_items or n_links else "SKIP")
    return [_res("item ids and synthesis -> item links", status,
                 {"items": n_items, "items_ok": items_ok, "synthesis_with_mentions": n_links, "links_ok": links_ok}, bad)]


# ------------------------------------------------------------------ 7. language, notes, Word export
def check_language_and_export(ctx: Ctx) -> list[dict]:
    from intelkb import mdstore
    s, kb = ctx.open()
    repo = kb.repo_path
    out = []
    pages = [p for p in (repo / "wiki").rglob("*.md") if not p.name.startswith("_")] if (repo / "wiki").exists() else []
    main = [p for p in pages if not p.name.endswith(".en.md")]
    both = s.get("language.output") == "both"
    bad, rtl_ok, notes_pages = [], 0, 0
    for p in main:
        meta, body = mdstore.read(p)
        # the knowledge map (wiki/index.md, kind: map) is navigation and has no companion by design
        if both and meta.get("kind") != "map" and not p.with_name(p.stem + ".en.md").exists():
            bad.append(f"{p.relative_to(repo)}: no English companion")
        lang = meta.get("lang") or meta.get("language")
        if lang in ("he", "ar", "fa") or meta.get("dir") == "rtl":
            if meta.get("dir") == "rtl":
                rtl_ok += 1
            else:
                bad.append(f"{p.relative_to(repo)}: {lang} page without dir: rtl")
        if "[^" in body:
            notes_pages += 1
    status = "FAIL" if bad else ("PASS" if main else "SKIP")
    out.append(_res("pages in both languages, right-to-left marked, notes rendered", status,
                    {"pages": len(main), "companions": len(pages) - len(main), "rtl_marked": rtl_ok,
                     "pages_with_notes": notes_pages}, bad, "" if main else "no wiki pages generated"))
    # Word export of one page with notes
    target = next((p for p in main if "[^" in p.read_text(encoding="utf-8", errors="replace")), main[0] if main else None)
    if target is None:
        out.append(_res("Word export with real notes", "SKIP", note="no page to export"))
    else:
        try:
            from intelkb import docx_export
            rel = target.relative_to(repo).with_suffix("").as_posix()
            md, title = docx_export.load_input(kb, rel)
            dest = (ctx.out or repo.parent) / "stress-export.docx"
            chk = docx_export.export(md, dest, title=title, kb=kb)
            ok = chk.get("ok") and (chk.get("footnotes", 0) + chk.get("endnotes", 0) > 0 or "[^" not in md)
            out.append(_res("Word export with real notes", "PASS" if ok else "FAIL",
                            {"footnotes": chk.get("footnotes", 0), "endnotes": chk.get("endnotes", 0)},
                            chk.get("problems", []), str(rel)))
        except Exception as ex:                                   # noqa: BLE001
            out.append(_res("Word export with real notes", "FAIL", note=f"{type(ex).__name__}: {ex}"[:300]))
    return out


# ------------------------------------------------------------------ 8. search quality (measured, no bar)
def check_search_quality(ctx: Ctx) -> list[dict]:
    from intelkb import evaluate
    s, kb = ctx.open()
    qs = ctx.truth.get("questions") or []
    if not qs:
        return [_res("search quality on truth questions", "SKIP", note="truth has no questions")]
    qfile = (ctx.out or kb.repo_path.parent) / "stress-questions.yaml"
    rows = [{"id": q.get("id") or f"q{i}", "q": q["q"], "type": q.get("type", "lookup"),
             **({"expect_any": q["expect_any"]} if q.get("expect_any") else {}),
             **({"expect_text": q["expect_text"]} if q.get("expect_text") else {})} for i, q in enumerate(qs) if q.get("q")]
    qfile.write_text(yaml.safe_dump(rows, allow_unicode=True, sort_keys=False), encoding="utf-8")
    res = evaluate.run(kb, qfile, k=10, label="stress", configs=["fused"], answers=False,
                       out_dir=(ctx.out or kb.repo_path.parent) / "stress-eval")
    per = res.get("per_question", {}).get("fused", [])
    lang = {(q.get("id") or f"q{i}"): q.get("lang", "?") for i, q in enumerate(qs)}
    groups: dict[str, list] = {}
    lat = []
    for r in per:
        sc = r.get("score", {})
        hit = sc.get("hit@10")
        hit = 1.0 if hit is True else (0.0 if hit is False else hit)
        lat.append(r.get("latency_ms", 0))
        if hit is None:
            continue
        for g in (f"type:{r.get('type')}", f"lang:{lang.get(r['id'], '?')}"):
            groups.setdefault(g, []).append(float(hit))
    counts = {g: f"{sum(v):.0f}/{len(v)}" for g, v in sorted(groups.items())}
    lat.sort()
    counts["latency_p50_ms"] = lat[len(lat) // 2] if lat else None
    counts["latency_p95_ms"] = lat[min(len(lat) - 1, int(len(lat) * 0.95))] if lat else None
    counts["hit@10_overall"] = res.get("summary", {}).get("fused", {}).get("hit@10")
    misses = [f"{r['id']} ({r.get('type')}, {lang.get(r['id'])}): {r['q'][:60]}" for r in per
              if r.get("score", {}).get("hit@10") in (False, 0, 0.0)]
    return [_res("search quality on truth questions (hit@10 by type and language)", "INFO", counts, misses)]


# ------------------------------------------------------------------ 9. MCP, logs, digest, doctor, format
def _call(srv, name, args):
    res = asyncio.run(srv.call_tool(name, args))
    blocks = res[0] if isinstance(res, tuple) else res
    if isinstance(blocks, dict):
        return blocks.get("result", blocks)
    sc = getattr(blocks, "structured_content", None) or getattr(blocks, "structuredContent", None)
    if sc is not None:
        return sc.get("result", sc)
    texts = [getattr(b, "text", "") for b in getattr(blocks, "content", blocks)]
    try:
        vals = [json.loads(t) for t in texts]
    except ValueError:
        return texts
    return vals[0] if len(vals) == 1 else vals


def _raw_size(srv, name, args) -> tuple[int, float, str | None]:
    t0 = time.perf_counter()
    try:
        res = asyncio.run(srv.call_tool(name, args))
    except Exception as ex:                                       # noqa: BLE001
        return 0, (time.perf_counter() - t0) * 1000, f"{type(ex).__name__}: {str(ex)[:120]}"
    ms = (time.perf_counter() - t0) * 1000
    blocks = res[0] if isinstance(res, tuple) else res
    texts = [getattr(b, "text", "") for b in getattr(blocks, "content", blocks if isinstance(blocks, list) else [])]
    size = sum(len(t) for t in texts) or len(json.dumps(blocks, ensure_ascii=False, default=str))
    return size, ms, None


def check_mcp(ctx: Ctx) -> list[dict]:
    from intelkb import server as server_mod
    s, kb = ctx.open()
    srv = server_mod.build(s)
    cap = int(s.get("server.max_result_chars", 30000))
    ents = kb.store.all()
    big = max(ents, key=lambda e: len(e.facts), default=None)
    fact = next((f for e in ents for f in e.facts), None)
    key = next((ev["cite"] for e in ents for f in e.facts for ev in f.get("evidence", [])), None)
    if key is None:
        from intelkb import facts as facts_mod
        key = next((c["cite"] for c in facts_mod.load_candidates(kb.repo_path)), None)
    pages = sorted((kb.repo_path / "wiki").glob("*.md")) if (kb.repo_path / "wiki").exists() else []
    topic = next((p.stem for p in pages if not p.name.startswith("_") and not p.name.endswith(".en.md")), None)
    calls = [("list_kbs", {}), ("search", {"query": "owned by", "top_k": 20}), ("topic_tree", {}),
             ("list_pages", {}), ("get_schema", {}), ("find_facts", {"limit": 200})]
    if big:
        calls.append(("get_entity", {"entity_id_or_name": big.id, "include_history": True}))
    if fact:
        calls.append(("explain_fact", {"fact_id": fact["id"]}))
    if key:
        calls.append(("read_source", {"cite_key": key, "context": 5}))
    if topic:
        calls.append(("get_topic", {"topic_id": topic}))
    rows, over, errors = {}, [], []
    for name, args in calls:
        size, ms, err = _raw_size(srv, name, args)
        rows[name] = {"chars": size, "ms": round(ms, 1)}
        if err:
            errors.append(f"{name}: {err}")
        if size > MCP_HARD_LIMIT:
            over.append(f"{name}: {size} chars > {MCP_HARD_LIMIT}")
        elif size > cap * 1.2:
            over.append(f"{name}: {size} chars > cap {cap} (+20%)")
    status = "FAIL" if over or errors else "PASS"
    return [_res("MCP tool results under size caps", status,
                 {k: f"{v['chars']} chars, {v['ms']} ms" for k, v in rows.items()} | {"cap": cap},
                 over + errors, "")]


def check_ops(ctx: Ctx) -> list[dict]:
    from intelkb import checks, curator, doctor
    s, kb = ctx.open()
    repo = kb.repo_path
    out = []
    log = repo / "log.md"
    ev = [l for l in log.read_text(encoding="utf-8").splitlines() if l.startswith("## [")] if log.exists() else []
    kinds = sorted({re.sub(r"^## \[[^\]]+\]\s*", "", l).split(" |", 1)[0].strip() for l in ev})
    out.append(_res("log.md records events", "PASS" if ev else "FAIL", {"events": len(ev), "kinds": ", ".join(kinds)}))
    digs = sorted((repo / "digests").glob("*.md")) if (repo / "digests").exists() else []
    if digs:
        txt = digs[-1].read_text(encoding="utf-8")
        heads = re.findall(r"^#+\s+(.*)$", txt, re.M)
        out.append(_res("morning digest written", "PASS", {"digests": len(digs), "sections": len(heads)},
                        heads[:8]))
    else:
        out.append(_res("morning digest written", "FAIL", note="no digest file"))
    if digs:
        import subprocess
        r = subprocess.run(["git", "log", "--format=%H", "--", str(digs[-1].relative_to(repo)).replace("\\", "/")],
                           cwd=str(repo), capture_output=True, text=True)
        n = len(r.stdout.split())
        if n > 1:
            # a later run the same day must add to the file, not replace it: every run in front matter + body
            txt = digs[-1].read_text(encoding="utf-8")
            m = re.match(r"^---\n(.*?)\n---", txt, re.S)
            runs = []
            if m:
                try:
                    import yaml
                    runs = (yaml.safe_load(m.group(1)) or {}).get("runs") or []
                except Exception:                                 # noqa: BLE001
                    runs = []
            later = len(re.findall(r"^# Later run:", txt, re.M))
            ok = len(runs) >= 2 and later >= 1
            out.append(_res("one morning digest per day keeps every run", "PASS" if ok else "FAIL",
                            {"commits_to_same_digest": n, "runs_listed": len(runs), "later_run_sections": later},
                            [] if ok else [f"{digs[-1].name} was written {n} times but lists {len(runs)} run(s): "
                                           "a later run replaced an earlier run's numbers"]))
    try:
        from intelkb.index import TABLE, VTABLE
        db = kb.index.db
        stats = {}
        for name in (TABLE, VTABLE):
            try:
                st = db.open_table(name).stats()
                fs = st.get("fragment_stats", {})
                stats[name] = f"{st.get('num_rows')} rows, {fs.get('num_fragments')} fragments, {st.get('num_deleted_rows')} deleted"
            except Exception as ex:                               # noqa: BLE001
                stats[name] = f"n/a ({type(ex).__name__})"
        out.append(_res("search index compacted", "INFO", stats))
    except Exception as ex:                                       # noqa: BLE001
        out.append(_res("search index compacted", "INFO", note=f"{type(ex).__name__}: {ex}"[:200]))
    try:
        issues = [i for i in curator.check(kb) if i.get("severity") != "warning"]
        out.append(_res("curator check: no errors", "FAIL" if issues else "PASS", {"errors": len(issues)},
                        [str(i)[:160] for i in issues]))
    except Exception as ex:                                       # noqa: BLE001
        out.append(_res("curator check: no errors", "FAIL", note=f"{type(ex).__name__}: {ex}"))
    try:
        w = checks.run(kb)
        out.append(_res("wider checks (warnings)", "INFO", checks.counts(w), [str(i)[:160] for i in w[:6]]))
    except Exception as ex:                                       # noqa: BLE001
        out.append(_res("wider checks (warnings)", "FAIL", note=f"{type(ex).__name__}: {ex}"))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            ok = doctor.run(s, [kb])
        fails = [l for l in buf.getvalue().splitlines() if l.startswith("[FAIL]")]
        out.append(_res("doctor: no FAIL lines", "FAIL" if fails or not ok else "PASS", {"lines": len(buf.getvalue().splitlines())},
                        fails))
    except Exception as ex:                                       # noqa: BLE001
        out.append(_res("doctor: no FAIL lines", "FAIL", note=f"{type(ex).__name__}: {ex}"))
    try:
        from intelkb import migrations
        st = migrations.status(kb)
        out.append(_res("data format guard", "PASS" if st.state == "ok" else "FAIL",
                        {"repo": st.repo, "local": st.local, "code": st.code}, note=st.state))
    except Exception as ex:                                       # noqa: BLE001
        out.append(_res("data format guard", "FAIL", note=f"{type(ex).__name__}: {ex}"))
    return out


def check_restore(ctx: Ctx) -> list[dict]:
    from intelkb import backup
    s, kb = ctx.open()
    try:
        ok, lines = backup.drill(s, [kb.name])
    except Exception as ex:                                       # noqa: BLE001
        return [_res("backup -> restore drill", "FAIL", note=f"{type(ex).__name__}: {ex}")]
    return [_res("backup -> restore drill", "PASS" if ok else "FAIL", {"lines": len(lines)},
                 [l for l in lines if l.startswith("FAIL")] or lines[-3:])]


# ------------------------------------------------------------------ all
CHECKS = [check_quotes_and_chain, check_entities, check_fact_placement, check_change_handling, check_extraction, check_traps,
          check_classification, check_language_and_export, check_search_quality, check_mcp, check_ops]


def run_all(ctx: Ctx, checks: list | None = None) -> list[dict]:
    out = []
    for fn in checks or CHECKS:
        t0 = time.time()
        try:
            res = fn(ctx)
        except Exception as ex:                                   # noqa: BLE001
            res = [_res(fn.__name__, "FAIL", note=f"check crashed: {type(ex).__name__}: {ex}",
                        examples=traceback.format_exc().splitlines()[-4:])]
        for r in res:
            r["seconds"] = round(time.time() - t0, 2)
            r["check"] = fn.__name__
        out += res
    return out


def summary(results: list[dict]) -> dict:
    c = {}
    for r in results:
        c[r["status"]] = c.get(r["status"], 0) + 1
    return c
