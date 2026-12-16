---
item: 7.496.00
test: voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
digest: 2c500ee657a1b30440be1c4be8c3de138e625b2d7798870a468cef7f45ea4b62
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `if mark_names_without_a_guard(workspaces) == scope.ws:` became `if False:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -496,7 +496,7 @@
         # is not concerned. The mark is read strictly here (voc-lead's carry review): a malformed one as well is the
         # double fault (GuardAndMarkFaulty), where nothing tells which workspace is default, so every job by these
         # fields stops, named, rather than one of them walking default only
-        if mark_names_without_a_guard(workspaces) == scope.ws:
+        if False:  # voc-eval3 break
             raise FaultyGuard('the slug guard names no workspace while the cut-over mark names this one')
         as_deployment = False
     else:
```

## Red

```
_ test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py:59: in test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
    _defaults_own_job_under_a_broken_guard_fails(aws, worker_context, writes_open=False)
<scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py:51: in _defaults_own_job_under_a_broken_guard_fails
    assert result['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
============================== 1 failed in 1.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

## Reasons

The reverse reach (7.469.00's ``_as_the_deployment``): with no guard naming a workspace while the mark names default, default's job by name would walk default only and miss the deployment's originals; it stops, named. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
