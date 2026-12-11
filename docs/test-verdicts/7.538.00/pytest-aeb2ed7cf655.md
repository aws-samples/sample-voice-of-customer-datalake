---
item: 7.538.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id.py::test_a_failure_in_another_scope_is_not_carried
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_erasure_stable_id.py::test_a_failure_in_another_scope_is_not_carried
```

## Break

(Refitted to the code as it is now, the same rule: a restart's lookup reads the deployment's jobs whatever the scope.) 7.538.00's fix reverted: its own change to the six production files (api/settings_handler.py, jobs/retention/boards.py, handler.py, runs.py, shared/retention.py, scripts/workspaces/migration_feature_boards.py; commit 37139a4a8) applied in reverse, so a restart keys under a new id and the secret lives on the job row again. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index ddd723d64..6c4ca800d 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2872,7 +2872,7 @@ def _continued_erasure(request: ErasureRequest, context: WorkspaceContext | None
     # typed now, or lower-cased.
     hashes = {lowered, sha256_hex(request.value)}
     source = _restart_source(request.field, request.source)
-    for job in listed_jobs(_configured_table(), context, MAX_LISTED_ERASURE_JOBS):
+    for job in listed_jobs(_configured_table(), None, MAX_LISTED_ERASURE_JOBS):  # voc-eval3 break
         restart_hash = job.get('restart_hash')
         same_value = restart_hash == lowered if restart_hash is not None else job.get('value_hash') in hashes
         if not same_value or (job.get('field'), _restart_source(job.get('field'), job.get('source'))) != (
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________________ test_a_failure_in_another_scope_is_not_carried ________________
voc-datalake/lambda/api/test/test_erasure_stable_id.py:107: in test_a_failure_in_another_scope_is_not_carried
    assert job['erasure_id'] == job['job_id']
E   AssertionError: assert 'er_000000000000' == 'er_01a264f9788f'
E     
E     - er_01a264f9788f
E     + er_000000000000
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"start_erasure_route:2972","message":"Erasure job started","timestamp":"2026-12-11 12:00:00,661+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275437663170112'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='275437663170448'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='275437610099984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='275437669593648'>","job_id":"er_01a264f9788f","field":"email","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,662+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275437663170112'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='275437610099984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='275437669593648'>","cpu_ms":11.5,"wall_ms":11.5,"cpu_pct_of_allocation":691.1,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400662,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275437663170112'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:2972 Erasure job started
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id.py::test_a_failure_in_another_scope_is_not_carried
============================== 1 failed in 0.75s ===============================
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

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_a_failure_in_another_scope_is_not_carried`: as its name says. Real path: the erasure route (api/settings_handler.py) and voc-retention's job (jobs/retention/runs.py take_rekey_key, spend_rekey_key, handler.py) through their handlers over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (38 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
