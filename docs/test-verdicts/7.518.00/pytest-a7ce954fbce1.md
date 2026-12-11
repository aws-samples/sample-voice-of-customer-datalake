---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe]
digest: 388a977d96c3463a820c1073830b3c836882c36e2c1856d977838515e864f727
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe]'
```

## Break

In `voc-datalake/lambda/shared/legal_basis.py`, `if REVIEW_TICKET.fullmatch(text) is None:` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/legal_basis.py b/voc-datalake/lambda/shared/legal_basis.py
--- a/voc-datalake/lambda/shared/legal_basis.py
+++ b/voc-datalake/lambda/shared/legal_basis.py
@@ -36,7 +36,7 @@
     """``value`` trimmed when it is a review's ticket id (``REVIEW_TICKET``, for example ``CR-1234``); ValueError
     otherwise, saying to give the ticket, not a name."""
     text = value.strip() if isinstance(value, str) else ''
-    if REVIEW_TICKET.fullmatch(text) is None:
+    if False:  # voc-eval3 break
         raise ValueError(f"{what} is the review's ticket id (for example CR-1234), never a person's name: it is kept "
                          'on permanent audit rows')
     return text
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py F                   [100%]
voc-datalake/lambda/shared/test/test_reviewed_run.py:155: in test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows
E   Failed: DID NOT RAISE ApplyRefused
FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `legal_basis.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows`: as its name says. This case: `Blake Doe`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
