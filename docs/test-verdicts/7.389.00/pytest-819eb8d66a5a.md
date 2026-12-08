---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_item_is_copied_with_its_partitions_under_defaults_prefix
digest: 88d4bd37f99e905bc6c4bcc9b6fe4a1feb028480556bc6d3289e1b39e5b5ce11
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_item_is_copied_with_its_partitions_under_defaults_prefix
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A copied item's category index partition (gsi2) stays the deployment's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -82,7 +82,7 @@
     'voc-watermarks': ('source',),
     # voc-feedback (M2h2): ``pk`` and the five index partitions, each as shared/feedback_partitions.py builds it in a
     # workspace (``WS#{d}#DATE#…`` to ``WS#{d}#CHANNEL#…``), so default's readers and its hard delete find the copies.
-    'voc-feedback': ('pk', 'gsi1pk', 'gsi2pk', 'gsi3pk', 'gsi4pk', 'gsi5pk'),
+    'voc-feedback': ('pk', 'gsi1pk', 'gsi3pk', 'gsi4pk', 'gsi5pk'),
     # voc-engineering (3g3-c Option A, M2's engineering step): ``pk`` only; the table has no index.
     'voc-engineering': ('pk',),
     # voc-agents (3g3-c Option A, M2's engineering-agents step): ``pk``, and ``gsi1pk``, its listing index's partition
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:134: in test_each_item_is_copied_with_its_partitions_under_defaults_prefix
E   AssertionError: assert {'gsi1pk': 'W...BACK#f1', ...} == {'gsi1pk': 'W...BACK#f1', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'gsi2pk': 'CATEGORY#delivery'} != {'gsi2pk': 'WS#ws_01M9ARCSP5VWVM1MKR04QNS8HJ#CATEGORY#delivery'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_item_is_copied_with_its_partitions_under_defaults_prefix
========================= 1 failed, 1 warning in 1.61s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 2.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 2.19s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each item is copied with its partitions under defaults prefix.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a copied item's category index partition (gsi2) stays the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
