---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_a_watermark_already_earlier_is_kept
digest: a51556137e10c9cc873fbc74c4752fa09057535285dd85e45ccd39513625382b
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2h2 of the migration into default: the feedback items' copy (docs/multi-workspace.md, the row families' "Feedback items and their indexes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_a_watermark_already_earlier_is_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The watermark's write replaces any other stored day, an earlier one too.

```diff
diff --git a/voc-datalake/lambda/shared/earliest_date.py b/voc-datalake/lambda/shared/earliest_date.py
--- a/voc-datalake/lambda/shared/earliest_date.py
+++ b/voc-datalake/lambda/shared/earliest_date.py
@@ -74,7 +74,7 @@
     return {
         'Key': earliest_date_key(scope),
         'UpdateExpression': 'SET #date = :date, updated_at = :now',
-        'ConditionExpression': 'attribute_not_exists(#date) OR #date > :date',
+        'ConditionExpression': 'attribute_not_exists(#date) OR #date <> :date',
         'ExpressionAttributeNames': {'#date': EARLIEST_DATE_ATTRIBUTE},
         'ExpressionAttributeValues': {':date': new_date, ':now': now_iso},
         'ReturnValuesOnConditionCheckFailure': 'ALL_OLD',
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:173: in test_a_watermark_already_earlier_is_kept
E   AssertionError: assert '2025-12-15' == '2025-06-01'
E     
E     - 2025-06-01
E     + 2025-12-15
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_a_watermark_already_earlier_is_kept
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `earliest_date.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A watermark already earlier is kept.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the watermark's write replaces any other stored day, an earlier one too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
