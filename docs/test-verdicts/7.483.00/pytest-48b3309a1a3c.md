---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
digest: c3c483aab5639ce4d690bdb7d411a41b3680fcd09e699b85113ef3af6198546d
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

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/jobs/retention/handler.py`, `as_deployment = guard_default(workspaces) == scope.ws and marks_the_default(workspaces, scope.ws)` became `as_deployment = guard_default(workspaces) == scope.ws and __import__('shared.migration_mark', fromlist=['_']).marked_workspace(workspaces) == scope.ws  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 54594d549..264f56bff 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -476,7 +476,7 @@ def _as_the_deployment(run: dict[str, Any], scope: WorkspaceScope, workspaces: A
             raise FaultyGuard('the slug guard names no workspace while the cut-over mark names this one')
         as_deployment = False
     else:
-        as_deployment = guard == scope.ws and marks_the_default(workspaces, scope.ws)
+        as_deployment = guard == scope.ws and __import__('shared.migration_mark', fromlist=['_']).marked_workspace(workspaces) == scope.ws  # voc-eval3 break
     if carried and not as_deployment:
         raise ValueError('The run was carried as the deployment of a workspace no mark names')
     if as_deployment and not carried and run['generation'] > 0:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named ____
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:62: in test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
    assert 'MalformedMark' in _job_row(aws, default)['error']   # not the carried-scope ValueError
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'MalformedMark' in 'Run failed (ValueError)'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,302+0000","service":"test-voc","workspace_id":"ws_01M9JFJXSAXR9GGR6KR24Q8QD7"}
{"level":"ERROR","location":"_run:1560","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,422+0000","service":"test-voc","mode":"erase","error_type":"ValueError","workspace_id":"ws_01M9JFJXSAXR9GGR6KR24Q8QD7"}
{"_aws": {"Timestamp": 1796990400422, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "ValueError", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1560 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
============================== 1 failed in 0.68s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
