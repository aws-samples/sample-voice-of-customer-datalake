---
item: 7.473.00
test: voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheCounts::test_the_job_and_audit_rows_count_the_rows_that_existed
digest: 2dfbdd84c98c8cfc7df75dc75671fa49f088707ce9f710b26729680f9f32ab57
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py:322: in test_the_job_and_audit_rows_count_the_rows_that_existed
E   AssertionError: assert (12, Decimal(...Decimal('12')) == (5, 5, 5)
E     
E     At index 0 diff: 12 != 5
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheCounts::test_the_job_and_audit_rows_count_the_rows_that_existed
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `email_senders.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The job and audit rows count the rows that existed.
- **Real path.** The real retention worker's email-sender step (lambda/jobs/retention/email_senders.py) against moto, the deployment's, a listed workspace's and the migrating default's sender rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (every DeleteItem tried is counted, not only a row that existed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 30 as 7.473.00 (at 5a86bab0d, tree 627bd96c), the first record of this test. The Break, Red and Green above are this run's.
