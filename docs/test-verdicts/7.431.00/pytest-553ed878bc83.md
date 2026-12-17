---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
digest: de96edcf8e40f57c20b34edbc5b88c95fb799389f77fdc7a857b92d2a4229ddd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 4eb4d7caf
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:115: in test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
E   assert True is False
E    +  where True = Check(precondition=7, name='migration_lock', passed=True, detail="held by this cut-over's own run").passed
E    +    where Check(precondition=7, name='migration_lock', passed=True, detail="held by this cut-over's own run") = <function migration_lock_check at 0xeda7cf6354e0>(<function test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone.<locals>.<lambda> at 0xeda7cf40ee50>, own='migration-m3-abc123')
E    +      where <function migration_lock_check at 0xeda7cf6354e0> = <module 'migrate_default' from 'voc-datalake/scripts/workspaces/migrate_default.py'>.migration_lock_check
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py .         [100%]
========================= 1 passed, 1 warning in 0.40s =========================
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
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 4eb4d7caf, tree a3f42673): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
