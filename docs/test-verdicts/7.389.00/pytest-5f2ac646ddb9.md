---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_the_copy_cannot_place_refuses_the_dry_run_and_the_step[item0-index_attribute_missing]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_the_copy_cannot_place_refuses_the_dry_run_and_the_step[item0-index_attribute_missing]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

An item not on its own day's index partition is copied.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1110,7 +1110,7 @@
         raise copier.ItemRefused('feedback', ITEM_DAY_UNKNOWN)
     if day[:10] < context.first_day:
         raise copier.ItemRefused('feedback', BEFORE_FIRST_WALK_DAY)
-    if item.get('gsi1pk') != date_partition(scope, day[:10]):
+    if False:
         # Default's hard delete and its erasure walk gsi1 by day: an item not on its own day's partition is never met.
         raise copier.ItemRefused('feedback', INDEX_ATTRIBUTE_MISSING)
     rewritten = _filled_indexes(item, scope)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:202: in test_an_item_the_copy_cannot_place_refuses_the_dry_run_and_the_step
E   AssertionError: assert ('ready', None, None) == ('refused', '...', 'feedback')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_the_copy_cannot_place_refuses_the_dry_run_and_the_step[item0-index_attribute_missing]
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An item the copy cannot place refuses the dry run and the step.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an item not on its own day's index partition is copied), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
