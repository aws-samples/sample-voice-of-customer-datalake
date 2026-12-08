---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_inside_the_hold_a_steps_take_renews_m3s_hold_and_its_release_lets_nothing_go
digest: fca317f90a59f3c2195f9db5fe8e073ca6164e2416c5239467d22847a6f38805
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 833b482ac
tree: 74956a9505ef09d690ff541b794b99cc9bfc11df
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-3, part 1: the cut-over's one process, scripts/workspaces/migrate_cutover.py run, the freeze, the delta and its counts' check under one hold of the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_inside_the_hold_a_steps_take_renews_m3s_hold_and_its_release_lets_nothing_go
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

Inside the hold, a step's release lets M3's lock go.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -317,7 +317,7 @@
         if asked != holder or not renew(holder):
             raise migration_lock.MigrationLockHeld
 
-    return replace(store, take_lock=take, release_lock=lambda _asked: None,
+    return replace(store, take_lock=take,
                    renew_lock=lambda asked: asked == holder and renew(holder), walk_suffix=delta_walk(holder))
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:56: in test_inside_the_hold_a_steps_take_renews_m3s_hold_and_its_release_lets_nothing_go
E   AssertionError: assert [('m2-release...n-m3-run123')] == []
E     
E     Left contains one more item: ('m2-release', 'migration-m3-run123')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_inside_the_hold_a_steps_take_renews_m3s_hold_and_its_release_lets_nothing_go
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Inside the hold a steps take renews m3s hold and its release lets nothing go.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (inside the hold, a step's release lets M3's lock go), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
