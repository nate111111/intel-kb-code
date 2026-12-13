"""Candidate facts (layer 2) and their promotion into the verified layer (layer 3).

candidates/<source_id>.yaml holds what the LLM extracted from one snapshot, each with a
verified verbatim quote. promote() turns candidates into Proposals against the entity
store: add evidence to an existing fact, a new fact, a new entity, or a dispute.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import mdstore, names, prompts, tradecraft
from .cite import Citer
from .entities import Entity, EntityStore, entity_id, fact_id
from .llm import LLM
from .ontology import Ontology
from .sources import Snapshot


# ------------------------------------------------------------------ extraction
CHARS_PER_TOKEN = 3.5          # rough; Hebrew/Arabic use more tokens per character than English


def _groups(snap: Snapshot, max_chars: int = 12000) -> list[str]:
    """Segments in reading order, each headed by its [anchor] and section path, packed into chunks.
    A segment longer than 1.25 x max_chars (an older snapshot with one giant segment, a long Word
    section) is cut at sentence ends into pieces that each carry the segment's [anchor]: no
    extraction prompt is ever much larger than max_chars."""
    from .longdoc import split_text
    out, cur, size = [], [], 0
    for g in snap.segments:
        tag = " (model description of the image, not source text)" if g.kind == "vision" else ""
        label = f" ({g.label})" if getattr(g, "label", "") else ""
        texts = [g.text] if len(g.text) <= max_chars * 1.25 else (split_text(g.text, max_chars) or [g.text])
        for k, t in enumerate(texts):
            more = f" (continued, piece {k + 1} of {len(texts)})" if len(texts) > 1 else ""
            piece = f"[{g.anchor}]{label}{tag}{more}\n{t}"
            if cur and size + len(piece) > max_chars:
                out.append("\n\n".join(cur)); cur, size = [], 0
            cur.append(piece); size += len(piece)
    if cur:
        out.append("\n\n".join(cur))
    return out


def _today() -> str:
    """The calendar day the per-document cap counts in (tests replace it to simulate nights)."""
    return dt.date.today().isoformat()


def parts_sig(groups: list[str]) -> str:
    """Fingerprint of how a snapshot was cut into extraction parts (resume only when unchanged)."""
    return mdstore.sha(f"{len(groups)}|" + "|".join(str(len(x)) for x in groups), 10)


def doc_cap(llm) -> int:
    """[ingest] max_fact_calls_per_doc_per_night: extraction parts of one document per night; 0 = no cap."""
    try:
        return max(0, int(_setting(llm, "ingest.max_fact_calls_per_doc_per_night", 200) or 0))
    except (TypeError, ValueError):
        return 200


def unfinished(repo: Path, source_id: str, version: int) -> dict | None:
    """The saved candidates of this snapshot when its extraction stopped part-way (long document:
    the nightly cap or the call budget); None when done, missing or for another version."""
    p = repo / "candidates" / f"{source_id}.yaml"
    if not p.exists():
        return None
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return None
    if int(d.get("version") or 0) != int(version):
        return None
    total, done = int(d.get("parts_total") or 0), int(d.get("parts_done") or 0)
    return d if total and done < total else None


_PROGRESS = re.compile(r"^(source_id|version|parts_done|parts_total): *'?([^'\n]*)'?$", re.M)


def in_progress(repo: Path) -> list[dict]:
    """Long documents whose fact extraction is still going on: [{source_id, version, done, total}].
    Reads only the head of each candidates file (the progress keys come first)."""
    out = []
    d = repo / "candidates"
    for p in sorted(d.glob("*.yaml")) if d.exists() else []:
        try:
            with open(p, encoding="utf-8") as fh:
                head = fh.read(2048)
        except OSError:
            continue
        kv = dict(_PROGRESS.findall(head))
        try:
            total, done = int(kv.get("parts_total") or 0), int(kv.get("parts_done") or 0)
        except ValueError:
            continue
        if total and done < total:
            out.append({"source_id": kv.get("source_id") or p.stem, "version": int(kv.get("version") or 0),
                        "done": done, "total": total})
    return out


def _setting(llm: LLM, key: str, default):
    s = getattr(llm, "settings", None)
    try:
        return s.get(key, default) if s is not None else default
    except Exception:
        return default


def _example(llm: LLM, citer: Citer) -> str:
    """Worked example for the fact prompt: [facts] example (a file in the KB repo, e.g.
    ontology/extraction_example.md, written for your own ontology), else a built-in one."""
    rel = _setting(llm, "facts.example", "ontology/extraction_example.md")
    repo = getattr(getattr(citer, "reg", None), "repo", None)
    if rel and repo is not None:
        p = Path(repo) / rel
        if p.exists():
            return p.read_text(encoding="utf-8").strip()
    return prompts.FACTS_EXAMPLE


def snap_quote(quote: str, text: str, min_score: float = 95.0) -> str | None:
    """The span of `text` that a nearly-exact quote was copied from (small model typos, spacing,
    punctuation), when the match is at least min_score (0-100). None otherwise."""
    from rapidfuzz import fuzz

    if not quote or not text or len(quote) > 2000:
        return None
    al = fuzz.partial_ratio_alignment(quote, text)
    if al is None or al.score < min_score:
        return None
    span = text[al.dest_start: al.dest_end].strip()
    return span if len(span) >= 8 else None


def _verify_pass(llm: LLM, items: list[dict]) -> dict[int, tuple[str, str]]:
    """One cheap call for a group of new candidates: does each quote state its claim?
    Returns {index: (verdict, reason)}; verdicts supported | partial | not_supported."""
    from . import nli
    if not items:
        return {}
    lines = []
    for n, c in enumerate(items, 1):
        lines.append(f"{n}. CLAIM: {nli.fact_hypothesis(c)}\n   QUOTE: {c['quote']}")
    try:
        ans = llm.json("fact_verify", prompts.FACT_VERIFY_SYSTEM,
                       prompts.as_data("claims and quotes", "\n".join(lines)))
    except Exception as e:
        from .llm import BudgetExceeded
        if isinstance(e, BudgetExceeded):
            raise
        return {}
    out = {}
    for ch in (ans.get("checks") or []) if isinstance(ans, dict) else []:
        try:
            out[int(ch.get("n"))] = (str(ch.get("verdict", "supported")), str(ch.get("reason") or "")[:200])
        except (TypeError, ValueError):
            continue
    return out


def extract(llm: LLM, snap: Snapshot, onto: Ontology, citer: Citer, as_of: tuple[str, str] | None = None,
            previous: dict | None = None, cap: int | None = None) -> dict:
    """as_of: (date, how it was found) for the document, see evidence_date(); copied onto each candidate.

    Long documents (longdoc.py): at most `cap` parts ([ingest] max_fact_calls_per_doc_per_night,
    counted per calendar day) are extracted per call; `previous` (unfinished() of the same snapshot)
    resumes after the last part done. The result carries parts_done / parts_total; "stopped" says
    why it stopped early ("cap" or "budget": the night's call budget, BudgetExceeded caught here so
    the parts done are kept; the caller saves and then stops the night).

    Recipe for small models (research report 08): ontology with definitions and domain/range, one
    worked example, chunks of ~[facts] chunk_tokens with section paths, the rules repeated at the end,
    evidence-first JSON; every quote checked in code (near-exact quotes snapped to the real text);
    then an optional cheap verify call per chunk and the claim-checker score per fact."""
    from . import nli
    from .llm import BudgetExceeded
    cands, rejected, unmapped = [], [], []
    seen = set()
    max_chars = int(int(_setting(llm, "facts.chunk_tokens", 1500)) * CHARS_PER_TOKEN)
    groups = _groups(snap, max_chars)
    sig = parts_sig(groups)
    today = _today()
    start, used_today, kept = 0, 0, []
    prev = previous if (previous and int(previous.get("version") or 0) == int(snap.version)
                        and previous.get("parts_sig") == sig) else None
    if prev:
        start = min(len(groups), int(prev.get("parts_done") or 0))
        used_today = int(prev.get("night_calls") or 0) if prev.get("night") == today else 0
        kept = [c for c in prev.get("candidates") or [] if isinstance(c, dict)]
        rejected = list(prev.get("rejected") or [])
        unmapped = list(prev.get("unmapped") or [])
        seen = {(mdstore.fold(c["subject"]), c["property"], mdstore.fold(str(c["object"]))) for c in kept
                if c.get("subject") and c.get("property")}
    cap = doc_cap(llm) if cap is None else max(0, int(cap))
    done, stopped = start, None
    verify_on = bool(_setting(llm, "facts.verify_pass", True))
    snap_min = float(_setting(llm, "facts.quote_snap_min", 95))
    example = _example(llm, citer)
    onto_text = onto.prompt_text()
    settings = getattr(llm, "settings", None)
    unknown_mode = str(_setting(llm, "ontology.unknown_relations", "queue"))
    from .ontology_ops import map_relation
    tc_cfg = None
    if tradecraft.on(getattr(llm, "settings", None), "time_qualifiers"):
        tc_cfg = tradecraft.load(getattr(getattr(citer, "reg", None), "repo", None))
    for grp in groups[start:]:
        if cap and used_today >= cap:
            stopped = "cap"
            break
        try:
            res = llm.json("facts", prompts.FACTS_SYSTEM,
                           f"ONTOLOGY:\n{onto_text}\n\n{example}\n\nDOCUMENT: {snap.meta.get('title')}\nTEXT:\n"
                           + prompts.as_data("document text", grp) + "\n\n" + prompts.FACTS_REMINDER)
        except BudgetExceeded:
            if done == 0 and not prev:
                raise                          # nothing done: as before (the document is retried whole)
            stopped = "budget"
            break
        used_today += 1
        unmapped += res.get("unmapped") or []
        new: list[dict] = []
        for f in res.get("facts") or []:
            if not isinstance(f, dict) or not all(f.get(k) for k in ("subject", "property", "object", "quote")):
                rejected.append({"fact": f, "reason": "missing field"}); continue
            flags = []
            mapped_from = None
            if not onto.is_prop(f["property"]) or onto.is_deprecated(f["property"]):
                # C3: relation names are fixed after approval; map to an approved property or queue it
                canon, how = map_relation(onto, f, settings, llm)
                if canon:
                    mapped_from = (str(f["property"]), how)
                    f["property"] = canon
                elif unknown_mode == "queue":
                    unmapped.append({"statement": str(f.get("quote"))[:300], "suggested_property": f["property"],
                                     "subject": f.get("subject"), "object": str(f.get("object")),
                                     "reason": "no approved property (queued for the next ontology version)"})
                    continue
                else:
                    flags.append("property not in ontology")
            if f.get("subject_type") and not onto.is_class(f["subject_type"]):
                flags.append("subject type not in ontology")
            if f.get("object_type") and not onto.is_class(f["object_type"]):
                flags.append("object type not in ontology")
            hint = f"{snap.source_id}@v{snap.version}#{f['anchor']}" if f.get("anchor") else None
            r = citer.verify(f["quote"], hint or snap.source_id, version=snap.version) if hint else \
                citer.verify(f["quote"], snap.source_id, version=snap.version)
            snapped = False
            if not r.ok and "model description" not in (r.reason or ""):
                segs = [g for g in snap.segments if g.kind != "vision"]
                if f.get("anchor"):
                    segs.sort(key=lambda g: g.anchor != f["anchor"])
                for g in segs[:60]:
                    span = snap_quote(f["quote"], g.text, snap_min)
                    if span:
                        r2 = citer.verify(span, f"{snap.source_id}@v{snap.version}#{g.anchor}", version=snap.version)
                        if r2.ok:
                            r, snapped = r2, True
                            break
            if not r.ok:
                rejected.append({"fact": f, "reason": r.reason}); continue
            key = (mdstore.fold(f["subject"]), f["property"], mdstore.fold(str(f["object"])))
            if key in seen:
                continue
            seen.add(key)
            c = {
                "id": "c-" + mdstore.sha("|".join(key) + r.key, 8),
                "subject": f["subject"], "subject_type": f.get("subject_type"),
                "property": f["property"], "object": str(f["object"]), "object_type": f.get("object_type"),
                "quote": r.quote, "cite": r.key, "quote_sha": r.quote_sha, "source_title": r.title,
                "flags": flags, "status": "candidate",
                **({"as_of": as_of[0], "as_of_source": as_of[1]} if as_of and as_of[0] else {}),
            }
            if snapped:
                c["quote_snapped"] = True
            if mapped_from:
                c["property_mapped_from"], c["property_mapping"] = mapped_from
            if f.get("info_type") in ("information", "assumption"):
                c["info_type"] = f["info_type"]
            if tc_cfg is not None:                 # time qualifiers ("since", "planned", ...): tradecraft.py
                tradecraft.apply_time(c, tc_cfg)
            if isinstance(f.get("confidence"), (int, float)) and not isinstance(f.get("confidence"), bool):
                c["confidence"] = round(float(f["confidence"]), 2)
            new.append(c)
        if verify_on and new:
            try:
                verdicts = _verify_pass(llm, new)
            except BudgetExceeded:             # this part is redone next time (its facts are not kept)
                stopped = "budget"
                break
            keep = []
            for n, c in enumerate(new, 1):
                v, why = verdicts.get(n, ("supported", ""))
                if v == "not_supported":
                    rejected.append({"fact": {k: c[k] for k in ("subject", "property", "object", "quote")},
                                     "reason": f"verify pass: not supported{': ' + why if why else ''}"})
                    continue
                if v == "partial":
                    c["verify"], c["verify_reason"] = "partial", why
                keep.append(c)
            new = keep
        cands += new
        done += 1
    # claim checker (nli.py): premise = quote with context, hypothesis = the fact as a sentence
    scorer = nli.get_scorer(llm.settings) if getattr(llm, "settings", None) is not None else None
    if scorer is not None and cands:
        segs = {g.anchor: g.text for g in snap.segments}
        pairs = [(nli.premise(c["quote"], segs.get(c["cite"].rsplit("#", 1)[-1])), nli.fact_hypothesis(c))
                 for c in cands]
        try:
            scores = scorer.score(pairs)
        except Exception:
            scores = []
        thr = nli.threshold(llm.settings)
        for c, sc in zip(cands, scores):
            c["meaning_score"] = round(float(sc), 3)
            if sc < thr:
                c["meaning_flag"] = f"claim checker {sc:.2f} < {thr:.2f}: the quote may not state this fact"
    out = {"source_id": snap.source_id, "version": snap.version,
           "parts_done": done, "parts_total": len(groups), "parts_sig": sig,
           "night": today, "night_calls": used_today,
           "extracted_by": llm.stamp("facts"), "ontology_version": onto.version,
           "candidates": kept + cands, "rejected": rejected, "unmapped": unmapped}
    if stopped and done < len(groups):
        out["stopped"] = stopped
    return out


def save_candidates(repo: Path, data: dict) -> Path:
    p = repo / "candidates" / f"{data['source_id']}.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8", newline="\n")
    return p


def load_candidates(repo: Path) -> list[dict]:
    out = []
    for p in sorted((repo / "candidates").glob("*.yaml")) if (repo / "candidates").exists() else []:
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        for c in d.get("candidates", []):
            c.setdefault("extracted_by", d.get("extracted_by"))
            if d.get("ontology_version"):
                c.setdefault("ontology_version", d.get("ontology_version"))
            out.append(c)
    return out


# ------------------------------------------------------------------ promotion
@dataclass
class Proposal:
    kind: str                  # add_source | new_fact | new_entity | dispute | supersede | possible_duplicate
    entity_id: str
    fact_id: str | None
    summary: str
    candidate_ids: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)

    @property
    def needs_human(self) -> bool:
        return self.kind in ("new_fact", "new_entity", "dispute", "supersede", "possible_duplicate") or bool(self.flags)


def _evidence(c: dict) -> dict:
    ev = {"cite": c["cite"], "quote": c["quote"], "quote_sha": c["quote_sha"], "source_title": c.get("source_title")}
    if c.get("as_of"):
        ev["as_of"], ev["as_of_source"] = c["as_of"], c.get("as_of_source", "unknown")
    return tradecraft.evidence_time(ev, c)      # reported_at, extracted_at, time qualifiers


def _sources(f: dict) -> set[str]:
    return {ev["cite"].split("@")[0] for ev in f.get("evidence", [])}


def _status_for(f: dict, verification: str, min_sources: int, repo: Path | None = None, settings=None) -> str:
    """verified needs two independent originators ([tradecraft] corroboration; tradecraft.py), else two
    distinct sources when that is off or the repo is unknown."""
    return tradecraft.status_for(repo, f, settings)



# ------------------------------------------------------------------ as-of dates and supersession
_DATE = re.compile(r"^(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?")
TRUSTED_DEFAULT = ("document", "confluence_version", "file_mtime")


def norm_date(v) -> str | None:
    """'2026-03-15', '2026-03', '2026' (also datetimes and dates) -> normalised string, else None."""
    if v is None:
        return None
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()[:10]
    m = _DATE.match(str(v).strip())
    if not m:
        return None
    y, mo, d = m.group(1), m.group(2), m.group(3)
    try:
        if d:
            return dt.date(int(y), int(mo), int(d)).isoformat()
        if mo:
            dt.date(int(y), int(mo), 1)
            return f"{y}-{int(mo):02d}"
        return y
    except ValueError:
        return None


def date_span(v: str) -> tuple[dt.date, dt.date]:
    """A (possibly partial) date as the interval it covers: '2026' -> 1 Jan..31 Dec 2026."""
    parts = v.split("-")
    y = int(parts[0])
    if len(parts) == 1:
        return dt.date(y, 1, 1), dt.date(y, 12, 31)
    m = int(parts[1])
    if len(parts) == 2:
        nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
        return dt.date(y, m, 1), nxt - dt.timedelta(days=1)
    d = dt.date.fromisoformat(v)
    return d, d


def evidence_date(repo: Path, snap: Snapshot) -> tuple[str | None, str]:
    """Best date for what a document says: its own date (card), the Confluence version date, the
    file's modified time, else the ingest date (not trusted for supersession by default)."""
    try:
        from . import cards
        card = cards.load(repo, snap.source_id) or {}
        d = norm_date(card.get("date"))
        if d:
            return d, "document"
    except Exception:
        pass
    origin = snap.meta.get("origin") or {}
    d = norm_date(origin.get("page_updated"))
    if d:
        return d, "confluence_version"
    p = origin.get("path")
    if p:
        try:
            return dt.date.fromtimestamp(Path(p).stat().st_mtime).isoformat(), "file_mtime"
        except OSError:
            pass
    d = norm_date(snap.meta.get("ingested_at"))
    return (d, "ingested") if d else (None, "unknown")


