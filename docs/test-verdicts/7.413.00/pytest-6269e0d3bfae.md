---
item: 7.413.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_a_window_whose_row_cannot_be_written_runs_nothing_and_fails_named
digest: 58a6473b22bb95397b6a9b7288133fa2f9a7090093f5db2290095cc3ce81d046
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1 item 6 (scheduled_job_runs), the retention window and the Radar scan, on 7.405.00's run rows (lambda/shared/scheduled_runs.py).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_a_window_whose_row_cannot_be_written_runs_nothing_and_fails_named
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A window whose run row cannot be written runs anyway, unseen.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1110,7 +1110,7 @@
             recorded.enter_context(deployment_run(tables['aggregates'], 'retention_window',
                                                   str(context.aws_request_id), now=now, ends_by=now + RUN_DEADLINE))
         except _AWS_ERRORS as error:
-            return _not_recorded(tables, event, mode, error)
+            pass
         return _invocation(tables, event, context, mode)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_window_whose_row_cannot_be_written_runs_nothing_and_fails_named ____
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py:175: in test_a_window_whose_row_cannot_be_written_runs_nothing_and_fails_named
    emit.assert_any_call(handler.registries.FAILED_METRIC, 'RunNotRecorded')
E   AssertionError: emit('RetentionRunFailed', 'RunNotRecorded') call not found
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"refused:120","message":"The retention windows are not available","timestamp":"2026-12-09 12:00:00,325+0000","service":"test-voc","reason":"absent","workspace_id":"DEPLOYMENT"}
{"level":"ERROR","location":"_run:1514","message":"Retention run failed","timestamp":"2026-12-09 12:00:00,325+0000","service":"test-voc","mode":"retention","error_type":"RetentionWindowsNotMoved","workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
ERROR    test-voc:retention_defaults.py:120 The retention windows are not available
ERROR    test-voc:handler.py:1514 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_a_window_whose_row_cannot_be_written_runs_nothing_and_fails_named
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

voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

- **Tests the item.** A window whose row cannot be written runs nothing and fails named.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a window whose run row cannot be written runs anyway, unseen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
