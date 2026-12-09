---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
digest: fba08bd70c640f9f052bfb0921da6d28f688b95860f2691a2b22acc189baf672
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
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

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin, MalformedMark)) else None` became `what_to_do = type(e).what_to_do if isinstance(e, registries.NeedsAnAdmin) else None  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1478,7 +1478,7 @@
     except (*_AWS_ERRORS, ValueError, RuntimeError) as e:
         failure = type(e).__name__
         # An admin's next steps (7.93.00): the class's own fixed text, never the exception's message.
-        what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin, MalformedMark)) else None
+        what_to_do = type(e).what_to_do if isinstance(e, registries.NeedsAnAdmin) else None  # voc-eval3 break
     except Exception as e:
         # Unexpected (round 2, R2-2): counted by the alarm too, its lineage owed, then raised as before.
         registries.emit(registries.FAILED_METRIC, type(e).__name__)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do _
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:34: in test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
    assert MalformedMark.what_to_do in job['error']   # the fixed text: ask the operator to correct the mark, then run it again
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert "the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator runni...emoving it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again" in 'Run failed (MalformedMark)'
E    +  where "the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator runni...emoving it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again" = MalformedMark.what_to_do
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,276+0000","service":"test-voc","workspace_id":"ws_01M9DASFRHT6G2KF101G86KDPV"}
{"level":"ERROR","location":"_run:1514","message":"Retention run failed","timestamp":"2026-12-09 12:00:00,372+0000","service":"test-voc","mode":"erase","error_type":"MalformedMark","workspace_id":"DEPLOYMENT"}
{"_aws": {"Timestamp": 1796817600373, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "MalformedMark", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1514 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
============================== 1 failed in 0.48s ===============================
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

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