def _future(d: str | None) -> bool:
    """A date that starts after tomorrow: a skewed clock or a typo, never evidence that a value is newer."""
    try:
        return bool(d) and date_span(d)[0] > dt.date.today() + dt.timedelta(days=1)
    except (ValueError, IndexError):
        return True


def _trusted(s) -> set[str]:
    return set(s.get("facts.supersede_trust", list(TRUSTED_DEFAULT)) if s is not None else TRUSTED_DEFAULT)


def fact_date(f: dict, trusted: set[str]) -> str | None:
    """Latest trusted as-of date among a fact's evidence."""
    best = None
    for ev in f.get("evidence", []):
        d = ev.get("as_of")
        if d and ev.get("as_of_source") in trusted and not _future(d) and (best is None or date_span(d)[1] > date_span(best)[1]):
            best = d
    return best


def clash_outcome(c: dict, clashes: list[dict], s=None, repo: Path | None = None) -> tuple[str, str | None, dict]:
    """A single-valued property gets a different value. Returns (kind, direction, dates):
    kind 'supersede' with direction 'new_newer' (the new value replaces the old ones) or 'new_older'
    (the new value is history), or 'dispute' when dates are missing, equal or mixed."""
    handling = s.get("facts.change_handling", "supersede_if_newer") if s is not None else "dispute"
    trusted = _trusted(s)
    dates = {f["id"]: fact_date(f, trusted) for f in clashes}
    if handling != "supersede_if_newer":
        return "dispute", None, dates
    gap = int(s.get("facts.supersede_min_days", 1))
    new = c.get("as_of") if c.get("as_of_source") in trusted and not _future(c.get("as_of")) else None
    if tradecraft.blocks_supersede(c, s, tradecraft.load(repo)):       # "planned", "about": the date is too soft (time.yaml)
        return "dispute", None, dates
    if not new or any(v is None for v in dates.values()):
        return "dispute", None, dates
    n0, n1 = date_span(new)
    if all((n0 - date_span(v)[1]).days >= gap for v in dates.values()):
        return "supersede", "new_newer", dates
    if all((date_span(v)[0] - n1).days >= gap for v in dates.values()):
        return "supersede", "new_older", dates
    return "dispute", None, dates

