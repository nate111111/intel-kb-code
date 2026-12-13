"""Agent evaluation (research G5): how well research agents use the KB, from their answers and runs.

The agents run outside the KB (T3 agents, Claude Code, any model tier). Record each run, then:

    intelkb agent-eval eval/agent-questions.yaml runs.jsonl [--label tools-new]

Questions: the `intelkb eval` format (q, answerable, reference_answer) plus
    required   fact ids, citation keys or exact text the answer must contain
    outdated   old values the answer must not state as current (history words like "until" are fine)

Runs (JSONL, one line per question and trial; repeat each question with a clean agent):
    {"question_id": "q1", "trial": 1, "agent_model": "glm-5.3-flash", "answer": "...",
     "tool_calls": [{"name": "search", "ok": true, "ms": 120, "chars": 4000}, ...],
     "tokens": {"input": 12000, "output": 900}, "seconds": 41}
  or {"question_id": "q1", "trial": 1, "transcript": "path/to/claude-code-stream.jsonl"}
  (Claude Code `--output-format stream-json`: answer, tool calls, errors, tokens and time are read
  from it; a relative path is read next to the runs file).

Graded by code: verify_answer passes, citation precision, required items covered, "not in KB" for
unanswerable questions (and no false refusals), no outdated values, calls, tokens, time, tool
errors and calls to tools that do not exist (wrong-tool rate). Per question over k trials:
pass@k (any trial passed) and pass^k (every trial passed). Grouped by agent_model, so model tiers
can be compared on the same questions.

Optional judge ([agent_eval] judge, off by default): "llm" grades each answer against
reference_answer with the model in judge_model / judge_base_url (empty = [llm]); "external" writes
judge_tasks.jsonl for an outside judge (e.g. a Claude-led agent with GLM) and reads judge_grades.jsonl
({"question_id", "trial", "score" 0-2, "reason"}) back on the next run.
"""
from __future__ import annotations

import copy
import datetime as _dt
import json
import re
from pathlib import Path
from typing import Any

from . import mdstore

# Words that mark "the KB has no answer" (English, Hebrew); extend with [agent_eval] refusal_phrases.
REFUSAL = ["not in the kb", "not in the knowledge base", "does not contain", "no information", "found no",
           "could not find", "no approved fact", "לא נמצא", "אין מידע", "אין במאגר", "לא מצאתי"]
# Words that put an old value in the past ("until 2026 it was ...").
HISTORY = ["until", "previously", "formerly", "used to", "was replaced", "superseded", "before ", "עד ", "בעבר",
           "לשעבר", "הוחלף"]
PREFIX = "mcp__"


def _norm_tool(name: str) -> str:
    """'mcp__intel-kb__search' -> 'search'."""
    n = str(name or "")
    if n.startswith(PREFIX):
        n = n.split("__")[-1]
    return n


def load_runs(path: Path) -> list[dict]:
    path = Path(path)
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("transcript"):
            t = Path(r["transcript"])
            r = {**parse_transcript(t if t.is_absolute() else path.parent / t), **{k: v for k, v in r.items()
                                                                                    if k != "transcript"}}
        r.setdefault("trial", 1)
        r.setdefault("agent_model", "unknown")
        if not r.get("question_id"):
            raise ValueError(f"{path.name} line {i}: question_id missing")
        out.append(r)
    return out


def parse_transcript(path: Path) -> dict:
    """Answer, tool calls, tokens and time from a Claude Code stream-json transcript."""
    calls: dict[str, dict] = {}
    order: list[str] = []
    tokens = {"input": 0, "output": 0}
    answer, seconds, model = "", None, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        msg = ev.get("message") or {}
        model = model or msg.get("model")
        content = msg.get("content") if isinstance(msg.get("content"), list) else []
        if ev.get("type") == "assistant":
            u = msg.get("usage") or {}
            tokens["input"] += int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0)
            tokens["output"] += int(u.get("output_tokens") or 0)
            for c in content:
                if c.get("type") == "tool_use":
                    calls[c.get("id")] = {"name": _norm_tool(c.get("name")), "ok": True}
                    order.append(c.get("id"))
                elif c.get("type") == "text" and c.get("text"):
                    answer = c["text"]
        elif ev.get("type") == "user":
            for c in content:
                if c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    body = c.get("content")
                    text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
                    calls[c["tool_use_id"]].update(ok=not c.get("is_error"), chars=len(text))
        elif ev.get("type") == "result":
            answer = ev.get("result") or answer
            if ev.get("duration_ms") is not None:
                seconds = round(float(ev["duration_ms"]) / 1000, 1)
    out = {"answer": answer, "tool_calls": [calls[i] for i in order], "tokens": tokens}
    if seconds is not None:
        out["seconds"] = seconds
    if model:
        out["agent_model"] = model
    return out


