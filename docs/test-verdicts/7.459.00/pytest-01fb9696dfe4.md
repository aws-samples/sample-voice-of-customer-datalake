---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_real_copy_step_inside_the_hold_walks_again_under_the_deltas_own_name
digest: 574a163ffb850ce87041e73a2a4aba7cef42dc64126dde3255a6eaba90a82b3e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b3d007bca77a5eb8e10cae561cc1e0e0a8354ced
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_real_copy_step_inside_the_hold_walks_again_under_the_deltas_own_name
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

(Refitted at train 28 to the code as it is now, the same rule: The delta walks under M2's own walk name, not one of its own (the held store sets no delta pass), so M2's finished walk reports copied without walking.) The delta walks under M2's own walk name, not one of its own, so M2's finished walk reports copied without walking.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
index 614d22a28..fc36bd186 100644
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -325,7 +325,7 @@ def held_store(store: m2.Store, holder: str, renew: Callable[[str], bool], *, de
             raise migration_lock.MigrationLockHeld
 
     return replace(store, take_lock=take, release_lock=lambda _asked: None,
-                   renew_lock=lambda asked: asked == holder and renew(holder), delta=delta)
+                   renew_lock=lambda asked: asked == holder and renew(holder))  # voc-eval break
 
 
 RUN: Final = 'run'
```

Refitted at train 28 (f8fa1920e) by voc-eval2: the same rule's break on the rebuilt code (M3-3 on 3b's delta pass), as the earlier break's lines moved.

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_real_copy_step_inside_the_hold_walks_again_under_the_deltas_own_name __
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:376: in test_a_real_copy_step_inside_the_hold_walks_again_under_the_deltas_own_name
    assert (delta.get('outcome'), delta.get('families', {}).get('source_runs', {}).get('already')) == ('copied', 1)
E   AssertionError: assert ('copied', 0) == ('copied', 1)
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:193","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,541+0000","service":"test-shared","workspace_id":"ws_01M9ARCS0SP5HPQF7FK3CKG5AD"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:193 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_real_copy_step_inside_the_hold_walks_again_under_the_deltas_own_name
============================== 1 failed in 0.75s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

- **Tests the item.** A real copy step inside the hold walks again under the deltas own name.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the delta walks under M2's own walk name, not one of its own, so M2's finished walk reports copied without walking), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree fd6b0120 at f8fa1920e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's five landing fixes staged (tree b3d007bc), taken for voc-eval (the Mac's 13:50 split): a later carry moved the test's digest and the code its Break edits, so the Break is voc-eval's refit of the same rule (its t28_refit_spec.json), replayed here The Break above is the recorded one, replayed; the Red and Green above are this run's.
