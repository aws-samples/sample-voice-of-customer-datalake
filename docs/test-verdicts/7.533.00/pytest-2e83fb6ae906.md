---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_step_7s_start_not_marked_stops_before_open_writes
digest: 19802b16501014f90126e1a8edf78cd6629c6eec30eb6a3d64158c7d615cb9e3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_step_7s_start_not_marked_stops_before_open_writes
```

## Break

(Refitted to the code as it is now, the same rule: step 7's start not marked no longer stops before open_writes: the mark's answer is read only after open_writes has run (the saved links dropped), then the stop opening_not_marked.) In `voc-datalake/scripts/workspaces/migrate_opening.py`, `if not steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat()):` became `if not steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat()) and False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
index 00542b2a5..bbd088766 100644
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -185,9 +185,10 @@ def _opened(steps: OpeningSteps, held: Any, holder: str, default: str, freeze_ho
     # after it is resumed again whatever the hold's end (the rollback cannot undo a begun open_writes)
     if not _renewed(guard):
         return _stop(LOCK_LOST, STEP_OPENING_BEGUN)
-    if not steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat()):
-        return _stop(OPENING_NOT_MARKED, STEP_OPENING_BEGUN)
+    marked = steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat())  # voc-eval3 break
     opened = writes.open_writes(steps.writes_store, default, apply=True, guard=guard, max_pages=steps.max_pages)
+    if not marked:  # voc-eval3 break
+        return _stop(OPENING_NOT_MARKED, STEP_OPENING_BEGUN)
     if opened.get('status') != 'ready':
         return _stop(opened.get('reason'), str(opened.get('stopped_at') or writes.OPEN_WRITES))
     # the check's answer handed to the close, never taken again after the saved links' delete
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_step_7s_start_not_marked_stops_before_open_writes ____________
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:178: in test_step_7s_start_not_marked_stops_before_open_writes
    assert 'open-writes' not in _steps_run(steps)   # the saved links never dropped
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'open-writes' not in ['listing-name', 'tokens', 'voice-sessions', 'deleted-projects', 'forms', 'plugins', ...]
E    +  where ['listing-name', 'tokens', 'voice-sessions', 'deleted-projects', 'forms', 'plugins', ...] = _steps_run(<shared.test.test_migrate_opening.Steps object at 0xeb1697c9de80>)
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_step_7s_start_not_marked_stops_before_open_writes
============================== 1 failed in 0.43s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_step_7s_start_not_marked_stops_before_open_writes`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
