"""The AI does the name-matching work in shadow, then earns trust (docs/NAMES.md section 7).

For every name pair that goes to a person, the AI also decides: merge, keep apart, or unsure, with a
reason and the evidence it used. It uses the review framework (review.py): k self-consistency samples
combined into a score (E2), the per-kind calibrated threshold, and review/decisions.jsonl, so
`intelkb review-audit` and `intelkb names eval` report how often the AI agrees with people per kind.

Kinds of name pair (review kinds; one decision-log row per pair, id "name:<hash of the two ids>"):
  alias              a new name from a document may be an existing entity (same script)
  name_cross_script  the same, or two entities, written in different scripts (Hebrew vs Arabic vs Latin)
  name_merge         two existing entities may be one (same script; `intelkb names duplicates`)
  name_split         a person splits one entity in two (`intelkb names split`): would the AI keep them together?

Decisions are logged as approve (= merge), reject (= keep apart) or escalate (= unsure), with
name_decision, evidence and pair next to them. A person's decision on the same pair (names merge,
never-merge, unmerge, split, decide) is logged under the same id.

[names] ai_merge (per kind, or one value for all): "shadow" (default: the AI decides, nothing changes),
"earned" (the AI may merge pairs of a kind whose audit passed, data/<kb>/names_earned.json; never
against a hard block: numbers/designators, different written vowels, the never-merge list, or a common
person name without B3's second signal; every AI merge is in entities/_merges.jsonl, undoable, and
flagged in the digest), "never" (no AI decision). The review policy caps it: earned works only where
the alias kind is "ai" (not under the default shadow preset); strict means never.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
from pathlib import Path

from . import mdstore, names, prompts, review

log = logging.getLogger("intelkb.names")

NAME_KINDS = ("alias", "name_cross_script", "name_merge", "name_split")
MODES = ("shadow", "earned", "never")
TO_REVIEW = {"merge": "approve", "apart": "reject", "unsure": "escalate"}
FROM_REVIEW = {v: k for k, v in TO_REVIEW.items()}


# ------------------------------------------------------------------ settings
def mode(s, kind: str) -> str:
    """shadow | earned | never for one kind of name pair ([names] ai_merge: a string, or a table per
    kind with an optional "default"), capped by the review policy of the alias kind: "human" (strict
    preset, or [review.kinds] alias = "human") = never; "shadow" (the default shadow preset, alias =
    "shadow", or the audit's fallback) turns earned into shadow. AI name merges need alias = "ai"
    (balanced or ai_first preset, or [review.kinds] alias = "ai") AND ai_merge = "earned"."""
    v = s.get("names.ai_merge", "shadow") if s is not None else "shadow"
    if isinstance(v, dict):
        v = v.get(kind, v.get("default", "shadow"))
    v = str(v or "shadow").lower()
    if v not in MODES:
        v = "shadow"
    if v != "never" and s is not None:
        rm = review.mode(s, "alias")
        if rm == "human":                # strict preset or [review.kinds] alias = "human": no AI at all
            return "never"
        if v == "earned" and rm != "ai":  # shadow preset (default), alias = "shadow" or audit fallback:
            return "shadow"              # the AI decides but never merges; opt in with alias = "ai"
    return v


def wrong_merge_weight(s) -> float:
    return float(s.get("names.wrong_merge_weight", 5.0)) if s is not None else 5.0


# ------------------------------------------------------------------ ids and kinds
def pair_id(a: str, b: str) -> str:
    """One id per pair of entity ids, whatever the order."""
    x, y = sorted((str(a), str(b)))
    return "name:" + mdstore.sha(f"{x}|{y}", 12)


def kind_for(name_a: str, name_b: str, base: str) -> str:
    """name_cross_script when the two names are in different scripts, else base."""
    sa, sb = names.script_of(name_a or ""), names.script_of(name_b or "")
    if sa != sb and "other" not in (sa, sb):
        return "name_cross_script"
    return base


def hard_block(m, name: str, eid: str, type_: str | None = None, context: dict | None = None,
               corroborated: bool = False) -> str:
    """Why the AI may never merge this pair, '' when nothing blocks: different numbers/designators,
    the never-merge list, different entity types, the same key with different written vowels, or a
    common person name without a second signal (B3: shared source, neighbour or id; from `context`
    as in names.Matcher.score, or `corroborated` when the caller checked two existing entities)."""
    if eid not in m.ents:
        return "unknown entity"
    sc = m.score(name, eid, type_, context)
    if sc.blocked:
        return sc.blocked
    if sc.name_differs:
        return sc.name_differs
    if sc.common and not (sc.corroborated or corroborated):
        return "common name without a second signal (shared source, neighbour or id)"
    return ""


def corroborated_pair(m, a: str, b: str) -> bool:
    """Two existing entities share a source, a neighbour or an identifier (B3's second signal)."""
    if m.sources.get(a, set()) & m.sources.get(b, set()):
        return True
    if (m.neigh.get(a, set()) - {b}) & (m.neigh.get(b, set()) - {a}):
        return True
    ea, eb = m.ents.get(a), m.ents.get(b)
    ia = set((ea.meta.get("identifiers") or []) if ea is not None else [])
    ib = set((eb.meta.get("identifiers") or []) if eb is not None else [])
    return bool(ia & ib)


# ------------------------------------------------------------------ the decision log
_CACHE: dict = {}


def name_rows(repo: Path) -> list[dict]:
    """Rows of review/decisions.jsonl about name pairs (cached until the file changes)."""
    p = review.decisions_path(repo)
    try:
        st = p.stat()
    except FileNotFoundError:
        return []
    key = (str(p), st.st_mtime_ns, st.st_size)
    if _CACHE.get("key") != key:
        rows = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if '"name:' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if str(r.get("id", "")).startswith("name:"):
                rows.append(r)
        _CACHE.clear()
        _CACHE.update(key=key, rows=rows)
    return list(_CACHE["rows"])


def ai_row(repo: Path, item: str) -> dict | None:
    hits = [r for r in name_rows(repo) if r.get("id") == item and str(r.get("by", "")).startswith("ai:")]
    return hits[-1] if hits else None


def pending(repo: Path) -> list[dict]:
    """Name pairs the AI decided that no person has decided yet (oldest first)."""
    rows = name_rows(repo)
    human = {r["id"] for r in rows if str(r.get("by", "")).startswith("human:")}
    out: dict[str, dict] = {}
    for r in rows:
        if str(r.get("by", "")).startswith("ai:") and r["id"] not in human and not r.get("acted"):
            out[r["id"]] = r
    return sorted(out.values(), key=lambda r: str(r.get("at", "")))


def record_human(repo: Path, a: str, b: str, decision: str, by: str, why: str = "", kind: str | None = None,
                 names_: tuple[str, str] | None = None, first_call: str | None = None) -> dict:
    """A person's decision on pair (a, b): merge | apart | unsure. Logged under the pair's id with the
    kind of the AI's row (so review-audit pairs them up), else `kind` or name_merge."""
    if decision not in TO_REVIEW:
        raise ValueError("decision must be merge, apart or unsure")
    item = pair_id(a, b)
    ai = ai_row(repo, item)
    k = (ai or {}).get("kind") or kind or "name_merge"
    who = by if by.startswith("human:") else f"human:{by}"
    label = (ai or {}).get("item") or (f"'{names_[0]}' vs '{names_[1]}'" if names_ else f"{a} vs {b}")
    row = review.decision_row(item, k, label, TO_REVIEW[decision], who, None, [why or decision], audit=True,
                              name_decision=decision, pair=sorted([a, b]), first_call=first_call)
    review.log_decisions(repo, [row])
    return row


def record_human_by_item(repo: Path, item: str, decision: str, by: str, why: str = "") -> dict:
    ai = ai_row(repo, item)
    if ai is None:
        raise ValueError(f"no AI decision {item} in review/decisions.jsonl (intelkb names pending lists them)")
    a, b = (ai.get("pair") or ["", ""])[:2]
    return record_human(repo, a, b, decision, by, why)


# ------------------------------------------------------------------ what the AI sees
def _entity_text(e, store, limit: int = 12) -> str:
    if e is None:
        return "(not in the knowledge base yet)"
    by_lang = names.aliases_by_lang(e)
    lines = [f"id {e.id}, type {e.type}; names: "
             + "; ".join(f"{lang}: {', '.join(ns)}" for lang, ns in sorted(by_lang.items()))]
    for f in e.live_facts()[:limit]:
        v = f.get("value")
        if isinstance(v, str) and "/" in v and store is not None and store.get(v) is not None:
            v = f"{store.get(v).name} ({v})"
        lines.append(f"- {f['property']} = {v} [{f.get('status')}]")
    return "\n".join(lines)


def pair_text(kind: str, name: str, a_entity, b_entity, store, score=None, context: str = "") -> str:
    head = {"alias": "a new name from a document may be an existing entity",
            "name_cross_script": "two names in different scripts may be one entity",
            "name_merge": "two entities in the knowledge base may be one",
            "name_split": "a person wants to split one entity in two"}.get(kind, kind)
    sig = ""
    if score is not None:
        sig = (f"weight {score.total} ({', '.join(f'{k} {v:+g}' for k, v in score.features.items())}); "
               f"different scripts: {'yes' if score.cross_script else 'no'}; common name: "
               f"{'yes' if score.common else 'no'}; second signal (shared source, neighbour or id): "
               f"{'yes' if score.corroborated else 'no'}"
               + (f"; {score.name_differs}" if score.name_differs else ""))
    body = (f"NAME A: {name}\n{_entity_text(a_entity, store) if a_entity is not None else '(a new name)'}\n\n"
            f"NAME B: {b_entity.name if b_entity is not None else '?'}\n{_entity_text(b_entity, store)}\n\n"
            f"MATCHING SIGNALS: {sig or '(none computed)'}\n" + (f"\nCONTEXT:\n{context}\n" if context else ""))
    return f"KIND: {kind} ({head})\n" + prompts.as_data("name pair", body)


def _parse(ans, by: str) -> review.Verdict:
    ans = ans if isinstance(ans, dict) else {}
    d = str(ans.get("decision", "unsure")).lower()
    d = d if d in TO_REVIEW else "unsure"
    try:
        c = max(0.0, min(1.0, float(ans.get("confidence", 0))))
    except (TypeError, ValueError):
        c = 0.0
    ev = ans.get("evidence") or []
    if isinstance(ev, str):
        ev = [ev]
    v = review.Verdict(TO_REVIEW[d], c, [str(ans.get("reason", ""))[:300]], by)
    v.subject_same_as = None
    v._evidence = [str(x)[:200] for x in ev][:8]          # type: ignore[attr-defined]
    return v


def ai_decide(llm, text: str, k: int = 1, temperature: float = 0.7) -> review.Verdict:
    """The AI's decision on one pair: k samples (2..k at `temperature`, [llm.jobs] review_sample when
    set) combined like review decisions (E2). decision approve/reject/escalate = merge/apart/unsure."""
    from .llm import BudgetExceeded, TEMPERATURE
    from .routing import for_job
    c1 = for_job(llm, "name_decision")
    sampler = review.sample_client(llm)
    by = f"ai:{getattr(llm, 'model', 'llm')}"
    vs: list[review.Verdict] = []
    k = max(1, int(k or 1))
    for i in range(k):
        u = text if i == 0 else text + f"\n\n(Independent check {i + 1} of {k}: decide afresh.)"
        tok = TEMPERATURE.set(float(temperature)) if i > 0 else None
        try:
            ans = (c1 if i == 0 else sampler).json("name_decision", prompts.NAME_DECISION_SYSTEM, u)
            v = _parse(ans, by)
        except BudgetExceeded:
            raise
        except Exception as e:                   # noqa: BLE001 - a failed call is "unsure"
            v = review.Verdict("escalate", 0.0, [f"AI decision failed: {type(e).__name__}"], by)
            v._evidence = []                     # type: ignore[attr-defined]
        finally:
            if tok is not None:
                TEMPERATURE.reset(tok)
        vs.append(v)
    out = review.combine(vs, {})
    maj = [v for v in vs if v.decision == out.decision] or vs
    out._evidence = getattr(maj[0], "_evidence", [])   # type: ignore[attr-defined]
    last = getattr(llm, "_last_model", None)
    if last:
        out.by = f"ai:{last}"
    return out


def ai_row_for(item: str, kind: str, label: str, v: review.Verdict, pair: list[str], *, shadow: bool,
               audit: bool, acted: str | None = None, extra: dict | None = None) -> dict:
    return review.decision_row(item, kind, label, v.decision, v.by, v.confidence, v.reasons, audit=audit,
                               shadow=shadow, verdict=v, name_decision=FROM_REVIEW.get(v.decision, "unsure"),
                               evidence=getattr(v, "_evidence", []) or None, pair=sorted(pair), acted=acted,
                               **(extra or {}))


# ------------------------------------------------------------------ earned: which kinds left shadow
def earned_path(kb) -> Path:
    return review._state_dir(kb) / "names_earned.json"


def earned(kb) -> dict:
    return (review._read_json(earned_path(kb), {}) or {}).get("kinds", {})


def may_merge(kb, kind: str) -> bool:
    """The AI may merge pairs of this kind now: ai_merge = earned and the kind's audit passed."""
    return mode(kb.s, kind) == "earned" and kind in earned(kb)


def update_earned(kb, path: Path | None = None) -> dict:
    """E3 for name pairs. A kind is earned when its shadow data passes the leave-shadow rule ([eval]
    leave_shadow_*: agreement in each period, enough decisions, false merges' upper bound) and the
    weighted error (wrong merges count [names] wrong_merge_weight times) is at most [names]
    earn_max_weighted_error. An earned kind whose recent audits fail goes back to shadow (fallback)."""
    from . import evaluate
    s = kb.s
    a = evaluate.review_audit(kb, path)
    rule = evaluate.leave_shadow_rule(s)
    st = review._read_json(earned_path(kb), {}) or {}
    kinds, fb = dict(st.get("kinds", {})), dict(st.get("fallback", {}))
    max_w = float(s.get("names.earn_max_weighted_error", 0.05))
    today = dt.date.today().isoformat()
    for kind in NAME_KINDS:
        k = (a.get("kinds") or {}).get(kind)
        if not k:
            continue
        if kind in kinds:
            ra = k.get("recent_audits") or {}
            n, ac1, far = ra.get("pairs") or 0, ra.get("ac1"), ra.get("false_approve_rate") or 0
            if n >= int(s.get("review.fallback_min_audits", 20)) and (
                    (ac1 is not None and ac1 < rule["min_agreement"]) or far > rule["max_false_approve"]):
                kinds.pop(kind)
                fb[kind] = {"since": today, "why": f"audits: AC1 {ac1}, wrong merges {far:.1%} over {n}"}
            continue
        ls = k.get("leave_shadow") or {}
        werr = (k.get("names") or {}).get("weighted_error")
        if ls.get("ok") and werr is not None and werr <= max_w:
            kinds[kind] = {"since": today, "why": f"leave-shadow rule passed; weighted error {werr:.3f}"}
            fb.pop(kind, None)
    out = {"kinds": kinds, "fallback": fb, "updated": today}
    review._write_json(earned_path(kb), out)
    return out


# ------------------------------------------------------------------ alias pairs while planning facts
def review_alias_pairs(kb, store, c: dict, p, llm, k: int, temp: float, budget_left: int) -> dict:
    """For each name of candidate c that may be an existing entity (plan p, kind alias), the AI
    decides merge / apart / unsure (unless [names] ai_merge = never). Logs one row per pair (once per
    pair: an earlier decision is reused). With ai_merge = earned, a kind that earned trust and a
    confident "merge" that passes the hard blocks and is not in the audit sample sets
    c["name_merges"]; facts.promote then merges, recorded and undoable.
    Returns {"calls": n, "merged": [...], "notes": [...]}; sets c["_name_ai"] for the merge request."""
    s = kb.s
    out = {"calls": 0, "merged": [], "notes": []}
    m = store.matcher()
    rate = float(s.get("review.audit_rate", 0.1))
    sides = [("subject", c.get("subject"), c.get("subject_type"), p.subject_id, list(p.subject_ambiguous))]
    if p.object_ambiguous:
        sides.append(("object", c.get("object"), c.get("object_type"), p.value, list(p.object_ambiguous)))
    rows: list[dict] = []
    ai_info: dict = dict(c.get("_name_ai") or {})
    for side, name, type_, new_id, amb in sides:
        if not amb or not name:
            continue
        approve: list[tuple[str, str, review.Verdict, str]] = []
        for eid in amb:
            e = store.get(eid)
            if e is None or eid == new_id:
                continue
            sc = m.score(name, eid, type_) if eid in m.ents else None
            kind = "name_cross_script" if (sc is not None and sc.cross_script) else kind_for(name, e.name, "alias")
            md = mode(s, kind)
            if md == "never":
                continue
            item = pair_id(new_id, eid)
            label = f"'{name}' vs '{e.name}' ({e.type}) [{c.get('cite', '')}]"
            old = ai_row(kb.repo_path, item)
            if old is not None:
                v = review.Verdict(old.get("decision", "escalate"), float(old.get("confidence") or 0),
                                   list(old.get("reasons") or []), old.get("by", "ai:?"), score=old.get("score"))
            else:
                if out["calls"] >= budget_left:
                    out["notes"].append(f"name pair {item}: AI budget for today reached, no AI decision")
                    continue
                ctx = (f"The new name appears in source {c.get('source_title') or ''} [{c.get('cite')}], quote: "
                       f"\"{str(c.get('quote', ''))[:300]}\" (claim: {c.get('subject')} {c.get('property')} "
                       f"{c.get('object')})")
                v = ai_decide(llm, pair_text(kind, name, None, e, store, sc, ctx), k, temp)
                out["calls"] += 1
            info = {"item": item, "kind": kind, "decision": FROM_REVIEW.get(v.decision, "unsure"),
                    "reason": "; ".join(v.reasons)[:200]}
            ai_info.setdefault(side, {})[eid] = info
            sc_val = v.score if v.score is not None else v.confidence
            can = md == "earned" and kind in earned(kb)
            if old is None:
                audit_sample = can and review.audited(item, rate)
                if can and v.decision == "approve" and not audit_sample:
                    approve.append((eid, kind, v, item))      # decided below (one target per side)
                    info["_row"] = (item, kind, label, v, [new_id, eid])
                else:
                    rows.append(ai_row_for(item, kind, label, v, [new_id, eid], shadow=not can, audit=True,
                                           extra={"audit_reason": "random audit sample"} if audit_sample else None))
        # earned: merge only when exactly one existing entity is approved, above the threshold, unblocked
        for eid, kind, v, item in approve:
            info = ai_info[side][eid]
            r_item, r_kind, r_label, r_v, r_pair = info.pop("_row")
            t, _src = review.threshold(kb, kind)
            sc_val = v.score if v.score is not None else v.confidence
            block = hard_block(m, name, eid, type_, {"source": str(c.get("cite") or "").split("@", 1)[0]})
            if len(approve) == 1 and sc_val >= t and not block:
                c.setdefault("name_merges", []).append({
                    "side": side, "keep": eid, "new_id": new_id, "name": name, "type": type_, "item": item,
                    "kind": kind, "by": v.by, "score": sc_val, "why": "; ".join(v.reasons)[:200]})
                rows.append(ai_row_for(r_item, r_kind, r_label, r_v, r_pair, shadow=False, audit=False, acted="merged"))
                out["merged"].append(f"AI merged '{name}' into {eid} ({kind}, score {sc_val:.2f}; earned)")
            else:
                why = block or (f"score {sc_val:.2f} below {t:.2f}" if sc_val < t else "more than one possible entity")
                rows.append(ai_row_for(r_item, r_kind, r_label, r_v, r_pair, shadow=True, audit=True,
                                       extra={"not_merged": why}))
    if rows:
        review.log_decisions(kb.repo_path, rows)
    if ai_info:
        always = str(s.get("review.show_ai_verdict", "after_first_call")) == "always"
        for side_info in ai_info.values():
            for info in side_info.values():
                info["show"] = always
        c["_name_ai"] = ai_info
    return out


# ------------------------------------------------------------------ duplicates (two existing entities)
def shadow_duplicates(kb, limit: int | None = None, llm=None) -> dict:
    """AI decisions on possible duplicate entities (names.possible_duplicates) not decided yet. With
    ai_merge = earned and an earned kind, confident merges that pass the hard blocks and are not in
    the audit sample are applied on the KB's store (recorded, undoable); the caller commits."""
    s = kb.s
    limit = int(s.get("names.ai_duplicates_per_night", 20) if limit is None else limit)
    out = {"decided": 0, "merged": [], "skipped": 0}
    if limit <= 0:
        return out
    llm = llm or kb.shared.llm
    store = kb.store
    k = max(1, int(s.get("review.self_consistency_k", 3)))
    temp = float(s.get("review.sample_temperature", 0.7))
    rate = float(s.get("review.audit_rate", 0.1))
    budget = review._budget_left(kb)
    rows: list[dict] = []
    used = 0
    from .llm import BudgetExceeded
    try:
        for d in names.possible_duplicates(store):
            if out["decided"] >= limit or used >= budget:
                break
            a, b = d["a"], d["b"]
            ea, eb = store.get(a), store.get(b)
            if ea is None or eb is None or ea.meta.get("merged_into") or eb.meta.get("merged_into"):
                continue
            item = pair_id(a, b)
            if ai_row(kb.repo_path, item) is not None:
                out["skipped"] += 1
                continue
            kind = "name_cross_script" if d.get("cross_script") else kind_for(ea.name, eb.name, "name_merge")
            md = mode(s, kind)
            if md == "never":
                continue
            m = store.matcher()
            sc = m.score(d["a_name"], b, ea.type)
            v = ai_decide(llm, pair_text(kind, d["a_name"], ea, eb, store, sc), k, temp)
            used += 1
            out["decided"] += 1
            label = f"'{d['a_name']}' vs '{eb.name}' ({ea.type})"
            can = md == "earned" and kind in earned(kb)
            sc_val = v.score if v.score is not None else v.confidence
            t, _src = review.threshold(kb, kind)
            if can and v.decision == "approve" and not review.audited(item, rate) and sc_val >= t \
                    and not hard_block(m, d["a_name"], b, ea.type, corroborated=corroborated_pair(m, a, b)) \
                    and not hard_block(m, eb.name, a, eb.type, corroborated=corroborated_pair(m, a, b)):
                keep, drop = (a, b) if len(ea.facts) >= len(eb.facts) else (b, a)
                try:
                    mrow = names.merge_entities(store, keep, drop, v.by, "; ".join(v.reasons)[:200],
                                                {"ai_merge": True, "earned": True, "item": item, "kind": kind,
                                                 "score": sc_val, "evidence": getattr(v, "_evidence", [])})
                    rows.append(ai_row_for(item, kind, label, v, [a, b], shadow=False, audit=False, acted="merged",
                                           extra={"merge_id": mrow["id"]}))
                    out["merged"].append(f"AI merged {drop} into {keep} ({kind}, score {sc_val:.2f}; "
                                         f"undo: intelkb names unmerge {mrow['id']})")
                    continue
                except ValueError as e:              # never-merge list or types: a person decides
                    v.reasons = v.reasons + [f"not merged: {e}"]
            rows.append(ai_row_for(item, kind, label, v, [a, b], shadow=not can, audit=True))
    except BudgetExceeded:
        pass
    finally:
        if used:
            review._spend(kb, used)
        review.log_decisions(kb.repo_path, rows)
    return out


def shadow_split(kb, eid: str, new_name: str, new_id: str, fact_ids: list[str], llm=None) -> dict | None:
    """Kind name_split: before a person's split is recorded, the AI decides (without seeing the
    person's call) whether the facts being moved belong to the same entity. None when switched off."""
    s = kb.s
    if mode(s, "name_split") == "never":
        return None
    store = kb.store
    e = store.get(eid)
    if e is None:
        return None
    moved = [f for f in e.facts if f["id"] in set(fact_ids)]
    ctx = "Facts the person would move to the new entity:\n" + "\n".join(
        f"- {f['property']} = {f.get('value')}" for f in moved[:15])
    v = ai_decide(llm or kb.shared.llm, pair_text("name_split", new_name, None, e, store, None, ctx),
                  max(1, int(s.get("review.self_consistency_k", 3))), float(s.get("review.sample_temperature", 0.7)))
    row = ai_row_for(pair_id(eid, new_id), "name_split", f"split '{new_name}' out of {e.name} ({eid})", v,
                     [eid, new_id], shadow=True, audit=True)
    review.log_decisions(kb.repo_path, [row])
    return row


# ------------------------------------------------------------------ reports
def audit(kb, path: Path | None = None) -> dict:
    """Agreement of the AI with people on name pairs, per kind (from review-audit), with wrong merges
    (AI merge, person kept apart) weighted [names] wrong_merge_weight times."""
    from . import evaluate
    a = evaluate.review_audit(kb, path)
    out = {"kinds": {}, "earned": earned(kb), "modes": {k: mode(kb.s, k) for k in NAME_KINDS},
           "wrong_merge_weight": wrong_merge_weight(kb.s)}
    for kind in NAME_KINDS:
        k = (a.get("kinds") or {}).get(kind)
        if k:
            out["kinds"][kind] = {"pairs": k["audited_pairs"], "agreement": k["agreement"], "ac1": k["ac1"],
                                  **(k.get("names") or {}), "recommendation": k.get("recommendation")}
    out["pending"] = len(pending(kb.repo_path))
    return out


def eval_pairs_ai(rows: list[dict], llm, k: int = 1, weight: float = 5.0) -> dict:
    """`intelkb names eval pairs.csv --ai`: the AI decides each labelled pair (names only, no KB
    context); per kind (alias / name_cross_script): agreement, wrong merges (AI merge, truth apart),
    missed merges, unsure, weighted error."""
    from .entities import Entity
    per: dict[str, dict] = {}
    for r in rows:
        truth = str(r.get("same", "")).strip().lower() in ("1", "true", "yes", "y")
        a, b, t = r["name_a"], r["name_b"], r.get("type") or "Thing"
        m = names.Matcher([Entity("x/b", t, b)])
        sc = m.score(a, "x/b", t)
        kind = "name_cross_script" if sc.cross_script else "alias"
        v = ai_decide(llm, pair_text(kind, a, None, Entity("x/b", t, b), None, sc), k)
        d = FROM_REVIEW.get(v.decision, "unsure")
        st = per.setdefault(kind, {"pairs": 0, "agree": 0, "wrong_merges": 0, "missed_merges": 0, "unsure": 0,
                                   "wrong_merge_examples": []})
        st["pairs"] += 1
        if d == "unsure":
            st["unsure"] += 1
        elif (d == "merge") == truth:
            st["agree"] += 1
        elif d == "merge":
            st["wrong_merges"] += 1
            st["wrong_merge_examples"].append((a, b))
        else:
            st["missed_merges"] += 1
    for st in per.values():
        decided = st["pairs"] - st["unsure"]
        st["agreement"] = round(st["agree"] / decided, 3) if decided else None
        st["weighted_error"] = round((weight * st["wrong_merges"] + st["missed_merges"]) / st["pairs"], 3) \
            if st["pairs"] else None
        st["wrong_merge_examples"] = st["wrong_merge_examples"][:10]
    return {"kinds": per, "wrong_merge_weight": weight}


def name_stats(pairs: list[dict], weight: float) -> dict:
    """review-audit extras for a name kind: wrong merges (the AI would have merged a pair the person
    kept apart), missed merges, and the weighted error."""
    n = len(pairs)
    wrong = sum(p["ai"] == "approve" and p["human"] == "reject" for p in pairs)
    missed = sum(p["ai"] == "reject" and p["human"] == "approve" for p in pairs)
    apart = sum(p["human"] == "reject" for p in pairs)
    return {"wrong_merges": wrong, "missed_merges": missed, "kept_apart_by_people": apart,
            "wrong_merge_share_of_kept_apart": round(wrong / apart, 3) if apart else None,
            "weighted_error": round((weight * wrong + missed) / n, 3) if n else None,
            "wrong_merge_weight": weight}


def digest_lines(kb, merged_now: list[str] | None = None) -> list[str]:
    """Morning digest: AI name merges (always flagged), pairs waiting for a person, earned kinds."""
    L: list[str] = []
    since = (dt.datetime.now() - dt.timedelta(days=1)).isoformat(timespec="seconds")
    recent = [r for r in names.read_merges(kb.repo_path) if r.get("kind") == "merge" and str(r.get("at", "")) >= since
              and (r.get("evidence") or {}).get("ai_merge")]
    now = list(merged_now or [])

    def listed(r):                       # already in tonight's list (same merge id or same name)
        return any(r["id"] in x or any(f"'{a}' into {r['keep']}" in x for a in r.get("aliases_added") or [])
                   for x in now)
    items = now + [f"{r['drop']} into {r['keep']} by {r.get('by')} (undo: intelkb names unmerge {r['id']})"
                   for r in recent if not listed(r)]
    ern = earned(kb)
    pend = pending(kb.repo_path)
    if not (items or ern or pend):
        return L
    L += ["", "## Names: AI decisions", ""]
    if items:
        L += ["AI merges (earned; check them, undo with `intelkb names unmerge <id>`):"] + \
             [f"- {x}" for x in list(dict.fromkeys(items))[:30]]
    L.append(f"- Name pairs the AI decided that wait for a person: {len(pend)} (`intelkb names pending`)")
    if ern:
        L.append("- Kinds where the AI may merge (earned): " + ", ".join(sorted(ern)))
    return L


def nightly(kb, log=None) -> dict:
    """Nightly: update which name kinds earned trust, then AI decisions on possible duplicates.
    Commits AI merges on main (recorded in entities/_merges.jsonl)."""
    out = {"earned": update_earned(kb).get("kinds", {})}
    if all(mode(kb.s, k) == "never" for k in NAME_KINDS):
        return out
    res = shadow_duplicates(kb)
    out.update(res)
    if res.get("merged"):
        kb.reload()
        if kb.git.commit_all(f"Names: {len(res['merged'])} AI merges (earned)"):
            kb.git.push_main()
    return out
