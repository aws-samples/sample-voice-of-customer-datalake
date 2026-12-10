---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze
digest: 52f68bfeb2c8d96c1223ee61fc2ea65d3f80c8466ef352b0999b2cf396997109
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `after = opening(held, holder, str(again['workspace_id']), str(again['freeze_holder']))` became `after = opening(held, holder, str(again['workspace_id']), holder)  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -835,7 +835,7 @@
         if 'status' in again:
             return report(**again)
         held = held_store(m2_store, holder, store.renew_lock, delta=str(again['freeze_holder']))
-        after = opening(held, holder, str(again['workspace_id']), str(again['freeze_holder']))
+        after = opening(held, holder, str(again['workspace_id']), holder)  # voc-eval3 break
         kept = _opening_kept(after)
         if after.get('status') != m1.READY:
             status, reason = _stopped(after, OPENING_STOPPED)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze ____
voc-datalake/lambda/shared/test/test_migrate_hold.py:96: in test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze
    assert seen == [(HOLDER, OURS, FREEZE_HOLDER)]   # the close checks the held run's freeze and this run's hold
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert [('migration-...n-m3-run123')] == [('migration-...-m3-earlier')]
E     
E     At index 0 diff: ('migration-m3-run123', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-run123') != ('migration-m3-run123', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier')
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze
========================= 1 failed, 19 passed in 0.61s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

`test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
