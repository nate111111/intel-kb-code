"""Review screen (E5): a short, guarded review session in the terminal (`intelkb review-session`).

Built against automation bias (people drifting toward the AI's answer):
  - evidence first: the claim, the exact quote and the passage around it; the AI's verdict is
    hidden until the reviewer has made their own call, then shown, and the reviewer may change it
    (both calls are logged, so the audit sees how often people switch to the AI's answer);
  - short batches with a hard stop ([review_screen] batch_size items or minutes, whichever first);
  - a batch is mostly risky items (AI reject/escalate, low or borderline score, flags, new sources,
    disputes, supersessions, aliases) plus a random audit share; no planted errors (Nate's own
    review batches never contain test items);
  - counter-evidence (other values the KB holds for the same subject and property) on a sample;
  - a reject needs a reason code;
  - a sample of items is double-reviewed: a second, different person decides it independently.

Decisions go to review/decisions.jsonl (by "human:<name>", with first_call, reason_code, seconds).
Rejected items are taken out of their open merge request branch (the branch is rebuilt without
them); approved items stay in the merge request, which a person still merges.
"""
from __future__ import annotations

import datetime as dt
import random
import time
import uuid

from . import review

DEFAULT_REASONS = ["not_in_quote", "wrong_value", "wrong_entity", "outdated", "duplicate", "unreliable_source",
                   "out_of_scope", "other"]


def conf(s) -> dict:
    return {"batch_size": int(s.get("review_screen.batch_size", 12)),
            "minutes": float(s.get("review_screen.minutes", 15)),
            "risky_share": float(s.get("review_screen.risky_share", 0.7)),
            "counter_evidence_rate": float(s.get("review_screen.counter_evidence_rate", 0.3)),
            "double_review_rate": float(s.get("review_screen.double_review_rate", 0.05)),
            "reason_codes": list(s.get("review_screen.reason_codes") or DEFAULT_REASONS)}


def pending(kb) -> dict:
    return review._read_json(review.pending_path(kb), {}) or {}


def risky(kb, it: dict) -> list[str]:
    """Why an item is risky (empty = routine)."""
    out = []
    ai = it.get("ai") or {}
    if ai and ai.get("decision") != "approve":
        out.append(f"AI {ai.get('decision')}")
    sc = ai.get("score", ai.get("confidence")) if ai else None
    if isinstance(sc, (int, float)):
        t, _ = review.threshold(kb, it.get("kind", "new_fact"))
        if sc < t + float(kb.s.get("review.audit_borderline_margin", 0.1)):
            out.append(f"score {sc:.2f}")
    if ai and len(set(ai.get("samples") or [])) > 1:
        out.append("AI samples disagree")
    if it.get("kind") in ("dispute", "supersede", "alias", "retire"):
        out.append(it["kind"])
    why = str(it.get("why") or "").lower()
    for word in ("safety", "claim checker", "verify pass", "first fact from this source", "second reviewer"):
        if word in why:
            out.append(word)
    c = it.get("cand") or {}
    if c.get("meaning_flag") or c.get("verify") == "partial":
        out.append("extraction doubts")
    return out


def needs_double(fid: str, rate: float) -> bool:
    return review.audited("double:" + fid, rate)


def _open_for(it: dict, reviewer: str) -> bool:
    sc = it.get("screen") or {}
    if reviewer in sc or it.get("settled"):
        return False
    return not sc or bool(it.get("double"))       # untouched, or a double-review item for a second person


def pick_batch(kb, reviewer: str, n: int | None = None, seed: str | None = None) -> list[tuple[str, dict]]:
    """Mostly risky items (most used by agents first), the rest a random audit of routine items."""
    c = conf(kb.s)
    n = int(n or c["batch_size"])
    items = [(fid, it) for fid, it in pending(kb).items() if _open_for(it, reviewer)]
    if not items:
        return []
    try:
        from . import usage as usage_mod
        use = usage_mod.load(kb)
    except Exception:                                  # noqa: BLE001
        use = {}
    hot = [x for x in items if risky(kb, x[1])]
    calm = [x for x in items if x not in hot]
    hot.sort(key=lambda x: (-use.get(x[0], 0), x[1].get("since", ""), x[0]))
    rnd = random.Random(seed or f"{dt.date.today().isoformat()}:{reviewer}")
    rnd.shuffle(calm)
    n_hot = min(len(hot), round(n * c["risky_share"]))
    n_calm = min(len(calm), n - n_hot)
    n_hot = min(len(hot), n - n_calm)              # fill up with risky items when routine ones run out
    batch = hot[:n_hot] + calm[:n_calm]
    rnd.shuffle(batch)                              # risky and audit items are not told apart
    return batch


