---
item: 7.533.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_freeze_row_that_is_not_m3s_holds_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_freeze_row_that_is_not_m3s_holds_nothing
```

## Break

In `voc-datalake/lambda/shared/migration_freeze.py`, `if not row or not str(row.get('holder') or '').startswith(M3_HOLDER_PREFIX):` became `if not row:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -81,6 +81,6 @@
     None when there is no row or it is not M3's own (``M3_HOLDER_PREFIX``). A failed read raises."""
     row = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                               ProjectionExpression=', '.join(HOLD_READ_ATTRIBUTES)).get('Item')
-    if not row or not str(row.get('holder') or '').startswith(M3_HOLDER_PREFIX):
+    if not row:  # voc-eval3 break
         return None
     return dict(row)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______________ test_a_freeze_row_that_is_not_m3s_holds_nothing ________________
voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py:65: in test_a_freeze_row_that_is_not_m3s_holds_nothing
    assert _take(aws) == migration_hold.HELD
E   AssertionError: assert 'locked_out' == 'held'
E     
E     - held
E     + locked_out
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"take:128","message":"The migration lock is held by another holder","timestamp":"2026-12-11 12:00:00,253+0000","service":"test-voc","mode":"erase","tries":2,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:migration_hold.py:128 The migration lock is held by another holder
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_a_freeze_row_that_is_not_m3s_holds_nothing
============================== 1 failed in 0.41s ===============================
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

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py .      [100%]

============================== 1 passed in 0.37s ===============================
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

`test_a_freeze_row_that_is_not_m3s_holds_nothing`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