# ------------------------------------------------------------------ fixed decision per new fact (research D4)
DECISIONS = ("add", "update", "duplicate", "conflict")


def same_value(ent: Entity, prop: str, value, fid: str | None = None) -> dict | None:
    """The fact on this entity with this property and value: by id, else by property + folded value
    (a fact keeps its id when `intelkb ontology-migrate` renames its property)."""
    if fid:
        f = ent.fact(fid)
        if f is not None:
            return f
    v = mdstore.fold(str(value))
    return next((f for f in ent.facts if f.get("property") == prop and mdstore.fold(str(f.get("value"))) == v
                 and f.get("status") not in ("retired",)), None)


def decide_fact(llm: LLM, store: EntityStore, onto: Ontology, c: dict, s=None, merge: int = 92,
                review: int = 80) -> dict | None:
    """One short call per new fact whose entity already has live facts with the same property: the model
    picks exactly one of add | update | duplicate | conflict (forced JSON). Stored on the candidate as
    c["decision"]; it labels the change and decides how it is applied (outcome()). None when no call is
    needed (no comparable facts, the same value already there, or [facts] decision = "rules")."""
    if s is None or str(s.get("facts.decision", "llm")) != "llm" or llm is None:
        return None
    s_res = store.resolve(c["subject"], c.get("subject_type"), merge, review)
    ent = store.get(s_res["match"]) if s_res["match"] else None
    if ent is None:
        return None
    existing = [f for f in ent.live_facts() if f.get("property") == c["property"]]
    if not existing:
        return None
    prop = onto.props.get(c["property"])
    value = c["object"]
    if (prop is not None and prop.kind == "object") or c.get("object_type"):
        o_res = store.resolve(c["object"], c.get("object_type"), merge, review)
        value = o_res["match"] or value
    if same_value(ent, c["property"], value, fact_id(ent.id, c["property"], value)):
        return None                                       # the rules handle it: another source
    trusted = _trusted(s)

    def show(v):
        e = store.get(str(v))
        return f"{e.name} ({e.id})" if e is not None else str(v)

    lines = [f"{f['id']}: {ent.name} {c['property'].replace('_', ' ')} {show(f['value'])} [{f['status']}]"
             f" as of {fact_date(f, trusted) or 'unknown'}; quote: \"{(f.get('evidence') or [{}])[0].get('quote', '')[:200]}\""
             for f in existing[:12]]
    new = (f"NEW: {c['subject']} {c['property'].replace('_', ' ')} {c['object']} as of {c.get('as_of') or 'unknown'}"
           f"\nQUOTE: \"{c['quote']}\"")
    p = onto.props.get(c["property"])
    head = (f"PROPERTY {c['property']}: {p.comment if p else ''} "
            f"({'single-valued' if p and p.functional else 'can have several values'})\n")
    try:
        ans = llm.json("fact_decision", prompts.FACT_DECISION_SYSTEM,
                       head + prompts.as_data("new fact", new) + "\n\nEXISTING FACTS:\n"
                       + prompts.as_data("existing facts", "\n".join(lines)))
    except Exception as e:
        from .llm import BudgetExceeded
        if isinstance(e, BudgetExceeded):
            raise
        return None
    d = str((ans or {}).get("decision", "")).lower() if isinstance(ans, dict) else ""
    if d not in DECISIONS:
        return None
    tgt = ans.get("target")
    ids = {f["id"] for f in existing}
    if tgt not in ids:
        tgt = next(iter(ids)) if (len(ids) == 1 and d != "add") else None
    return {"decision": d, "target": tgt, "reason": str(ans.get("reason") or "")[:200],
            "by": f"ai:{getattr(llm, 'model', 'llm')}", "entity": ent.id}


