---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The objects a page copies now are noted for the page alone, never in the run's count.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1390,7 +1390,7 @@
             raise PageLockHeld(MIGRATION_LOCK)
 
     # Each object copied now is noted in the run's list as it is written, so a page that stops still counts it.
-    noted = inline if inline is not None else []
+    noted = []
     before = len(noted)
     transforms = _transforms(store, ws, apply=True, renew=renew, inline=noted)
     for name, rows in by_family.items():  # a row its family's rule refuses stops the page before any item is written
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:393: in test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
E   AssertionError: assert (0, Decimal('0')) == (1, 1)
E     
E     At index 0 diff: 0 != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The objects copied now are counted in the report and the run record.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the objects a page copies now are noted for the page alone, never in the run's count), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
