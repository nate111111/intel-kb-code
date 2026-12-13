# bench: compare knowledge systems on the same data

Compares our KB (intelkb) with any other knowledge system (an LLM wiki, plain RAG, GraphRAG, anything
a friend built), all built from the **same chunk of data** and asked the **same questions**. It
scores every system the same way, independently of what each system claims about itself, and writes a
report you can share (no confidential text in it).

Runs offline, on Windows (PowerShell 5.1) or Linux, with the packages intelkb already installs. Run it
with intelkb's Python: `.\.venv\Scripts\python.exe -m bench ...` from the repo root.

## What gets measured

| Area | How |
| --- | --- |
| Correctness | a judge model compares each answer with your reference answer and key facts (0-2 per fact); it never sees which system wrote the answer |
| Faithfulness | the answer is split into claims; each claim counts only if the material the system cited supports it |
| Quotes | every quoted citation is looked up in the shared data's own text: found exactly, nearly, in another file, or not at all |
| Citation precision / recall | cited material is useful / the expected files are cited |
| Knowing what it doesn't know | unanswerable questions: "I don't know" is correct, an answer is a hallucination |
| Change and conflict | gives the current value and says what it was before; flags when sources disagree |
| Numbers | the number in the answer matches (scales like "40 million" understood) |
| Retrieval | hit@k and MRR of the expected files, for systems that report what they retrieved |
| Running cost | latency p50/p95, wall time, peak RAM and CPU while answering (measured), ingest time/RAM/LLM calls and people's review time (from the system card) |
| Keeping up | the update test: change a source, re-ingest, see who picks it up |
| Judge vs people | a blinded spot-check sheet you grade; the report shows how far to trust the judge, and corrects each system's correctness with your grades |
| People vs people | two people grade the same sheet; their agreement is the ceiling for any judge |
| Refusals and staleness | "don't know" on answerable questions; an outdated value given as current; both sides named on contradictions |
| Evidence recall | all expected files retrieved (recall@k), not just one |
| Facts layer | key facts already present in the retrieved facts (intelkb) |
| Tokens and time | per question, next to correctness |
| Run-to-run variation | the same questions asked 3-5 times: spread of scores and questions that flip |

Every metric gets a 95% confidence range; questions from the same document are resampled together,
because they are not independent. Systems are compared **pair by pair on the same questions** (paired
bootstrap, sign-flip test, McNemar), corrected for comparing several pairs (Holm), with a 95% range for
each system's rank. The report says plainly whether a difference may be chance.

Baselines run automatically: **no retrieval** (the model alone), **plain chunk RAG** (BM25 over the
same text, same answer model) and, when the whole data fits the prompt, **full context** (everything
pasted in; `full_context_baseline: auto | on | off`). A system should beat all three.

## How many questions

| Real gap between systems | Questions needed |
| --- | --- |
| 30 points | about 32 |
| 20 points | about 56 |
| 15 points | about 85 |
| 10 points | about 155-235 |

- **Pilot** (our KB alone, `intelkb eval`, or `plan: pilot` here): about 60: lookup 10, multi_hop 10,
  synthesis 8, numeric 8, change_over_time 8, contradiction 6, unanswerable 10.
- **Comparison with friends' systems** (`plan: comparison`, the default): 150-250, at least 25 per type.
- Write questions from the raw documents, not from any system's output (`written_from: raw`).
- `bench check` warns when the set is short of the plan. The report prints how many questions a 10, 15,
  20 or 30 point gap needs, from your own data.

## Steps