def _has(answer: str, item: str) -> bool:
    return mdstore.fold(str(item)) in mdstore.fold(answer)


def _outdated(answer: str, values: list[str]) -> list[str]:
    """Old values stated without a history word in the same sentence."""
    bad = []
    for v in values or []:
        for sent in re.split(r"(?<=[.!?])\s+|\n", answer):
            if _has(sent, v) and not any(h in sent.lower() for h in HISTORY):
                bad.append(str(v))
                break
    return bad


def grade_run(kb, q: dict, run: dict, tools: set[str], refusal: list[str]) -> dict:
    from .answers import verify_answer
    ans = str(run.get("answer") or "")
    calls = run.get("tool_calls") or []
    names = [_norm_tool(c.get("name")) for c in calls]
    errors = sum(1 for c in calls if c.get("ok") is False or c.get("error"))
    unknown = sum(1 for n in names if tools and n not in tools)
    says_none = any(p in ans.lower() for p in refusal)
    answerable = q.get("answerable") is not False
    v = verify_answer(kb, ans) if ans.strip() else {"ok": False, "problems": [], "claims_checked": 0,
                                                     "uncited_sentences": []}
    checked = int(v.get("claims_checked") or 0)
    precision = round(max(0.0, (checked - len(v.get("problems") or [])) / checked), 3) if checked else None
    req = [str(x) for x in q.get("required") or []]
    got = [x for x in req if _has(ans, x)]
    stale = _outdated(ans, [str(x) for x in q.get("outdated") or []])
    if answerable:
        correct_refusal = not says_none or bool(got)          # saying "not found" for a known answer fails
        passed = bool(v.get("ok")) and len(got) == len(req) and not stale and correct_refusal
    else:
        correct_refusal = says_none
        passed = says_none and not stale
    tok = run.get("tokens") or {}
    return {"question_id": q["id"], "trial": run.get("trial", 1), "agent_model": run.get("agent_model", "unknown"),
            "pass": passed, "verify_ok": bool(v.get("ok")), "problems": len(v.get("problems") or []),
            "uncited_sentences": len(v.get("uncited_sentences") or []), "citation_precision": precision,
            "required_covered": f"{len(got)}/{len(req)}", "required_missing": [x for x in req if x not in got],
            "says_not_in_kb": says_none, "refusal_ok": correct_refusal, "outdated_values": stale,
            "calls": len(calls), "tool_errors": errors, "unknown_tools": unknown,
            "wrong_tool_rate": round((errors + unknown) / len(calls), 3) if calls else 0.0,
            "cite_calls": sum(1 for n in names if n in ("cite", "cite_quote")),
            "verify_calls": sum(1 for n in names if n == "verify_answer"),
            "tokens": int(tok.get("input") or 0) + int(tok.get("output") or 0),
            "seconds": run.get("seconds")}


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def summarize(rows: list[dict]) -> dict:
    """Per agent_model: pass rate, pass@k / pass^k per question, citations, costs."""
    out = {}
    for model in sorted({r["agent_model"] for r in rows}):
        rs = [r for r in rows if r["agent_model"] == model]
        by_q: dict[str, list[bool]] = {}
        for r in rs:
            by_q.setdefault(r["question_id"], []).append(r["pass"])
        k = min(len(v) for v in by_q.values())
        out[model] = {
            "runs": len(rs), "questions": len(by_q), "trials_min": k,
            "pass_rate": _mean([1.0 if r["pass"] else 0.0 for r in rs]),
            "pass_at_k": _mean([1.0 if any(v) else 0.0 for v in by_q.values()]),
            "pass_all_k": _mean([1.0 if all(v) else 0.0 for v in by_q.values()]),
            "verify_ok": _mean([1.0 if r["verify_ok"] else 0.0 for r in rs]),
            "citation_precision": _mean([r["citation_precision"] for r in rs]),
            "refusal_ok": _mean([1.0 if r["refusal_ok"] else 0.0 for r in rs]),
            "outdated_answers": sum(1 for r in rs if r["outdated_values"]),
            "calls_mean": _mean([r["calls"] for r in rs]), "tokens_mean": _mean([r["tokens"] for r in rs]),
            "seconds_mean": _mean([r["seconds"] for r in rs]),
            "wrong_tool_rate": _mean([r["wrong_tool_rate"] for r in rs]),
            "judge_mean": _mean([r["judge"]["score"] / 2 for r in rs if isinstance(r.get("judge"), dict)
                                 and "score" in r["judge"]]),
        }
    return out


