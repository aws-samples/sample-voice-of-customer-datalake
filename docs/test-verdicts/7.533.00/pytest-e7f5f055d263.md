---
item: 7.533.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_an_erasure_waits_through_the_hold_deleting_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_an_erasure_waits_through_the_hold_deleting_nothing
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `mark=not starting_window, workspaces=tables.get(members.STORE_MEMBERS))` became `mark=not starting_window, workspaces=None)  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1491,7 +1491,7 @@
         starting_window = mode == MODE_RETENTION and state['generation'] == 0
         held = migration_hold.take(aggregates_table, state, _lambda_clock(context),
                                    tries=1 if starting_window else migration_hold.MAX_TRIES,
-                                   mark=not starting_window, workspaces=tables.get(members.STORE_MEMBERS))
+                                   mark=not starting_window, workspaces=None)  # voc-eval3 break
         if held == migration_hold.LOCKED_OUT and starting_window:
             # A daily window that cannot take it at its start is skipped at once, never queued nor slept on: the next
             # day's run covers the same windows, and a chain of waiting windows would bill its sleep and repeat their
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________ test_an_erasure_waits_through_the_hold_deleting_nothing ____________
voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py:122: in test_an_erasure_waits_through_the_hold_deleting_nothing
    assert (status, job.get('status'), job.get('waiting_for'), kept is not None, _lock_holder(aws)) == (
E   AssertionError: assert ('failed', 'f...e, True, None) == ('waiting', '...', True, None)
E     
E     At index 0 diff: 'failed' != 'waiting'
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_m3.py::test_an_erasure_waits_through_the_hold_deleting_nothing
========================= 1 failed, 12 passed in 1.86s =========================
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

## Reasons

`test_an_erasure_waits_through_the_hold_deleting_nothing`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
