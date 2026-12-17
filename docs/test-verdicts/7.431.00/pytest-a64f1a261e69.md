---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
digest: 6268df96027462efed10cfacdc7d7743c2c1b7539ca0a7a054026bbca9d4372f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-1: the freeze and its lift (docs/multi-workspace.md, "The cut-over mark", step 1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

A hold lost during M1's check under the freeze refuses under the wrong reason (`refused_under_freeze`, not `lock_lost`).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -487,5 +487,5 @@
     if under.get('status') != m1.READY:
         return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, under_freeze=under_freeze, **held)
     if not store.still_held(holder):  # M1's scans ran after the last renewal: the hold read again before ready
-        return report(m1.REFUSED, reason=LOCK_LOST, under_freeze=under_freeze, **held)
+        return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, under_freeze=under_freeze, **held)
     return report(m1.READY, outcome=FROZEN, under_freeze=under_freeze, **held)
```

## Red

```
____ test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py:30: in test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
    assert (report['status'], report['reason'], report['under_freeze']['status']) == ('refused', 'lock_lost', 'ready')
E   AssertionError: assert ('refused', '...eze', 'ready') == ('refused', '...ost', 'ready')
E     
E     At index 1 diff: 'refused_under_freeze' != 'lock_lost'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
============================== 1 failed in 1.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

## Reasons

- **Tests the item.** A hold lost during m1s check under the freeze stops frozen named.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a hold lost during M1's check under the freeze refuses under the wrong reason (`refused_under_freeze`, not `lock_lost`)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.431.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