def outcome(c: dict, ent: Entity | None, rule_kind: str, clash: list[dict]) -> tuple[str, list[dict], str | None]:
    """Final kind of change for a candidate: (kind, facts it acts on, reason a person must decide or None).
    No decision or 'add': the rules (decision 27: dated supersession, else dispute) stand.
    duplicate -> add_source to the target fact; update -> supersede the target; conflict -> dispute.
    A decision that differs from the rules, or whose target is gone, always goes to a person."""
    d = c.get("decision") or {}
    kind = d.get("decision")
    if not kind or kind == "add" or ent is None:      # on a single-valued property the date rules decide
        return rule_kind, clash, None
    tgt = ent.fact(d.get("target") or "") if d.get("target") else None
    if tgt is None or tgt.get("status") not in ("verified", "single_source", "ai_verified", "disputed"):
        return rule_kind, clash, f"fact decision '{kind}': target {d.get('target')} not found; rules applied"
    why = f"fact decision '{kind}' of {tgt['id']}" + (f": {d['reason']}" if d.get("reason") else "")
    if kind == "duplicate":
        return "add_source", [tgt], why
    if kind == "update":
        same = rule_kind == "supersede" and [f["id"] for f in clash] == [tgt["id"]]
        return "supersede", [tgt], (None if same else why)
    return "dispute", [tgt], None if rule_kind == "dispute" else why


