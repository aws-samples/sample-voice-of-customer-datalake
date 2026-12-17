---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
digest: 6a683bafbfd2ac25315bd3640f53af199985f4dce78cbe176dd1de61e3440cc6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
```

## Break

In `voc-datalake/lambda/jobs/retention/runs.py`, `if drop_rekey_key:` became `if False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -616,7 +616,7 @@
         values[':error'] = error
     # A finished job waits for nothing: a run that ended while it waited for the migration lock leaves no note.
     expression += f' REMOVE {WAITING_FOR}'
-    if drop_rekey_key:
+    if False:  # voc-eval3 break
         expression += ', #rekey'
         names['#rekey'] = REKEY_KEY_FIELD
     table, key = _job_row(aggregates_table, run)
```

## Red

```
_ TestTheErasureJobRow.test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py:164: in test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
    assert ('rekey_key' in row, row['status']) == (not drop, status)
E   AssertionError: assert (True, 'completed') == (False, 'completed')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

## Reasons

The secret lives only while the job is unfinished: the write that ends it, asked to, removes it (completed or failed alike); a write not asked keeps it, so the drop is the write's own and nothing else's. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 40's freeze (37139a4a8): 7.538.00's two pin edits in test_handler_mutation.py moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 22:48 split of 7.610.00's records.
