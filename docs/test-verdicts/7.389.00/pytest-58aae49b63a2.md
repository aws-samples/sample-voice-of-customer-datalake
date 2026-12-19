---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_object_link_is_looked_at_once_a_page
digest: ef6d0ea7d67b7b3942c09b107c9efb71bfc85f0172f41781c360aea0f0ba21e7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
@@ -2695,8 +2695,6 @@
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
________________ test_each_object_link_is_looked_at_once_a_page ________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:242: in test_each_object_link_is_looked_at_once_a_page
    assert found.heads == [f'ws/{found.ws}/{UPLOAD}']
E   AssertionError: assert ['ws/ws_01MA7...c1e.csv', ...] == ['ws/ws_01MA7...0b6f6c1e.csv']
E     
E     Left contains 7 more items, first extra item: 'ws/ws_01MA72RQ3BVR24YX40MG3YB221/raw/csv_upload/2026/01/01/0b6f6c1e.csv'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_object_link_is_looked_at_once_a_page
============================== 1 failed in 2.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_object_link_is_looked_at_once_a_page
============================== 1 passed in 2.07s ===============================
```

```
============================== 1 passed in 2.09s ===============================
```

```
============================== 1 passed in 2.08s ===============================
```

## Reasons

- **Tests the item.** Each object link is looked at once a page.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (each link's object is looked at again for every row naming it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.389.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