def classify(store: EntityStore, onto: Ontology, c: dict, merge: int = 92, review: int = 80, s=None) -> str:
    """Predict the proposal kind for a candidate without writing anything (no LLM)."""
    s_res = store.resolve(c["subject"], c.get("subject_type"), merge, review, names.context_for(c, "subject", store))
    if not s_res["match"]:
        return "new_entity"
    prop = onto.props.get(c["property"])
    if (prop is not None and prop.kind == "object") or c.get("object_type"):
        o_res = store.resolve(c["object"], c.get("object_type"), merge, review, names.context_for(c, "object", store))
        if not o_res["match"]:
            return "new_entity"
        value = o_res["match"]
    else:
        value = c["object"]
    ent = store.get(s_res["match"])
    if same_value(ent, c["property"], value, fact_id(ent.id, c["property"], value)):
        return "add_source"
    kind, clash = "new_fact", []
    if onto.functional(c["property"]):
        clash = [f for f in ent.live_facts() if f["property"] == c["property"] and f["value"] != value]
        if clash:
            kind = clash_outcome(c, clash, s, store.repo)[0]
    return outcome(c, ent, kind, clash)[0]


def promote(store: EntityStore, onto: Ontology, candidates: list[dict], llm: LLM | None = None,
            verification: str = "human", min_sources: int = 2, merge: int = 92, review: int = 80,
            actor: str = "intelkb-bot", allow: set[str] | None = None, settings=None,
            approvals: dict[str, dict] | None = None) -> list[Proposal]:
    """Apply candidates to the entity store (working tree) and describe each change.

    allow: only apply candidates whose predicted kind is in this set (e.g. {"add_source"} for
    the auto-merge pass). New facts get verified_by 'pending-review': the merge request is the review.
    settings: enables [facts] change_handling (supersession); None keeps the old dispute behaviour.
    approvals: candidate id -> {status, verified_by, review, subject_same_as, object_same_as} for
    changes already approved without a person (review policy); applied straight to this store.
    """
    props: list[Proposal] = []
    approvals = approvals or {}
    for c in candidates:
        if c.get("flags") or c.get("status") != "candidate":
            continue
        if allow is not None and classify(store, onto, c, merge, review, settings) not in allow:
            continue
        ok = approvals.get(c["id"])
        if ok:
            _apply_same_as(store, c, ok, actor)
        nm_ids, nm_flags = _apply_name_merges(store, c, actor)     # [names] ai_merge = "earned"
        ai_names = c.get("_name_ai") or {}
        s_res = store.resolve(c["subject"], c.get("subject_type"), merge, review, names.context_for(c, "subject", store))
        sid, sflags = _pick(store, s_res, c["subject"], llm if not ok else None, ai_names.get("subject"))
        sflags = nm_flags + sflags
        if ok and s_res["ambiguous"] and not s_res["match"]:
            sflags = [f"AI reviewer judged '{c['subject']}' a new entity (similar: {', '.join(s_res['ambiguous'])})"]
        prop = onto.props.get(c["property"])
        is_obj = (prop is not None and prop.kind == "object") or bool(c.get("object_type"))
        oflags: list[str] = []
        if is_obj:
            o_res = store.resolve(c["object"], c.get("object_type"), merge, review, names.context_for(c, "object", store))
            oid, oflags = _pick(store, o_res, c["object"], llm if not ok else None, ai_names.get("object"))
            if ok and o_res["ambiguous"] and not o_res["match"]:
                oflags = [f"AI reviewer judged '{c['object']}' a new entity (similar: {', '.join(o_res['ambiguous'])})"]
            if store.get(oid) is None:
                oe = Entity(oid, c.get("object_type") or "Thing", c["object"])
                if ok:
                    oe.meta["created_by"] = ok["verified_by"]
                store.upsert(oe, actor)
                props.append(Proposal("new_entity", oid, None, f"New entity: {c['object']} ({c.get('object_type')})",
                                      [c["id"]], oflags))
            value = oid
        else:
            value = c["object"]
        ent = store.get(sid)
        if ent is None:
            ent = Entity(sid, c.get("subject_type") or "Thing", c["subject"])
            if s_res.get("same_name") and s_res.get("qualifier"):
                ent.meta["qualifier"] = s_res["qualifier"]       # same name as another person: what tells them apart
            if ok:
                ent.meta["created_by"] = ok["verified_by"]
            q = f", {ent.meta['qualifier']}" if ent.meta.get("qualifier") else ""
            props.append(Proposal("new_entity", sid, None, f"New entity: {c['subject']} ({ent.type}{q})",
                                  [c["id"]], sflags))
        fid = fact_id(sid, c["property"], value)
        existing = same_value(ent, c["property"], value, fid)
        dec_kind, dec_targets, dec_why = None, [], None
        if existing is None and c.get("decision") and store.get(sid) is not None:
            rule_kind, rule_clash = "new_fact", []
            if onto.functional(c["property"]):
                rule_clash = [f for f in ent.live_facts() if f["property"] == c["property"] and f["value"] != value]
                if rule_clash:
                    rule_kind = clash_outcome(c, rule_clash, settings, store.repo)[0]
            dec_kind, dec_targets, dec_why = outcome(c, ent, rule_kind, rule_clash)
            if dec_kind == "add_source":
                existing = dec_targets[0]
        if existing is not None:
            fid = existing["id"]
        c["status"] = "proposed"
        if existing:
            if c["cite"] not in {ev["cite"] for ev in existing.get("evidence", [])}:
                existing.setdefault("evidence", []).append(_evidence(c))
                before = existing["status"]
                if existing["status"] in ("single_source", "verified"):
                    existing["status"] = _status_for(existing, verification, min_sources, store.repo, settings)
                _merge_followup(store, nm_ids, sid, fid, False, c["cite"])
                props.append(Proposal("add_source", sid, fid,
                                      f"Extra source for '{c['subject']} {c['property']} {c['object']}'"
                                      + (f" ({before} -> {existing['status']})" if before != existing["status"] else "")
                                      + (f" [decision: duplicate of {fid}]" if dec_kind == "add_source" else ""),
                                      [c["id"]]))
                store.upsert(ent, actor)
            continue
        new = {"id": fid, "property": c["property"], "value": value, "status": "single_source",
               "evidence": [_evidence(c)], "extracted_by": c.get("extracted_by"),
               "verified_by": "pending-review", "ontology_version": c.get("ontology_version") or onto.version}
        if c.get("property_mapped_from"):
            new["property_mapped_from"] = c["property_mapped_from"]
        if c.get("decision"):
            new["decision"] = {k: c["decision"].get(k) for k in ("decision", "target", "reason", "by")}
        kind, direction, dates, clash = "new_fact", None, {}, []
        summary = None
        if onto.functional(c["property"]):
            clash = [f for f in ent.live_facts() if f["property"] == c["property"] and f["value"] != value]
            if clash:
                kind, direction, dates = clash_outcome(c, clash, settings, store.repo)
        if dec_kind in ("supersede", "dispute") and dec_targets and \
                (c.get("decision") or {}).get("decision") in ("update", "conflict"):
            # D4: the fixed decision names the fact it updates or contradicts (also on multi-valued properties)
            clash = dec_targets
            trusted = _trusted(settings)
            dates = {f["id"]: fact_date(f, trusted) for f in clash}
            kind, direction = dec_kind, ("new_newer" if dec_kind == "supersede" else None)
        if ok and ok.get("kind") and kind != ok["kind"]:
            # approved as one kind of change, but applying it now is another (e.g. it clashes with a
            # fact applied earlier in this batch): do not apply; the caller plans it again.
            c["status"] = "candidate"
            c["_replan"] = True
            if store.get(sid) is None:       # the subject entity was only created in memory: drop it
                props[:] = [p for p in props if not (p.kind == "new_entity" and p.entity_id == sid
                                                     and c["id"] in p.candidate_ids)]
            continue
        if clash:
            if direction == "new_newer":
                if c.get("as_of"):
                    new["valid_from"] = c["as_of"]
                new["supersedes"] = [f["id"] for f in clash]
                for f in clash:
                    f["status_before_supersede"] = f["status"]
                    f["status"] = "superseded"
                    f["superseded_by"] = fid
                    if c.get("as_of"):
                        f["valid_until"] = c["as_of"]
                    f["superseded_at"] = dt.date.today().isoformat()      # KB time (tradecraft F3)
                summary = (f"Supersedes {', '.join(f['id'] for f in clash)}: {c['subject']} {c['property']} "
                           f"{c['object']} (as of {c.get('as_of') or 'unknown'}; was {', '.join(str(f['value']) for f in clash)} "
                           f"as of {', '.join(str(dates[f['id']]) for f in clash)})")
            elif direction == "new_older":
                later = min(clash, key=lambda f: date_span(dates[f["id"]])[0])
                new["status"] = "superseded"
                new["superseded_by"] = later["id"]
                new["valid_until"] = dates[later["id"]]
                if c.get("as_of"):
                    new["valid_from"] = c["as_of"]
                summary = (f"History: {c['subject']} {c['property']} {c['object']} as of {c.get('as_of')}, "
                           f"replaced by {later['id']} ({later['value']}) as of {dates[later['id']]}")
            else:
                kind = "dispute"
                new["status"] = "disputed"
                new["disputes"] = [f["id"] for f in clash]
                for f in clash:
                    f["status"] = "disputed"
                    f.setdefault("disputed_by", []).append(fid)
        if verification == "human_or_two_sources" and kind == "new_fact":
            new["status"] = _status_for(new, verification, min_sources, store.repo, settings)
        tradecraft.stamp_new_fact(new, c, store.repo, settings, ent)     # recorded_at, review_by, info_type
        if ok:
            if new["status"] != "superseded":
                new["status"] = ok["status"]
            new["verified_by"] = ok["verified_by"]
            new["verified_at"] = dt.date.today().isoformat()
            new["review"] = ok["review"]
        ent.facts.append(new)
        store.upsert(ent, actor)
        _merge_followup(store, nm_ids, sid, fid, True, c["cite"])
        label = {"dispute": "Dispute", "supersede": "Supersession"}.get(kind, "New fact")
        dec = (c.get("decision") or {}).get("decision")
        props.append(Proposal(kind, sid, fid, (summary or f"{label}: {c['subject']} {c['property']} {c['object']}")
                              + (f" [decision: {dec}]" if dec else ""),
                              [c["id"]], sflags + oflags))
    return props


