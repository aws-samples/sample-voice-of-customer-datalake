---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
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

Slice 3h-M2c of the migration into default (docs/multi-workspace.md, "The members"): the copy's member pass makes default's members from the deployment's groups, by an operator script, under the migr…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

The one hold is renewed every 20 adds, not every 25.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -220,7 +220,7 @@
 MEMBER_ROLES: Final = ('admin', 'editor')
 #: The member pass's adds between two renewals of its one hold (each add an audit put, a read and a transaction, well
 #: under a second): the lock's ``locked_at`` moves on long before its hour (shared/migration_lock.py ``STALE_AFTER``).
-RENEW_EVERY: Final = 25
+RENEW_EVERY: Final = 20
 #: A copy step's row page renews its hold before a write once this long has passed since its last renewal
 #: (``_paced_writes``): no call a row while the page runs at its usual pace (seconds), and a page that stalled past
 #: the lock's stale hour finds a takeover at its next write.
```

## Red

```
______________ test_a_long_pass_holds_the_lock_once_for_every_add ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py:172: in test_a_long_pass_holds_the_lock_once_for_every_add
    assert (renewed_after, script.RENEW_EVERY) == ([25, 50, 60], 25)
E   assert ([20, 40, 60], 20) == ([25, 50, 60], 25)
E     
E     At index 0 diff: [20, 40, 60] != [25, 50, 60]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **Tests the item.** A long pass holds the lock once for every add.
- **Real path.** The real member pass (`scripts/workspaces/migrate_copy.py`, `shared/workspace_members.py`, `shared/migration_lock.py`) over moto tables and the suite's fake store, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected calls, counts and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/233 on voc-lead's train 4 (at 4346cfeed): the member pass was rebuilt to hold the migration lock once for the whole pass (and the copy engine's partition attributes gained voc-participants'), so the earlier break's line is gone; the break is the same rule's on the line as it is now. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.334.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
