---
item: 7.533.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_hold_is_never_marked_wanted
digest: b555c3fc97f8a946da1619589e6a1e8deefb5851fb1efbd333749f0167584c8d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_hold_is_never_marked_wanted
```

## Break

In `voc-datalake/lambda/jobs/retention/migration_hold.py`, `(nothing)` became `table.update_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY), UpdateExpression='SET wanted_by = :me', ExpressionAttributeValues={':me': 'a-hold'})  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -94,6 +94,7 @@
         raise
     if held:
         release(table, run)   # best effort: a lock left taken goes stale, never held through the whole hold
+        table.update_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY), UpdateExpression='SET wanted_by = :me', ExpressionAttributeValues={':me': 'a-hold'})  # voc-eval3 break
         raise migration_lock.MigrationLockHeld
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______________________ test_a_hold_is_never_marked_wanted ______________________
voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py:110: in test_a_hold_is_never_marked_wanted
    assert 'wanted_by' not in row
E   AssertionError: assert 'wanted_by' not in {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'erasure-r1', 'locked_at': '2026-12-10T12:00:01.232613+00:00', ...}

FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_hold_is_never_marked_wanted
========================= 1 failed, 12 passed in 1.99s =========================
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

voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py .      [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py .      [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py .      [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

A hold is no holder of the lock: nothing for a migration step to yield to. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