def _apply_same_as(store: EntityStore, c: dict, ok: dict, actor: str) -> None:
    """The AI reviewer said a new name is an existing entity: record it as an alias first."""
    for side, key in (("subject", "subject_same_as"), ("object", "object_same_as")):
        eid = ok.get(key)
        e = store.get(eid) if eid else None
        name = c.get(side)
        if e and name and names.add_alias(e, name):
            store.upsert(e, actor)
            names.log_merge(store.repo, {"kind": "alias", "keep": e.id, "name": name, "by": ok.get("verified_by"),
                                         "why": "reviewer said same entity"})


def _apply_name_merges(store: EntityStore, c: dict, actor: str) -> tuple[list[str], list[str]]:
    """Merges the AI earned the right to make (name_review, [names] ai_merge = "earned"): the new name
    becomes a recorded, undoable merge (a stub entity merged into the existing one, entities/_merges.jsonl),
    so the fact then resolves to the existing entity. Hard blocks are checked again here (the
    never-merge list may have changed). Returns (merge ids, flags for the merge request)."""
    ids, flags = [], []
    from . import name_review
    for nm in c.get("name_merges") or []:
        keep, name, typ = nm.get("keep"), c.get(nm.get("side", "subject")), nm.get("type")
        if not keep or not name or store.get(keep) is None:
            continue
        hit = store.resolve(name, typ)
        if hit.get("match") == keep:
            continue
        m = store.matcher()
        block = name_review.hard_block(m, name, keep, typ, {"source": str(c.get("cite") or "").split("@", 1)[0]})
        if block:
            flags.append(f"AI merge of '{name}' into {keep} not applied: {block}")
            continue
        drop = nm.get("new_id") or entity_id(typ or "Thing", name)
        if store.get(drop) is None:
            stub = Entity(drop, typ or store.get(keep).type, name)
            stub.meta["created_by"] = nm.get("by")
            store.upsert(stub, actor)
            store.reload()
        try:
            row = names.merge_entities(store, keep, drop, nm.get("by") or "ai", nm.get("why", ""),
                                       {"ai_merge": True, "earned": True, "item": nm.get("item"),
                                        "kind": nm.get("kind"), "score": nm.get("score"), "candidate": c.get("id")})
        except ValueError as e:
            flags.append(f"AI merge of '{name}' into {keep} not applied: {e}")
            continue
        ids.append(row["id"])
        flags.append(f"AI merged '{name}' into {keep} ({nm.get('kind')}, earned; undo: intelkb names unmerge {row['id']})")
    return ids, flags


