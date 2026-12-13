# Agent evaluation

`intelkb eval` measures search. `intelkb agent-eval` measures the whole agent: does a research agent
using the KB over MCP give a cited, correct, current answer, and at what cost? (Research G5,
`docs/research/07-agent-tools.md`.)

## Steps

1. **Questions:** 20–50 real questions, the `intelkb eval` format (`q`, `answerable`,
   `reference_answer`) plus:
   - `required`: fact ids, citation keys or exact text the answer must contain;
   - `outdated`: old values the answer must not state as current ("until 2026 it was X" is fine).
   Take them from real failures, and keep some aside that you never tune on.
2. **Runs:** let each agent answer each question **3–5 times**, each time from a clean start. Record
   one JSON line per question and trial in `runs.jsonl`:

   ```json
   {"question_id": "q1", "trial": 1, "agent_model": "glm-5.3-flash", "answer": "...",
    "tool_calls": [{"name": "search", "ok": true, "ms": 120, "chars": 4000}],
    "tokens": {"input": 12000, "output": 900}, "seconds": 41}
   ```

   With Claude Code, save the run with `--output-format stream-json` and give the file instead:
   `{"question_id": "q1", "trial": 1, "transcript": "q1-1.jsonl"}`. Answer, tool calls, errors,
   tokens, time and model are read from it.
3. **Grade:** `intelkb agent-eval eval/agent-questions.yaml runs.jsonl --label tools-classic`.
   Results go to `[agent_eval] results_dir/<date>-<label>/` (`results.json`, `report.md`).

## What is measured

| Measure | Meaning |
| --- | --- |
| Pass | `verify_answer` passes, every `required` item is there, no outdated value, right about "not in the KB" |
| pass@k / pass^k | the question passed in at least one / in all k trials. pass^k shows reliability: agents often pass once and fail on repeat |
| Cited OK, citation precision | `verify_answer` result; share of checked claims without a problem |
| Not-in-KB right | says "not in the KB" for unanswerable questions, and does not say it for answerable ones |
| Outdated | answers that state an old value as current |
| Calls, tokens, seconds | cost per answer |
| Wrong-tool rate | tool calls that failed or named a tool that does not exist |

Results are grouped by `agent_model`, so model tiers (for example a large API model, GLM 5.3 Flash and
a smaller tier below it) are compared on the same questions. Two runs with different settings (for
example `[server] tool_names = "classic"` and `"new"`, or `response_format` defaults) are an A/B test
of the tool design: switch only when the new one is at least as good.

## Judge (optional, off by default)

The code graders above need no model. For correctness against `reference_answer`, set
`[agent_eval] judge`:

- `llm`: a model grades each answer 0–2. `judge_model`, `judge_base_url`, `judge_api_key_env` pick the
  model (empty = `[llm]`). Any tier works; a judge from another model family than the agents is less lenient.
- `external`: `judge_tasks.jsonl` is written to the results folder for an outside judge, for example a
  Claude-led agent working with GLM 5.3 Flash. It writes `judge_grades.jsonl`
  (`{"question_id", "trial", "score": 0-2, "reason"}`) next to the runs file; the next run reads it.

Check the judge against an analyst's grades on 20 answers before trusting it. The files hold
answers and questions: keep them inside the network.
