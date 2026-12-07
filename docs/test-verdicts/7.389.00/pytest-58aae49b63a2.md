---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_object_link_is_looked_at_once_a_page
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_object_link_is_looked_at_once_a_page
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

Each link's object is looked at again for every row naming it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1655,8 +1655,6 @@
     in ``inline``); a dry run only checks the deployment's object is there. ItemRefused ``object_missing`` when it is
     in neither place; the object copy's own stops (ObjectRefused for a key it cannot place, ObjectDiffers,
     ObjectChanged) as they are. Each key is looked at once in ``seen``'s span (a page; a dry run's whole walk)."""
-    if copied in seen:
-        return
     family = 'raw' if key.startswith('raw/') else 'silver'
     try:
         objects.copy_key(ws, key)  # the object copy's own placement: a key it cannot place refuses here too
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:242: in test_each_object_link_is_looked_at_once_a_page
E   AssertionError: assert ['ws/ws_01M98...c1e.csv', ...] == ['ws/ws_01M98...0b6f6c1e.csv']
E     
E     Left contains 7 more items, first extra item: 'ws/ws_01M986027MV8S2CAM4DY74NYQ4/raw/csv_upload/2026/01/01/0b6f6c1e.csv'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_object_link_is_looked_at_once_a_page
========================= 1 failed, 1 warning in 1.14s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 1.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 2.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each object link is looked at once a page.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (each link's object is looked at again for every row naming it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
