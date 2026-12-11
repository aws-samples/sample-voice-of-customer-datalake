---
item: 7.496.00
test: voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_after_writes_open_the_double_fault_still_stops_every_erasure_by_name
digest: be1a269abde99c8726948bb18a1cb62ef0aa84ef3f25ae92939850e4a3a4e310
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

3h-M3, the cut-over: under M3's freeze, a slug guard row that names no workspace stops a deployment erasure, named, instead of letting it miss default's copies (7.483.00's review F-1 and S-1; voc-lead's 13:3x decision…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_after_writes_open_the_double_fault_still_stops_every_erasure_by_name
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `if mark_names_without_a_guard(workspaces) == scope.ws:` became `if True:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -472,7 +472,7 @@
         # is not concerned. The mark is read strictly here (voc-lead's carry review): a malformed one as well is the
         # double fault (GuardAndMarkFaulty), where nothing tells which workspace is default, so every job by these
         # fields stops, named, rather than one of them walking default only
-        if mark_names_without_a_guard(workspaces) == scope.ws:
+        if True:  # voc-eval3 break
             raise FaultyGuard('the slug guard names no workspace while the cut-over mark names this one')
         as_deployment = False
     else:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_after_writes_open_the_double_fault_still_stops_every_erasure_by_name ___
voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py:62: in test_after_writes_open_the_double_fault_still_stops_every_erasure_by_name
    _each_job_by_name_fails_naming_both(aws, worker_context, WS, default)
voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py:43: in _each_job_by_name_fails_naming_both
    _failed_naming_both(_job_row(aws, ws)['error'])
voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py:34: in _failed_naming_both
    assert 'GuardAndMarkFaulty' in error
E   assert 'GuardAndMarkFaulty' in "Run failed (FaultyGuard): the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace while t...id to default's id (M2's create-default run record, MIGRATION#runs), leaving any mark as it is, then run the job again"
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,279+0000","service":"test-voc","workspace_id":"ws_01M9JFJXRMN7SFKK45TM58618Z"}
{"level":"ERROR","location":"_run:1560","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,351+0000","service":"test-voc","mode":"erase","error_type":"DeploymentMoved","workspace_id":"DEPLOYMENT"}
{"_aws": {"Timestamp": 1796990400351, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "DeploymentMoved", "RetentionRunFailed": 1}
{"level":"ERROR","location":"_run:1560","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,367+0000","service":"test-voc","mode":"erase","error_type":"FaultyGuard","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws": {"Timestamp": 1796990400367, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "FaultyGuard", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1560 Retention run failed
ERROR    test-voc:handler.py:1560 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_after_writes_open_the_double_fault_still_stops_every_erasure_by_name
============================== 1 failed in 0.47s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py . [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py . [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

The reverse reach runs past the opening (until M4's cleanup) and reads the mark whatever the freeze says: with the freeze lifted, the jobs by name still stop, named; the deployment's own erasure is refused as moved. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