def _merge_followup(store: EntityStore, merge_ids: list[str], eid: str, fid: str, created: bool, cite: str) -> None:
    """Record what a fact did on the entity an AI merge joined, so `names unmerge` can move it back."""
    for mid in merge_ids:
        names.log_merge(store.repo, {"kind": "merge_followup", "of": mid, "entity": eid, "fact": fid,
                                     "created": created, "cite": cite})


def _pick(store: EntityStore, res: dict, name: str, llm: LLM | None,
          ai: dict | None = None) -> tuple[str, list[str]]:
    """Entity id for a name, with flags for the merge request. Name pairs the AI already decided
    (name_review; ai = {entity id: {item, decision, reason, show}}) get a line naming the pair, with
    the AI's call only when [review] show_ai_verdict = "always"; no second model call. Otherwise
    [names] llm_check: 'suggest' (default, B3): a model's 'same' only adds advice for the person;
    'merge': the model may decide (old rule); 'off': no model call. The model never rules a pair
    out: unsure pairs stay flagged either way."""
    flags = list(res.get("needs_person") or [])
    if res["match"]:
        if res.get("score", 100) < 100:
            # merged by name similarity: keep the spelling as an alias so the merge is visible
            e = store.get(res["match"])
            if e is not None and names.add_alias(e, name):
                store.upsert(e)
                names.log_merge(store.repo, {"kind": "alias", "keep": e.id, "name": name, "by": "name-similarity",
                                             "why": f"name similarity {res['score']}"})
                flags.append(f"merged '{name}' into {res['match']} by name similarity {res['score']} "
                             f"(recorded as an alias)")
        return res["match"], flags
    if res["ambiguous"]:
        mode = str(names.CFG.get("llm_check", "suggest")) if names.engine() == "probabilistic" else "merge"
        if names.CFG.get("_ai_merge_never"):
            mode = "off"
        ai = ai or {}
        for cand in res["ambiguous"]:
            info = ai.get(cand)
            if info:
                flags.append(f"name pair {info['item']} ({info['kind']}): record your call with `intelkb names "
                             f"decide {info['item']} merge|apart`"
                             + (f"; AI says {info['decision']}: {info['reason']}" if info.get("show") else "")[:300])
        if llm is not None and mode != "off":
            for cand in res["ambiguous"]:
                e = store.get(cand)
                if e is None or cand in ai:
                    continue
                ans = names.model_check(llm, name, e)
                if ans["same"] and mode == "merge":
                    if names.add_alias(e, name):
                        store.upsert(e)
                    names.log_merge(store.repo, {"kind": "alias", "keep": cand, "name": name, "by": "llm",
                                                 "why": ans["reason"]})
                    return cand, [f"merged '{name}' into {cand} by LLM: {ans['reason']}"[:200]]
                if ans["same"]:
                    flags.append(f"model suggests '{name}' is {cand}: {ans['reason']}"[:200])
        return res["new_id"], flags + [f"possible duplicate of {', '.join(res['ambiguous'])}"]
    return res["new_id"], flags


