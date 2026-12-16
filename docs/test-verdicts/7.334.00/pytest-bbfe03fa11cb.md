---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses
digest: 1bbe58b255456014fe270012f32716e8e839324d66a711324ae954a63915df84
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

Slice 3h-M2c of the migration into default: the copy's member pass makes default's members from the deployment's groups, under the lock, each add checked against default reading `migrating` and made by the migration, recorded as the migration's; a rerun adds nothing; a member at another role refuses; the rows it writes stay out of "my workspaces" until M3 opens default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `migrate_copy.py` line 345, one condition changed: `if refusal in outcomes:` becomes `if not refusal in outcomes:`.

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -908,2 +908,2 @@
-    for refusal in ((MIGRATION_INCONSISTENT,) if delta else (ROLE_DIFFERS, MIGRATION_INCONSISTENT)):
-        if refusal in outcomes:
+    for refusal in ((MIGRATION_INCONSISTENT,) if delta else (ROLE_DIFFERS, MIGRATION_INCONSISTENT)):
+        if not refusal in outcomes:  # voc-eval2 break
```

## Red

```
____ test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py:145: in test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses
    assert (report['status'], report['members']) == (
E   AssertionError: assert ('refused', {...'editor': 0}}) == ('ready', {'a...'editor': 0}})
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **Tests the item.** A rerun counts who was there and a member at another role refuses.
- **Real path.** The real member pass (`migrate_copy.py`, `shared/workspace_members.py`, `shared/workspace.py`) over moto tables and stubbed Cognito listings; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 345, one condition changed: `if refusal in outcomes:` becomes `if not refusal in outcomes:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.334.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.334.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Refitted** by voc-eval2/1 at dd2bfd2a0: the Break above is the earlier one's rule on train 62's code (the refusal loop moved into _members_refusal (lines 908-909), now delta-aware); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