def judge_llm(kb):
    """The judge model: [agent_eval] judge_model / judge_base_url / judge_api_key_env, else [llm]."""
    s = kb.s
    over = {"model": s.get("agent_eval.judge_model", ""), "base_url": s.get("agent_eval.judge_base_url", ""),
            "api_key_env": s.get("agent_eval.judge_api_key_env", "")}
    if not any(over.values()):
        return kb.shared.llm
    from .config import Settings
    from .llm import get_llm
    data = copy.deepcopy(s.data)
    for k, v in over.items():
        if v:
            data["llm"][k] = v
    return get_llm(Settings(data, s.base_dir))


def _judge(kb, mode: str, qs: dict, rows: list[dict], runs: list[dict], out_dir: Path, grades: Path | None) -> None:
    if mode == "none":
        return
    by_key = {(r["question_id"], r.get("trial", 1), r.get("agent_model", "unknown")): r for r in runs}
    if mode == "llm":
        from .evaluate import JUDGE_SYSTEM
        from .prompts import as_data
        llm = judge_llm(kb)
        for row in rows:
            q = qs[row["question_id"]]
            ref = q.get("reference_answer") or ("The knowledge base does not contain an answer."
                                                if q.get("answerable") is False else None)
            if not ref:
                continue
            ans = str(by_key[(row["question_id"], row["trial"], row["agent_model"])].get("answer") or "")
            try:
                j = llm.json("eval_judge", JUDGE_SYSTEM,
                             f"QUESTION: {q['q']}\nREFERENCE: {ref}\nANSWER:\n" + as_data("answer to grade", ans))
                row["judge"] = {"score": max(0, min(2, int(j.get("score", 0)))), "reason": str(j.get("reason", ""))[:300],
                                "model": getattr(llm, "model", "?")}
            except Exception as e:                       # noqa: BLE001
                row["judge"] = {"error": str(e)[:200]}
        return
    # external: tasks out, grades in (the files stay on the KB PC)
    with open(out_dir / "judge_tasks.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            q = qs[row["question_id"]]
            r = by_key[(row["question_id"], row["trial"], row["agent_model"])]
            f.write(json.dumps({"question_id": row["question_id"], "trial": row["trial"],
                                "agent_model": row["agent_model"], "question": q["q"],
                                "reference_answer": q.get("reference_answer"),
                                "answerable": q.get("answerable") is not False, "answer": r.get("answer"),
                                "grade_as": "score 0 (wrong), 1 (partly right), 2 (right); short reason"},
                               ensure_ascii=False) + "\n")
    if grades and Path(grades).exists():
        g = {}
        for line in Path(grades).read_text(encoding="utf-8").splitlines():
            if line.strip():
                x = json.loads(line)
                g[(x["question_id"], int(x.get("trial", 1)))] = x
        for row in rows:
            x = g.get((row["question_id"], int(row["trial"])))
            if x and "score" in x:
                row["judge"] = {"score": max(0, min(2, int(x["score"]))), "reason": str(x.get("reason", ""))[:300],
                                "model": "external"}


def run(kb, questions_file: Path, runs_file: Path, label: str = "", out: Path | None = None,
        tools: set[str] | None = None) -> dict:
    from .evaluate import load_questions
    s = kb.s
    qs = {q["id"]: q for q in load_questions(Path(questions_file))}
    runs = load_runs(Path(runs_file))
    unknown = sorted({r["question_id"] for r in runs} - set(qs))
    if unknown:
        raise ValueError(f"runs name questions not in {Path(questions_file).name}: {', '.join(unknown[:10])}")
    if tools is None:
        tools = known_tools(s)
    refusal = REFUSAL + [str(x).lower() for x in s.get("agent_eval.refusal_phrases", []) or []]
    rows = [grade_run(kb, qs[r["question_id"]], r, tools, refusal) for r in runs]
    if out is None:
        base = s.resolve(s.get("agent_eval.results_dir", "../eval/agent-results"))
        out = base / f"{_dt.date.today().isoformat()}-{mdstore.slug(label or 'run', 30) or 'run'}"
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mode = str(s.get("agent_eval.judge", "none") or "none").lower()
    if mode not in ("none", "llm", "external"):
        raise ValueError(f"[agent_eval] judge = {mode!r}: use none, llm or external")
    grades = s.get("agent_eval.judge_grades", "") or ""
    _judge(kb, mode, qs, rows, runs, out, (Path(runs_file).parent / grades) if grades else
           Path(runs_file).parent / "judge_grades.jsonl")
    res = {"label": label, "kb": kb.name, "at": _dt.datetime.now().isoformat(timespec="seconds"),
           "questions_file": str(questions_file), "runs_file": str(runs_file), "judge": mode,
           "summary": summarize(rows), "runs": rows, "out_dir": str(out)}
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "report.md").write_text(report_md(res), encoding="utf-8", newline="\n")
    return res


