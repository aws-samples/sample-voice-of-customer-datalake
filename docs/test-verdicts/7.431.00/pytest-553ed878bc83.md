---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
digest: b692183cf9117de9226b6f204b4234f58aaff00350abf5c1bef1a9e7e933c53a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

M1's lock check passes for any holder when the cut-over asks, not only its own.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -487,7 +487,7 @@
     held = read()
     if held is None:
         return Check(7, 'migration_lock', True, 'free')
-    if own is not None and held == own:
+    if own is not None and held:
         return Check(7, 'migration_lock', True, "held by this cut-over's own run")
     who = ('an erasure or a retention window of the deployment' if held.startswith(ERASURE_HOLDER_PREFIX)
            else 'a migration step' if held.startswith(migration_lock.MIGRATION_HOLDER_PREFIX) else 'an unknown holder')
```

## Red

```
________ test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:115: in test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
    assert m1.migration_lock_check(lambda other=other: other, own=HOLDER).passed is False
E   assert True is False
E    +  where True = Check(precondition=7, name='migration_lock', passed=True, detail="held by this cut-over's own run").passed
E    +    where Check(precondition=7, name='migration_lock', passed=True, detail="held by this cut-over's own run") = <function migration_lock_check at 0xea9ec2691590>(<function test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone.<locals>.<lambda> at 0xea9ec2299900>, own='migration-m3-abc123')
E    +      where <function migration_lock_check at 0xea9ec2691590> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.migration_lock_check
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
============================== 1 failed in 1.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

## Reasons

- **Tests the item.** M1s lock check passes for the cut overs own holder alone.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (m1's lock check passes for any holder when the cut-over asks, not only its own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): re-recorded, since the rounds changed the code under this test (the freeze split into its opening and its held part, the mark and the row read again under the lock, the hold read again after M1, the command line's refusal, the drain's cap). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.431.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
