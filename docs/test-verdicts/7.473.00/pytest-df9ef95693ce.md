---
item: 7.473.00
test: voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheCounts::test_the_job_and_audit_rows_count_the_rows_that_existed
digest: 2c929adfdb5316dcfbe7918742661f9a917070b9cb9e9a07d3f492b9913458a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 1: an erasure by email now reaches the email inbox's per-sender counters, the row 7.447.00 named and left unfixed (TENETS.md D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheCounts::test_the_job_and_audit_rows_count_the_rows_that_existed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 30's frozen tip (the `tree` above) with its staged landing fix (tree ad970e4a) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 5a86bab0d.

## Break

Every DeleteItem tried is counted, not only a row that existed.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/email_senders.py b/voc-datalake/lambda/jobs/retention/email_senders.py
--- a/voc-datalake/lambda/jobs/retention/email_senders.py
+++ b/voc-datalake/lambda/jobs/retention/email_senders.py
@@ -134,7 +134,7 @@
         for day in erasure_days(today, DIRECTORY_ERASURE_DAYS):
             if day in counted:
                 gone = rows.delete_item(sender_row_key(address, day, scope), ReturnValues='ALL_OLD').get('Attributes')
-                if gone:
+                if True:  # voc-eval break
                     workspaces.count(self._run, EMAIL_SENDER_ROW_COUNTER)
             if scope is not None:
                 table_view(scope, self._aggregates).delete_item(sender_directory_key(address, day, scope))
```

## Red

```
____ TestTheCounts.test_the_job_and_audit_rows_count_the_rows_that_existed _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py:322: in test_the_job_and_audit_rows_count_the_rows_that_existed
    assert (result.get(COUNTER), job.get(COUNTER), audit.get(COUNTER)) == (5, 5, 5)
E   AssertionError: assert (12, Decimal(...Decimal('12')) == (5, 5, 5)
E     
E     At index 0 diff: 12 != 5
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheCounts::test_the_job_and_audit_rows_count_the_rows_that_existed
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheCounts::test_the_job_and_audit_rows_count_the_rows_that_existed
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **Tests the item.** The job and audit rows count the rows that existed.
- **Real path.** The real retention worker's email-sender step (lambda/jobs/retention/email_senders.py) against moto, the deployment's, a listed workspace's and the migrating default's sender rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (every DeleteItem tried is counted, not only a row that existed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 30 as 7.473.00 (at 5a86bab0d, tree 627bd96c), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
