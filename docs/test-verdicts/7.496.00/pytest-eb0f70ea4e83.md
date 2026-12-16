---
item: 7.496.00
test: voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs
digest: cb77fe77bf65033537e6b4cb9319012e197b6f745ff185bd9cb5c16f06c8fb3b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `(nothing)` became `if workspaces is not None:  # voc-eval3 break; mark_names_without_a_guard(workspaces)`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -479,6 +479,8 @@
     carried = run.get(AS_DEPLOYMENT_OF)
     if carried is not None and carried != scope.ws:
         raise ValueError("The run's carried scope names another workspace than its job")
+    if workspaces is not None:  # voc-eval3 break
+        mark_names_without_a_guard(workspaces)
     if str(run.get('field')) not in REVERSE_REACH_FIELDS or workspaces is None:
         if carried is not None:
             raise ValueError('The run was carried as the deployment for a field that never runs so')
```

## Red

```
______ test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs _______
<scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py:68: in test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs
    assert result['status'] == 'completed'   # its own walk reads neither row
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'failed' == 'completed'
E     
E     - completed
E     + failed
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_and_mark_fault_erasure.py::test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
