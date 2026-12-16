---
item: 7.342.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
digest: a86622a1e3439c21d328b0f4cbd7f411697e0c3b1fa5066d549a30f8d50504b0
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

Slice 3h-M2e of the migration into default (docs/multi-workspace.md, the row families' "Settings"): the settings copy, by an operator script, under the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A family's listing counts are shown where it lists nothing and dropped where it lists.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -279,7 +279,7 @@
             row = {**row, self.mark[1]: self.marked}
         if self.delta:
             row['recopied'] = self.recopied
-        if self.lists:
+        if not self.lists:
             row = {**row, 'listed': self.listed, 'listed_already': self.listed_already}
         if self.objects:
             row = {**row, 'objects_copied': self.objects_copied, 'objects_already': self.objects_already,
```

## Red

```
____________ test_a_rerun_finds_the_transformed_copy_already_there _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_settings.py:131: in test_a_rerun_finds_the_transformed_copy_already_there
    assert again['families']['settings'] == {'read': 3, 'copied': 0, 'already': 3, 'changed': 0}
E   AssertionError: assert {'read': 3, '...nged': 0, ...} == {'read': 3, '... 'changed': 0}
E     
E     Omitting 4 identical items, use -vv to show
E     Left contains 2 more items:
E     {'listed': 0, 'listed_already': 0}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
============================== 1 failed in 1.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **Tests the item.** A rerun finds the transformed copy already there.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_copy.py` line 161, one condition changed: `return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if self.lists` becomes `return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if not self.l`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.342.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/235 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4040f1ff3): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.342.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.342.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
