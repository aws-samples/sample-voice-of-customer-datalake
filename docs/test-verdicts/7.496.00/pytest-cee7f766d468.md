---
item: 7.496.00
test: voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
digest: 1a0cead433b144f41a2f9c1b905ab80612f60056ca9c045d1a3e730a39ba195e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
```

## Break

In `voc-datalake/lambda/shared/migration_mark.py`, `what_to_do: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "` became `what_to_do_unused: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/migration_mark.py b/voc-datalake/lambda/shared/migration_mark.py
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -56,7 +56,7 @@
     removed alone would leave a frozen, active default no erasure reaches). A ``MalformedMark``, so every reader that
     stops on one stops on it."""
 
-    what_to_do: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "
+    what_to_do_unused: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "  # voc-eval3 break
                                  "while the deployment's cut-over (its freeze or its mark) stands: ask the operator "
                                  "running the cut-over to restore its workspace_id to default's id (M2's create-default "
                                  'run record, MIGRATION#runs), leaving any mark as it is, then run the job again')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it _
voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py:37: in test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
    assert MalformedMark.what_to_do not in job['error']   # never the mark's text: correcting the mark cannot fix this
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert 'the deploym...he job again' not in 'Run failed ...he job again'
E     
E     "the deployment's c...n run the job again" is contained here:
E       Run failed (FaultyGuard): the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator running the cut-over to correct it (MIGRATION#mark in voc-workspaces, to name the guard's workspace; no run of M3 rewrites a mark, and removing it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,300+0000","service":"test-voc","workspace_id":"ws_01M9JFJXS9R1A82RAGESSMMMYH"}
{"level":"ERROR","location":"_run:1560","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,398+0000","service":"test-voc","mode":"erase","error_type":"FaultyGuard","workspace_id":"DEPLOYMENT"}
{"_aws": {"Timestamp": 1796990400399, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "FaultyGuard", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1560 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
============================== 1 failed in 0.51s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
