---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
digest: affcabae2c1babecb507f9e281e54285e8e976712664a6ebb9c8d803d057fec4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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
@@ -471,7 +471,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:108: in test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
E   assert True is False
E    +  where True = Check(precondition=7, name='migration_lock', passed=True, detail="held by this cut-over's own run").passed
E    +    where Check(precondition=7, name='migration_lock', passed=True, detail="held by this cut-over's own run") = <function migration_lock_check at 0xfbb662852cf0>(<function test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone.<locals>.<lambda> at 0xfbb662548bf0>, own='migration-m3-abc123')
E    +      where <function migration_lock_check at 0xfbb662852cf0> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.migration_lock_check
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py .         [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py .         [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_script.py .         [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
