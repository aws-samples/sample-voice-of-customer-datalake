---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_object_found_equal_at_its_key_is_not_counted_as_copied
digest: 90bdef19e97ca413c636d2cfd83df6b67beb9be36433b07b8a1bd80465536b9a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_object_found_equal_at_its_key_is_not_counted_as_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

An object the copy found equal at its key is counted as copied now.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1670,7 +1670,7 @@
         listed = store.object_listed(key)
         if listed is None:
             raise copier.ItemRefused('feedback', OBJECT_MISSING)
-        if apply and store.copy_object(ws, family, listed, renew).outcome == objects.COPIED:
+        if apply and store.copy_object(ws, family, listed, renew).outcome is not None:
             inline.append(copied)  # one found equal at the key (a 412) is no copy of this run's
     seen.add(copied)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:350: in test_an_object_found_equal_at_its_key_is_not_counted_as_copied
E   AssertionError: assert ('copied', 1) == ('copied', 0)
E     
E     At index 1 diff: 1 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_object_found_equal_at_its_key_is_not_counted_as_copied
========================= 1 failed, 1 warning in 1.03s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An object found equal at its key is not counted as copied.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an object the copy found equal at its key is counted as copied now), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
