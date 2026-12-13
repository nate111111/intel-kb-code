"""verify_answer: check every claim in a draft answer and build the evidence table.

Answer conventions (agents are told these in the MCP server instructions):
- End each factual sentence with the ids that support it: [f-1a2b3c4d] for facts,
  [doc-…@v3#p12.s4] for a source passage.
- Quote verbatim text in double quotes followed by its citation key:
  "The gateway is owned by Finance IT." [doc-…@v3#p3.s2]
"""
from __future__ import annotations

import re

FACT_RE = re.compile(r"\[(f-[0-9a-f]{8})\]")
CITE_RE = re.compile(r"\[(doc-[0-9a-f]+@v\d+#[\w.\-]+)\]")
QUOTE_RE = re.compile(r"[\"\u201c]([^\"\u201d]{8,600})[\"\u201d]\s*\[(doc-[0-9a-f]+@v\d+#[\w.\-]+)\]")
SENT_RE = re.compile(r"(?<=[.!?\]])\s+(?=[A-Z0-9\"\u201c(\u0590-\u05FF\u0600-\u06FF])")   # + Hebrew, Arabic
PAGE_RE = re.compile(r"\[page:([\w/\-.]+)\]")     # one of our own pages: [page:wiki/payments]


def verify_answer(kb, answer: str) -> dict:
    store, citer = kb.store, kb.citer
    problems, rows, bad = [], [], set()
    for m in QUOTE_RE.finditer(answer):
        r = citer.verify(m.group(1), m.group(2))
        if not r.ok:
            bad.add((m.group(1), m.group(2)))
            problems.append({"quote": m.group(1)[:120], "cite": m.group(2), "problem": r.reason,
                             "suggestions": r.suggestions})
    # citation level ([answers] citation_level, citations.py): claim (default) | sentence | paragraph
    from .citations import is_claim, level
    lvl = level(kb.s.get("answers.citation_level", "claim") if getattr(kb, "s", None) is not None else "claim")
    names = phrases = ()
    if lvl != "sentence":
        names = [n for e in store.all() for n in (e.name, *e.aliases)]
        try:
            phrases = [str(p).replace("_", " ") for p in kb.ontology.props]
        except Exception:
            phrases = ()
    paras = [p for p in re.split(r"\n\s*\n", answer.strip()) if p.strip()]
    cited_para = {i: bool(FACT_RE.search(p) or CITE_RE.search(p)) for i, p in enumerate(paras)}
    sentences = [(i, s.strip()) for i, p in enumerate(paras) for s in SENT_RE.split(p.strip()) if s.strip()]
    uncited = []
    for pi, s in sentences:
        fids, cites = FACT_RE.findall(s), CITE_RE.findall(s)
        for pid in PAGE_RE.findall(s):               # our own pages count as citations if they exist
            if not _page_exists(kb, pid):
                problems.append({"claim": s[:120], "page": pid, "problem": "unknown page (see list_pages / topic_tree)"})
        if not fids and not cites and not PAGE_RE.search(s):
            if len(s.split()) >= 3 and not s.lower().startswith(("sources", "evidence", "note", "|")):
                if lvl == "sentence" or (lvl == "claim" and is_claim(s, names, phrases)) \
                        or (lvl == "paragraph" and not cited_para[pi] and is_claim(s, names, phrases)):
                    uncited.append(s[:160])
            continue
        claim = re.sub(r"\s+([.,;:])", r"\1", CITE_RE.sub("", FACT_RE.sub("", s))).strip()
        for fid in fids:
            hit = store.find_fact(fid)
            if not hit:
                problems.append({"claim": claim[:120], "fact": fid, "problem": "unknown fact id"}); continue
            _ent, f = hit
            ev = (f.get("evidence") or [{}])[0]
            d = _desc(citer, ev.get("cite"))
            rows.append({"claim": claim, "evidence": ev.get("quote", ""), "source": d, "status": f["status"],
                         "ref": fid})
            if f["status"] in ("disputed", "needs_recheck", "retired", "superseded"):
                extra = f" (replaced by {f.get('superseded_by')})" if f["status"] == "superseded" else ""
                problems.append({"claim": claim[:120], "fact": fid, "problem": f"fact status is {f['status']}{extra}"})
        for key in cites:
            d = _desc(citer, key)
            if d.get("error"):
                problems.append({"claim": claim[:120], "cite": key, "problem": d["error"]}); continue
            status = "model description (unverified)" if d.get("kind") == "vision" else "source passage (unverified)"
            if d.get("outdated"):
                status += ", newer version exists"
            q = next((m.group(1) for m in QUOTE_RE.finditer(s) if m.group(2) == key), "")
            if q and (q, key) in bad:
                status = "QUOTE NOT FOUND in source"
            rows.append({"claim": claim, "evidence": q or d.get("text", "")[:200], "source": d, "status": status,
                         "ref": key})
    table = ["| Claim | Evidence (exact quote) | Source and location | Status |", "| --- | --- | --- | --- |"]
    for r in rows:
        d = r["source"]
        loc = f"{d.get('title')} (v{d.get('version')}), {d.get('label')}" if not d.get("error") else r["ref"]
        if d.get("link"):
            loc = f"[{loc}]({d['link']})"
        table.append(f"| {_cell(r['claim'])} | {_cell(r['evidence'])} | {_cell(loc)} | {r['status']} |")
    out = {"ok": not problems and not uncited, "problems": problems, "uncited_sentences": uncited,
           "evidence_table": "\n".join(table), "claims_checked": len(rows)}
    # the answer with numbered notes per [citations] (notes.py): quote, source id, details, link
    try:
        from . import language, notes
        lang = language.detect(answer)
        text, warn = notes.render(answer, store, citer, getattr(citer, "reg", None),
                                  lang if lang in ("he", "en") else None, getattr(kb, "repo_path", None))
        out["answer_with_notes"] = text
        if warn:
            out["note_warnings"] = warn
    except Exception as e:                         # noqa: BLE001  never fail the check over notes
        out["note_warnings"] = [f"notes not rendered: {type(e).__name__}: {e}"]
    return out


def _page_exists(kb, pid: str) -> bool:
    pid = pid.strip("/").removesuffix(".md")
    if ".." in pid.split("/"):
        return False
    repo = getattr(kb, "repo_path", None)
    if repo is None:
        return False
    p = repo / (pid if pid.startswith("findings/") else f"wiki/{pid}")
    return p.with_name(p.name + ".md").exists()


def _desc(citer, key: str | None) -> dict:
    if not key:
        return {"error": "no citation"}
    try:
        return citer.describe(key)
    except Exception as e:
        return {"error": str(e)}


def _cell(t: str) -> str:
    return str(t).replace("|", "\\|").replace("\n", " ")[:300]
