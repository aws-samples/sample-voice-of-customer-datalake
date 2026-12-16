---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
digest: 5bc412bc09beea0e0178611c300cce97d0c0e1b33280fdf0290169a12b94a970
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
@@ -500,7 +500,7 @@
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

```
____ test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named ____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:62: in test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
    assert 'MalformedMark' in _job_row(aws, default)['error']   # not the carried-scope ValueError
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'MalformedMark' in 'Run failed (ValueError)'
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
============================== 1 failed in 0.40s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
