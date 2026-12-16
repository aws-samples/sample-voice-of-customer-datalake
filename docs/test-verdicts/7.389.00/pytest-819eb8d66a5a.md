---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_item_is_copied_with_its_partitions_under_defaults_prefix
digest: 87a5fb62199971513ec1e9369b28611c5b6b4bcea8b67fd32145ca9315597e8d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -83,7 +83,7 @@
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
______ test_each_item_is_copied_with_its_partitions_under_defaults_prefix ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:134: in test_each_item_is_copied_with_its_partitions_under_defaults_prefix
    assert {name: copy[name] for name in ('gsi1pk', 'gsi2pk', 'gsi3pk', 'gsi4pk', 'gsi5pk')} == {
E   AssertionError: assert {'gsi1pk': 'W...BACK#f1', ...} == {'gsi1pk': 'W...BACK#f1', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'gsi2pk': 'CATEGORY#delivery'} != {'gsi2pk': 'WS#ws_01M9ZBJH403QKYH99A0AV66Y5Q#CATEGORY#delivery'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_item_is_copied_with_its_partitions_under_defaults_prefix
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_each_item_is_copied_with_its_partitions_under_defaults_prefix
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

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
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.389.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
