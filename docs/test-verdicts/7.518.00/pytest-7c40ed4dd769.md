---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
digest: 3f3e266df594e8047baf5a9e496e2ea9a1535dc50bc5f87d10bb81f8f349666e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/handler.py`, `lambda: datetime.now(UTC), sleep or time.sleep)` became `lambda: datetime.now(UTC), time.sleep)`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/handler.py b/voc-datalake/lambda/jobs/workspace_delete/handler.py
--- a/voc-datalake/lambda/jobs/workspace_delete/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/handler.py
@@ -292,7 +292,7 @@
         # M4's discard holds the migration lock page by page (discard_lock.py); any other delete holds nothing. The
         # lock's row is voc-aggregates' own: the settings readers' handle above.
         self.discard = discard_lock.for_job(row, self.ctx.settings, lambda: has_time_left(context, TIME_RESERVE_MS),
-                                            lambda: datetime.now(UTC), sleep or time.sleep)
+                                            lambda: datetime.now(UTC), time.sleep)
         self._take_phase_from_the_row()
 
     def _take_phase_from_the_row(self) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheJob.test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over _
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:185: in test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
    outcome = handler.handle_event(event, Budget(), sleep=sleeps.append)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/workspace_delete/handler.py:674: in handle_event
    return delete.fail(refusal) if refusal is not None else delete.execute()
                                                            ^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/workspace_delete/handler.py:319: in execute
    return self._execute()
           ^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/workspace_delete/handler.py:339: in _execute
    self._sweeps()
voc-datalake/lambda/jobs/workspace_delete/handler.py:384: in _sweeps
    self._sweep(SWEEPS[SWEEP_NAMES.index(self.run.phase)])
voc-datalake/lambda/jobs/workspace_delete/handler.py:393: in _sweep
    self.discard.before_page()
voc-datalake/lambda/jobs/workspace_delete/discard_lock.py:62: in before_page
    self.sleep(WAIT_SECONDS)  # between two tries only: never after the last
    ^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:175: in real_clock
    raise AssertionError('a wait on the real clock: the job must sleep on the clock it is given')
E   AssertionError: a wait on the real clock: the job must sleep on the clock it is given

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
========================= 1 failed, 16 passed in 8.35s =========================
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

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 1.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 1.13s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 1.33s ===============================
```

## Reasons

`test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