def evidence(kb, fid: str, it: dict) -> dict:
    """What the reviewer sees first: the claim, quote, source and the passage around the quote."""
    c = it.get("cand") or {}
    out = {"fact_id": fid, "kind": it.get("kind"), "item": it.get("item"),
           "claim": f"{c.get('subject', '?')} {str(c.get('property', '?')).replace('_', ' ')} {c.get('object', '?')}",
           "quote": c.get("quote"), "cite": c.get("cite"), "source": c.get("source_title"),
           "as_of": c.get("as_of"), "passage": None}
    cite = c.get("cite")
    if cite:
        try:
            d = kb.citer.describe(cite)
            out["source"] = f"{d.get('title')} (v{d.get('version')}), {d.get('label')}"
            snap = kb.citer.snap(cite.split("@")[0], d["version"])
            seg = next((g for g in snap.segments if cite.endswith("#" + g.anchor)), None)
            if seg is not None:
                out["passage"] = seg.text[:1500]
        except Exception:                              # noqa: BLE001
            pass
    return out


def counter_evidence(kb, fid: str, it: dict) -> list[str]:
    """Other values the approved KB holds for the same subject and property (and their sources)."""
    c = it.get("cand") or {}
    sid = it.get("subject_id")
    e = kb.store.get(sid) if sid else None
    if e is None:
        return []
    out = []
    for f in e.live_facts():
        if f.get("property") == c.get("property") and f.get("id") != fid:
            q = ((f.get("evidence") or [{}])[0]).get("quote", "")
            out.append(f"{f['id']} {f['property']} = {f.get('value')} [{f.get('status')}] \"{q[:160]}\"")
    return out[:5]


def record(kb, fid: str, it: dict, reviewer: str, first: str, final: str, reason: str | None,
           seconds: float, session: str) -> dict:
    """Log one decision and update the queue. Returns the decision-log row."""
    c = conf(kb.s)
    double = bool(it.get("double")) or needs_double(fid, c["double_review_rate"])
    reasons = [f"reason: {reason}"] if reason else ["approved in the review screen"]
    row = review.decision_row(fid, it.get("kind", "new_fact"), it.get("item", fid), final, f"human:{reviewer}",
                              None, reasons, bool(it.get("audit")), first_call=first, reason_code=reason,
                              seconds=round(seconds, 1), session=session, via="review-session",
                              ai_shown_after_first_call=True, double_review=double or None)
    review.log_decisions(kb.repo_path, [row])

    def upd(d):
        cur = d.get(fid)
        if cur is None:
            return d
        sc = dict(cur.get("screen") or {})
        sc[reviewer] = final
        cur["screen"] = sc
        cur["double"] = double
        if not double or len(sc) >= 2:
            if len(set(sc.values())) > 1:
                cur["people_disagree"] = True       # stays for the merge request; the audit counts it
                cur["settled"] = True
            else:
                d.pop(fid)                           # decided: no second log row when the MR is merged
                return d
        d[fid] = cur
        return d
    review.update_json(review.pending_path(kb), upd, {})
    return row


def apply_rejections(kb, fids: list[str], log=None) -> dict:
    """Take rejected facts out of their open proposal branches (rebuilt without them)."""
    from . import proposals
    res = {"rebuilt": [], "redundant": [], "stale_base": [], "errors": [], "merged": [], "closed": [],
           "human_edited": [], "requeued": []}
    want = set(fids)
    if not want:
        return res
    g = kb.git
    for rec in proposals.load_records(kb):
        drop = {cid for ch in rec.get("changes", []) if ch.get("fact_id") in want for cid in ch.get("candidate_ids", [])}
        if not drop or not rec.get("candidates"):
            continue
        rec["candidates"] = [c for c in rec["candidates"] if c["id"] not in drop]
        rec["changes"] = [ch for ch in rec.get("changes", []) if ch.get("fact_id") not in want]
        try:
            if not rec["candidates"]:
                proposals._drop(kb, g, rec, res, log, "every item was rejected in the review screen")
            else:
                proposals._reapply(kb, g, g.rev(g.main), rec, res, log)
        except Exception as e:                         # noqa: BLE001
            res["errors"].append(f"{rec.get('branch')}: {type(e).__name__}: {e}"[:300])
    return res