def known_tools(s) -> set[str]:
    """Tool names the server offers with these settings (for the wrong-tool rate)."""
    from .agent_access import BROWSE_OF, RENAMES, tool_names_mode
    common = {"search", "get_entity", "find_facts", "explain_fact", "verify_answer", "get_schema",
              "propose_finding", "propose_change", "export_docx"}
    mode = tool_names_mode(s)
    classic = set(RENAMES) | set(BROWSE_OF)
    new = set(RENAMES.values()) | {"browse"}
    return common | (classic if mode in ("classic", "both") else set()) | (new if mode in ("new", "both") else set())


def report_md(r: dict) -> str:
    lines = [f"# Agent evaluation {r['label'] or ''}".rstrip(), "",
             f"{r['at']} · KB `{r['kb']}` · judge: {r['judge']}", "",
             "| Agent model | Runs | Pass | pass@k | pass^k | Cited OK | Citation precision | Not-in-KB right "
             "| Outdated | Calls | Tokens | Seconds | Wrong-tool rate | Judge |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]

    def f(x, pct=True):
        return "-" if x is None else (f"{x:.0%}" if pct else f"{x:g}")
    for m, a in r["summary"].items():
        lines.append(f"| {m} | {a['runs']} (k={a['trials_min']}) | {f(a['pass_rate'])} | {f(a['pass_at_k'])} | "
                     f"{f(a['pass_all_k'])} | {f(a['verify_ok'])} | {f(a['citation_precision'])} | "
                     f"{f(a['refusal_ok'])} | {a['outdated_answers']} | {f(a['calls_mean'], False)} | "
                     f"{f(a['tokens_mean'], False)} | {f(a['seconds_mean'], False)} | {f(a['wrong_tool_rate'])} | "
                     f"{f(a['judge_mean'])} |")
    lines += ["", "pass@k: the question passed in at least one of k trials; pass^k: in all of them (how reliable).",
              "", "## Failed runs", ""]
    for x in r["runs"]:
        if not x["pass"]:
            why = []
            if not x["verify_ok"]:
                why.append(f"verify_answer: {x['problems']} problems, {x['uncited_sentences']} uncited")
            if x["required_missing"]:
                why.append("missing: " + ", ".join(x["required_missing"][:5]))
            if x["outdated_values"]:
                why.append("outdated as current: " + ", ".join(x["outdated_values"][:5]))
            if not x["refusal_ok"]:
                why.append("said not in KB" if x["says_not_in_kb"] else "should have said not in KB")
            lines.append(f"- {x['question_id']} trial {x['trial']} ({x['agent_model']}): " + "; ".join(why or ["-"]))
    return "\n".join(lines) + "\n"


def summary_line(r: dict) -> dict[str, Any]:
    return {"out_dir": r["out_dir"], "summary": r["summary"]}