def mark_recheck(store: EntityStore, source_id: str, new_version: int, actor: str = "intelkb-bot") -> list[str]:
    """A source changed: facts whose evidence cites an older version need a recheck."""
    touched = []
    for e in store.all():
        changed = False
        for f in e.facts:
            for ev in f.get("evidence", []):
                sid, rest = ev["cite"].split("@", 1)
                if sid == source_id and int(rest[1:].split("#")[0]) < new_version and f["status"] != "retired":
                    if f["status"] != "needs_recheck":
                        f["previous_status"] = f["status"]
                        f["status"] = "needs_recheck"
                        changed = True
                        touched.append(f["id"])
        if changed:
            store.upsert(e, actor)
    return touched


def recheck(store: EntityStore, citer: Citer, actor: str = "intelkb-bot", settings=None) -> dict:
    """Re-verify needs_recheck facts against the current snapshot of their sources.

    Evidence still found verbatim is moved to the new version; evidence that vanished is kept
    but marked stale. A fact keeps its status while at least one valid source remains.
    """
    out = {"restored": [], "still_missing": []}
    for e in store.all():
        changed = False
        for f in e.facts:
            if f.get("status") != "needs_recheck" or f.get("recheck_reason") == "review_by":
                continue                 # review-by lapses wait for their owner (tradecraft.lapse)
            for ev in f.get("evidence", []):
                sid = ev["cite"].split("@")[0]
                r = citer.verify(ev["quote"], sid)          # current version
                if r.ok:
                    ev["cite"], ev["quote_sha"] = r.key, r.quote_sha
                    ev.pop("stale", None)
                else:
                    ev["stale"] = True
            valid = [ev for ev in f.get("evidence", []) if not ev.get("stale")]
            if valid:
                prev = f.pop("previous_status", "single_source")
                if prev in ("verified", "single_source"):
                    prev = tradecraft.status_for(store.repo, f, settings)
                f["status"] = prev
                out["restored"].append(f["id"])
            else:
                out["still_missing"].append(f["id"])
            changed = True
        if changed:
            store.upsert(e, actor)
    return out