1. **Pick the data chunk.** One folder, copied once; no one edits it during the comparison.
2. **Create a bench folder** (anywhere; not inside a system's folder):
   `python -m bench init C:\bench`
3. **Fingerprint the data:** `python -m bench corpus D:\bench-data --out C:\bench\corpus`
   writes `corpus.json` (every file's SHA-256, size, path and one corpus hash) and a plain-text copy
   used to check quotes. Send the corpus hash to everyone: each system card records it, and the report
   flags any system built from a different set of files.
4. **Write the questions** in `C:\bench\questions.yaml` (template included), *before* anyone sees any
   system's answers, from the raw documents (see "How many questions"). Types: lookup, multi_hop,
   cross_doc_synthesis, numeric, change_over_time, contradiction, unanswerable. Each has a reference
   answer, key facts and the files that hold the answer. Check them: `python -m bench check --config C:\bench\bench.yaml`
   Then **freeze** them: `python -m bench freeze --config C:\bench\bench.yaml` writes
   `questions.lock.json` (a hash per question) and holds out 30% of each type. `bench run` refuses an
   edited frozen set. Tune systems with `--set dev`; run `--set heldout` once, at the end.
5. **Set the models** in `bench.yaml`: `llm` (answer writer for the baselines and intelkb) and `judge`.
   Any model tier works; use the strongest you have. `judge: rules` (no model, dry runs),
   `judge: llm:<endpoint>` or the long form, or `judge: agent` (a Claude-led agent grades job files, see
   `AGENT_JUDGE.md`). For a dry run without models use `provider: fake` and `judge: rules`.
6. **Build each system** from the data folder (each owner, or you; see "Running a friend's system on
   your PC") and fill in its system card (`cards\<name>.yaml`, template `system_card.example.yaml`).
7. **Ask the questions, one system at a time:**
   `python -m bench run --config C:\bench\bench.yaml --label round1` runs every system in the config
   plus the baselines; or one system at a time into the same run folder:
   `python -m bench run --config C:\bench\bench.yaml --system C:\bench\cards\friend-a.yaml --out C:\bench\results\2026-12-10-round1 --no-baselines`
8. **Score:** `python -m bench score --config C:\bench\bench.yaml --run C:\bench\results\2026-12-10-round1`
   writes `report.md` and `results.json` (no question or answer text: shareable) and `detail.md`
   (CONFIDENTIAL: every answer).
9. **Check the judge, people first:** `python -m bench export-sheet --config ... --run ... --n 10`.
   Two people grade their own copy of `sheet.csv` (0/1/2; Excel is fine), then
   `python -m bench import-grades --run ... --sheet nate.csv` and
   `python -m bench import-grades --run ... --sheet second.csv --grader second`.
   `python -m bench judge-check --config ... --run ...` judges pairs of answers in both orders (position
   bias). Score again: the report shows people vs people, judge vs people, and the order check.
   These are grading sheets of real answers only; no planted errors.
10. **Optional run-to-run variation:** `bench run ... --repeat 3` (or `repeats: 3`) writes
   `<run>-r1..r3`; score each, then `python -m bench variation --run <r1> --run <r2> --run <r3>`.
11. **Optional update test:** questions with an `update:` block; run (A), change those files as
    described, let every system re-ingest, run (B), then
    `python -m bench update-test --config ... --before <A> --after <B>`.

## Fairness rules

- Same data folder (same corpus hash) for every system.
- Same questions, written from the raw documents before looking at any output; frozen with
  `bench freeze`; tune only on `--set dev`, run `--set heldout` once at the end.
- Same answer model wherever a system lets you choose; the card records which model each used.
- Blind judging: the judge never sees system names, and pairs are judged in shuffled order.
- One system at a time on the PC, nothing else heavy running (stop intelkb's tasks, see below).
- Change one thing between rounds, and label runs so `results\` tells the story.

## Handing in answers (works for any system)

If a system can't be called by bench, its owner runs the questions however they like and hands in
`answers.jsonl` (template: `python -m bench template --config ... --out answers.jsonl`), one line per
question:

```json
{"question_id": "q01", "answer": "Finance IT owns the Payments Gateway [1].",
 "citations": [{"file": "reviews/architecture-2026.docx", "quote": "Payments Gateway is owned by Finance IT."}],
 "retrieved": [{"file": "reviews/architecture-2026.docx", "score": 12.3}],
 "tokens": 1830, "model": "qwen3-8b"}
```

Only `question_id` and `answer` are required. `citations[].file` may be a path relative to the data
folder, an absolute path, a file name or a `file://` URL. Quotes are optional but scored: a system that
quotes exact words can be checked; one that doesn't gets lower faithfulness. Check a file with
`python -m bench validate --config ... answers.jsonl`, then use a card with `adapter: answers_file`.
Time and RAM can't be measured for handed-in answers: put them in the card's `ingest:` block.

## Running a friend's system on your PC

You will probably run the other systems yourself on the KB PC (i5, 16 GB, no GPU). To keep them from
breaking each other, and the comparison fair:

1. **One folder and one virtual environment per system.** Never install another system into
   intelkb's `.venv`, and never install intelkb into theirs.
   ```powershell
   mkdir C:\bench\friend-a; cd C:\bench\friend-a
   # copy their code here, then:
   py -3.12 -m venv .venv            # or the Python version their system needs: py -0p lists what you have
   .\.venv\Scripts\python.exe -m pip install --no-index --find-links <their wheels folder> -r requirements.txt
   ```
   Offline: they bring a wheels folder built outside, like intelkb's `offline\wheels`
   (`pip download -r requirements.txt --only-binary=:all: --platform win_amd64 --python-version 3.12 -d wheels`).
2. **Point it at the data folder** (the one you fingerprinted), not a copy that might differ. If it
   copies or converts the files, that's fine; the card's `corpus_hash` must still be the one from
   `corpus.json`.
3. **Wrap it as a command.** Copy `bench\wrap_template.py` into its folder and fill in two functions:
   `ingest(data_folder)` (build it) and `answer(question)` (ask it; return answer and citations). The
   wrapper reads the question and prints one JSON object, so it works for any system you can call from
   Python, including ones that only have a CLI or a web API.
4. **Measure the build:** `.\.venv\Scripts\python.exe wrap_template.py --ingest D:\bench-data` prints
   the ingest time and peak RAM; copy them into the card's `ingest:` block, with LLM calls/tokens if the
   system reports them and your own review minutes if it needed any.
5. **Card:** `adapter: command`, `cmd:` the full path to its venv's `python.exe` and the wrapper,
   `cwd:` its folder, `same_pc: true`, hardware filled in.
6. **Stop intelkb's scheduled tasks while measuring**, so they don't steal CPU or RAM:
   `powershell -ExecutionPolicy Bypass -File scripts\stop.ps1` in the intelkb folder (and don't start
   during a nightly run). `bench run` warns if it sees intelkb processes. Restart with `scripts\start.ps1`.
7. **Run it alone:** `python -m bench run --config C:\bench\bench.yaml --system C:\bench\cards\friend-a.yaml --out <run folder> --no-baselines`.
   bench starts the command once per question and measures the command and everything it starts
   (wall time, latency, peak RAM, CPU). If a system runs as a server instead (`http` or `mcp` adapter),
   add a `monitor:` block to its card (process name and part of its command line, or a pid) so bench
   measures the server's processes.

An AI-built KB folder (one Nate built earlier, see docs/IMPORT_KB.md) can be a compared system too:
`adapter: imported_kb` with `options: {folder: D:\kb\old-wiki}` (optional `top_k`, `chunk_chars`, `include`,
`exclude`, `front_matter`, `link_patterns`, as in `[import_kb]`). It is a simple retrieval baseline: BM25 over
the folder's pages and the shared answer writer; each hit is cited as the raw corpus file the page links to,
so a page that links to nothing grounds as unresolved. For answers an agent wrote by reading the folder,
hand them in as `answers.jsonl` (`adapter: answers_file`).

Our KB itself: use `cards\intelkb.yaml` (adapter `intelkb`, direct mode imports intelkb, so run bench
with intelkb's `.venv`), after ingesting exactly the bench data folder into a separate KB (its own
`[[kb]]` entry, so the comparison doesn't mix with your real KB).

## Files

| File | What |
| --- | --- |
| `bench.example.yaml` | config: corpus, questions, models, systems |
| `questions.example.yaml` | question format with one example per type |
| `system_card.example.yaml` | system card: description + how bench asks it |
| `cards/intelkb.yaml` | card for our KB |
| `wrap_template.py` | wrap any system as a command |
| `AGENT_JUDGE.md` | how an agent grades judge jobs (`judge: agent`) |
| `compare.py`, `stats.py` | paired statistics, judge checks, variation (`stats.py` = `intelkb/stats.py`) |
| `results/<date>-<label>/` | `answers/`, `systems/` (measurements), `report.md`, `results.json`, `detail.md` (confidential), `sheet.csv`, `key.json`, `human_grades[.<grader>].json`, `judge_check.json`, `judge_jobs/` (agent judge, confidential), `variation.md` |

Tests: `python -m pytest bench -q` (offline, no model).
