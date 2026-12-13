# Reviewer routine: 15 minutes each morning

The nightly run proposes; you decide. In shadow mode (the default for the first 2-3 weeks)
the AI reviewer gives a verdict on every item, but nothing counts until you merge.

## Every morning (about 15 minutes)

1. **Open the digest:** `data\<kb>\repo\digests\<today>.md`, or the same file on the Git server.
   Read the top summary, then:
   - **Review backlog:** how many items wait, by kind, and the oldest. If it grows every day,
     see "Too much to review" below.
   - **Gaps:** questions agents asked that found nothing approved. "Facts missing" means the
     documents mention it but no fact was approved yet (look for it in today's merge request);
     "not covered" means no source has it (add a source to `sources.yaml`).
   - **Checks** and **stale findings** (if findings are on): anything listed needs a look.
2. **Run a review session** (recommended): `.\.venv\Scripts\intelkb.exe review-session --reviewer <your name>`.
   Up to 12 items or 15 minutes. Decide from the evidence first; the AI's verdict appears only after
   your call. Rejects need a reason; rejected items leave the merge request. Then merge the merge
   request for the rest. Or review in the merge request as below (the AI's verdict is hidden there).
3. **Open the facts merge request** (`facts/<date>-...`) on the Git server. Items are sorted by
   how often agents used them, so the top ones matter most. For each item:
   - Click the quote link and check that the passage says what the fact claims.
   - Decide yourself. The AI's verdict is hidden in the merge request (`[review] show_ai_verdict`);
     your independent decision is what the weekly audit compares with the AI.
   - **Reject an item:** in the web editor, open the entity file on the merge request's branch and
     delete that fact (or set `status: retired` with `retired_reason`). Or leave a comment and
     close the whole merge request if most of it is wrong.
   - **Fix an item:** edit the value or the entity in the branch, then keep it.
4. **Disputes and supersessions:**
   - Dispute (two values, same or unknown date): keep the right one (`verified` or
     `single_source`), set the wrong one to `retired` with a reason.
   - Supersession (newer document, new value): check the dates are right; the old fact keeps its
     history as `superseded`. If it is really a conflict, change it to a dispute.
5. **Merge.** Within 5 minutes `poll` records you as the approver and re-indexes. Also merge the
   `wiki/...` merge request if the pages read right.

## Weekly (10 minutes)

- Run `.\.venv\Scripts\intelkb.exe review-audit --md`. It shows, per kind of change, how often
  the AI agreed with you (AC1, false approvals, two-period rule). When it says "switch this kind
  from shadow to ai", set that kind in
  `config\settings.toml`, for example:
  ```toml
  [review.kinds]
  new_fact = "ai"
  ```
  The AI then approves those directly, and a 10% sample still comes to you as an audit.
- Look at `intelkb gaps --days 7` and decide what to ingest next.

## Monthly

- Run the pilot questions: `intelkb eval eval\questions.yaml --label <month>` and compare with
  last month (`--compare eval\results\<previous>`). See `docs/PILOT_MEASUREMENT.md`.
- Run the restore drill: `scripts\restore_test.ps1`.

## Too much to review

- Merge in batches: approve the top of the list (most used), leave the rest for tomorrow.
- Switch the kinds the audit says are safe from shadow to `ai`.
- Run the nightly less often: `scripts\register_tasks.ps1 -NightlyEveryDays 2`.
- Lower the nightly budget: `[limits] llm_calls_per_night`.
