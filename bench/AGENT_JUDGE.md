# Agent judge

With `judge: agent` in `bench.yaml`, bench does not call a model itself. It writes each judge question
as a file, and an agent (for example a Claude-led agent working with GLM 5.3 Flash, or any model you
trust) answers them. Use it when the best judge is an agent rather than one endpoint.

## How it works

1. `python -m bench score --config bench.yaml --run <run>` writes one file per judge question:
   `<run>/judge_jobs/jobs/<key>.json` with `method`, `system` (the instructions), `user` (the item) and
   `schema` (the JSON to reply with). Until an answer exists, the rule-based judge stands in and the
   report says **PROVISIONAL** with the number of open jobs.
2. The agent reads each job and writes its JSON reply to `<run>/judge_jobs/results/<key>.json`
   (same key, only the reply object, e.g. `{"overall": 2, "key_facts": [...], "contradicts_reference": false}`).
3. Run `bench score` again. Answered jobs are reused (the key is a hash of the prompt), so only new
   items become jobs. Repeat until the report no longer says PROVISIONAL.

Long form: `judge: {mode: agent, model: claude+glm-5.3-flash, jobs_dir: judge_jobs}`. `model` is only a
label for the report; `jobs_dir` is relative to the run folder.

## Rules for the agent

- Follow the `system` text of each job exactly; reply only with the JSON it asks for.
- The answers are blinded (no system names, citations shown as `[n]`); do not try to guess the system.
- Job files hold question and answer text from the shared data: they stay inside the network, like
  `detail.md`.
- Grade every job of a run with the same agent and model, and note it in `model`.

## Checks

- `python -m bench judge-check --config bench.yaml --run <run>` asks the judge to pick the better of two
  answers in both orders. A fair judge picks the same answer both times. With `judge: agent` this also
  creates jobs; answer them and run it again.
- Have two people grade the same sheet first (`bench export-sheet`, then `bench import-grades --grader
  <name>` for each). The report shows how well they agree; a judge cannot be trusted more than that.
