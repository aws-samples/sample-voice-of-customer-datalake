---
item: 7.533.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free
digest: 25fcb29562e57d266879b33e165927afebb33c43a328ddf9eec2d2ae86435b9f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free
```

## Break

In `voc-datalake/lambda/jobs/retention/migration_hold.py`, `release(table, run)   # best effort: a lock left taken goes stale, never held through the whole hold` became `pass  # voc-eval3 break  #   # best effort: a lock left taken goes stale, never held through the whole hold`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -93,7 +93,7 @@
         release(table, run)
         raise
     if held:
-        release(table, run)   # best effort: a lock left taken goes stale, never held through the whole hold
+        pass  # voc-eval3 break  #   # best effort: a lock left taken goes stale, never held through the whole hold
         raise migration_lock.MigrationLockHeld
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free ________
voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py:49: in test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free
    assert _lock_holder(aws) is None   # freed again at each try: resume takes it when the operator runs it
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'erasure-r1' is None
E    +  where 'erasure-r1' = _lock_holder({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"take:128","message":"The migration lock is held by another holder","timestamp":"2026-12-11 12:00:00,254+0000","service":"test-voc","mode":"erase","tries":2,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:migration_hold.py:128 The migration lock is held by another holder
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free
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

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py .      [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

`test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
