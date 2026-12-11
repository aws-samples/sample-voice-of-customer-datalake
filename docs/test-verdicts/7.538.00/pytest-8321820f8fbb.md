---
item: 7.538.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]
digest: 2377a7cea401dc502b372330537bed53bb123d616fdc9f76d421fcdbdd7b087b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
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

A stable erasure id that a restart reuses, and the re-key secret in a row of its own that lives at most 30 days past its last use (decided 2026-12-10).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]'
```

## Break

(Refitted to the code as it is now, the same rule: a job from before 7.538.00 (no erasure_id) gives a restart nothing to carry.) gives a restart nothing to carry.) 7.538.00's fix reverted: its own change to the six production files (api/settings_handler.py, jobs/retention/boards.py, handler.py, runs.py, shared/retention.py, scripts/workspaces/migration_feature_boards.py; commit 37139a4a8) applied in reverse, so a restart keys under a new id and the secret lives on the job row again. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index ddd723d64..dc1178439 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2880,7 +2880,7 @@ def _continued_erasure(request: ErasureRequest, context: WorkspaceContext | None
             continue
         if job.get('status') != 'failed':
             return None
-        carried = job.get('erasure_id') or job.get('job_id')
+        carried = job.get('erasure_id')  # voc-eval3 break
         return carried if isinstance(carried, str) and ERASURE_ID_RE.match(carried) else None
     return None
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ TestARestart.test_of_a_job_from_before_takes_that_jobs_own_id[deployment] ___
voc-datalake/lambda/api/test/test_erasure_stable_id.py:63: in test_of_a_job_from_before_takes_that_jobs_own_id
    assert _started(route, ws, EMAIL)['erasure_id'] == FAILED_ID
E   AssertionError: assert 'er_01a264f9789a' == 'er_000000000001'
E     
E     - er_000000000001
E     + er_01a264f9789a
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"start_erasure_route:2972","message":"Erasure job started","timestamp":"2026-12-11 12:00:00,671+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256673613033024'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='256673613033360'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256673559913744'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256673619522096'>","job_id":"er_01a264f9789a","field":"email","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,672+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256673613033024'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256673559913744'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256673619522096'>","cpu_ms":7.2,"wall_ms":7.2,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400673,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256673613033024'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:2972 Erasure job started
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.71s ===============================
```

## Reasons

`test_of_a_job_from_before_takes_that_jobs_own_id`: as its name says. This case: `deployment`. Real path: the erasure route (api/settings_handler.py) and voc-retention's job (jobs/retention/runs.py take_rekey_key, spend_rekey_key, handler.py) through their handlers over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (38 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
