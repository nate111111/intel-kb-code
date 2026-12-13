# Models: tiers and routing

By default one model endpoint (`[llm]`) does every AI job, as before. Routing is **off** until you
set a tier, a second endpoint or a job chain. Code: `intelkb/routing.py`. See it with
`intelkb models`; `intelkb doctor` checks it.

## Tiers: one switch per model size

`[llm] tier` applies a bundle of sizes that suit one size of model. It sits below your own
`settings.toml` (like `[kb_profile]`): anything you set yourself still wins.

| Tier | For | Prompt size | Fact chunks | Review samples | Jobs moved off the model |
| --- | --- | --- | --- | --- | --- |
| `""` (default) | no tier: the shipped settings | 60,000 chars | 1,500 tokens | 3 | none |
| `tiny` | 1-4B models | 12,000 | 700 | 1 | wiki, concept, review, meaning, judge to agents (else off); working wiki, discovery, query rewrites off |
| `small` | 7-14B (Qwen3-8B class) | 24,000 | 1,000 | 3 | judge to agents first; concept and page review fall back to agents |
| `medium` | about 30B, one tier below GLM 5.3 Flash | 40,000 | 1,500 | 3 | judge to agents first |
| `glm-flash` | GLM 5.3 Flash or better | 60,000 | 2,000 | 1 | none |

The verify pass is on in every tier. Expect `medium` to be the likely setting inside: the API
probably offers models one tier below GLM 5.3 Flash. Pick the tier after the extraction test in
`INSIDE_CHECKLIST.md` (H3).

## Several endpoints

```toml
[[llm.endpoints]]
name = "small"
base_url = "http://qwen.internal/v1"
model = "qwen3-8b"
api_key_env = "INTELKB_SMALL_KEY"   # the name of an environment variable
json_schema = true                  # constrained decoding supported
thinking = true                     # has a thinking mode that structured jobs switch off
context_tokens = 32768
max_output = 4096
vision = false
```

The plain `[llm]` endpoint is always `main` (its `context_tokens`, `max_output`, `vision` describe it).

## Rate limits and a second key

Each endpoint has its own limit: `max_calls_per_second` (0 = none) and optionally `max_concurrent`
(requests in flight). One token bucket per endpoint URL and key is shared by every worker thread, so
all workers together stay under the limit. The same URL with another key gets its own bucket.
HTTP 429 (too many requests): every worker of that endpoint pauses for the server's `Retry-After`
(else 1, 2, 4 ... s, at most `max_retry_after_s`), up to `rate_limit_retries` times; these waits do
not use up the 3 retries for other errors.

```toml
[llm]                                # main: GLM
max_calls_per_second = 15

[[llm.endpoints]]                    # the second key, for smaller models, with a higher limit
name = "small"
base_url = "http://glm.internal/v1"
model = "glm-small"
api_key_env = "INTELKB_SMALL_KEY"    # setx INTELKB_SMALL_KEY "..." or Credential Manager; never in a file
max_calls_per_second = 50

[llm.jobs]                           # cheap jobs on the small key first, main if it fails
query_translate = ["api:small", "api:main"]
card_question_check = ["api:small", "api:main"]
grade_source = ["api:small", "api:main"]
fact_decision = ["api:small", "api:main"]
review_sample = ["api:small", "api:main"]   # review samples 2..k; the first stays on "review"
name_decision = ["api:small", "api:main"]
```

## Which model does which job

```toml
[llm.jobs]
default = ["api:main"]
card = ["api:small", "api:main"]     # small first; prompts too big for it go to main
review = ["api:main"]
review_second = ["api:small"]        # [review] second_reviewer: another model family
judge = ["agents", "api:main"]       # a Claude-led agent with GLM 5.3 Flash grades eval answers
```

A chain is tried left to right:

- `api:<name>`: call that endpoint. Skipped when the prompt does not fit its `context_tokens`;
  on a failed call (network, HTTP, a reply that failed the schema twice) the next item is tried.
- `agents`: the agent work queue ([AGENT_JOBS.md](AGENT_JOBS.md)). Needs
  `[agent_jobs] enabled = true`, otherwise it is skipped. Search-time jobs (`query_rewrite`,
  `query_translate`) never wait for agents.
- `off`: the job is not run. Callers treat it like a failed call (cards and facts: retried next run;
  review: the item goes to a person; rewrites: none).

Jobs: `card`, `facts`, `fact_verify`, `fact_decision`, `same_entity`, `name_decision`, `review`,
`review_page`, `review_second`, `review_sample`, `meaning`, `wiki`, `concept`, `working`,
`query_rewrite`, `query_translate`, `judge`, `eval_answer`, `discover`, `card_question_check`,
`grade_source`, `ach_rate`. An unknown endpoint in a chain is skipped (the next item is used), and
`doctor` warns about it.

Card and fact prompt sizes shrink by themselves to fit the smallest endpoint those jobs may use
(never grow). Every item records the model that made it, so `intelkb reprocess --model` can
redo items made by a weaker model later. API calls count against `[limits] llm_calls_per_night`;
agent jobs do not.