def _ask(prompt: str, allowed: list[str], ask) -> str:
    while True:
        a = (ask(prompt) or "").strip().lower()
        if a in allowed:
            return a


def run_session(kb, reviewer: str, n: int | None = None, minutes: float | None = None,
                ask=input, say=print, clock=time.monotonic) -> dict:
    """The interactive loop. ask/say/clock are replaceable for tests."""
    c = conf(kb.s)
    limit = 60 * float(minutes if minutes is not None else c["minutes"])
    batch = pick_batch(kb, reviewer, n)
    session = f"{dt.date.today().isoformat()}-{uuid.uuid4().hex[:6]}"
    out = {"session": session, "reviewer": reviewer, "shown": 0, "decided": 0, "approved": [], "rejected": [],
           "skipped": 0, "changed_after_ai": 0, "stopped": None}
    if not batch:
        say("Nothing waits for you. (Items you already decided are not shown again.)")
        return out
    codes = c["reason_codes"]
    say(f"Review session {session}: {len(batch)} items, at most {limit / 60:g} minutes. "
        "Decide from the evidence; the AI's verdict is shown after your call.")
    t0 = clock()
    for i, (fid, it) in enumerate(batch, 1):
        if clock() - t0 >= limit:
            out["stopped"] = "time limit"
            say(f"Time is up ({limit / 60:g} minutes). Take a break; the rest waits for the next session.")
            break
        ev = evidence(kb, fid, it)
        out["shown"] += 1
        say(f"\n[{i}/{len(batch)}] {ev['kind']}: {ev['claim']}")
        say(f"  Quote: \"{ev['quote']}\"")
        say(f"  Source: {ev['source']} [{ev['cite']}]" + (f", as of {ev['as_of']}" if ev.get("as_of") else ""))
        if ev.get("passage"):
            say(f"  Passage: {ev['passage']}")
        if review.audited("counter:" + fid, c["counter_evidence_rate"]):
            ce = counter_evidence(kb, fid, it)
            say("  The KB also holds: " + ("; ".join(ce) if ce else "nothing else on this subject and property"))
        start = clock()
        first = _ask("  Your call - (a)pprove, (r)eject, (s)kip, (q)uit: ", ["a", "r", "s", "q"], ask)
        if first == "q":
            out["stopped"] = "reviewer quit"
            break
        if first == "s":
            out["skipped"] += 1
            continue
        first_v = "approve" if first == "a" else "reject"
        ai = it.get("ai") or {}
        if ai:
            say(f"  AI said: {ai.get('decision')} {ai.get('confidence')}"
                + (f", score {ai['score']}" if ai.get("score") is not None else "")
                + " - " + "; ".join(ai.get("reasons") or [])[:300])
            keep = _ask(f"  Keep your call ({first_v})? (y/n): ", ["y", "n"], ask)
        else:
            keep = "y"
        final = first_v if keep == "y" else ("reject" if first_v == "approve" else "approve")
        if final != first_v:
            out["changed_after_ai"] += 1
        reason = None
        if final == "reject":
            menu = ", ".join(f"{k + 1}={code}" for k, code in enumerate(codes))
            pick = _ask(f"  Reason ({menu}): ", [str(k + 1) for k in range(len(codes))], ask)
            reason = codes[int(pick) - 1]
        record(kb, fid, it, reviewer, first_v, final, reason, clock() - start, session)
        out["decided"] += 1
        (out["approved"] if final == "approve" else out["rejected"]).append(fid)
    else:
        out["stopped"] = "batch done"
    final_rej = [f for f in out["rejected"] if f not in pending(kb)]   # settled (not waiting for a 2nd person)
    if final_rej:
        res = apply_rejections(kb, final_rej)
        out["branches"] = {k: v for k, v in res.items() if v}
    say(f"\nDone: {out['decided']} decided ({len(out['approved'])} approved, {len(out['rejected'])} rejected), "
        f"{out['skipped']} skipped. Rejected items were taken out of their merge requests; "
        "merge the facts merge request to approve the rest.")
    return out


__all__ = ["run_session", "pick_batch", "evidence", "counter_evidence", "record", "apply_rejections",
           "risky", "conf"]
