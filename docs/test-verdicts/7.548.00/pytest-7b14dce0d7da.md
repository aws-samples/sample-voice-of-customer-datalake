---
item: 7.548.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]
digest: 6b337f1da590d171feb8817b0d6fa601130e58b67ab365914787e307c62f0b5d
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

7.544.00's follow-up (its review's F1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]'
```

## Break

(Refitted to the code as it is now, the same rule: a restart's source read as named, an erasure that reaches the boards never as unlimited.) 7.548.00's fix reverted: its own change to `voc-datalake/lambda/api/settings_handler.py` (commit 3fe4e1720) applied in reverse, so a restart that switches between an unlimited erasure by email and one limited to the boards' own source gets a new id. In my scratch tree at train 44's freeze (3fe4e1720, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index ddd723d64..23b42c1aa 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2851,7 +2851,7 @@ def _restart_source(field: object, source: object) -> str | None:
     boards (shared/feature_requests_raw.py ``erasure_reaches_boards``, the worker's rule too) reads as unlimited, since
     any such erasure re-keys the boards' +1s and so must share their secret."""
     named = source if isinstance(source, str) and source else None
-    return None if erasure_reaches_boards(field, named) else named
+    return named  # voc-eval3 break
 
 
 def _restart_hash(field: str, value: str) -> str:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked] _
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py:37: in test_a_restart_between_unlimited_and_the_boards_keeps_the_id
    assert restarted == stable.FIRST_ID
E   AssertionError: assert 'er_01a264f97885' == 'er_000000000000'
E     
E     - er_000000000000
E     + er_01a264f97885
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"start_erasure_route:2972","message":"Erasure job started","timestamp":"2026-12-11 12:00:00,650+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278917499203136'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278917499203472'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278917449147664'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278917506658864'>","job_id":"er_01a264f97885","field":"email","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,651+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278917499203136'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278917449147664'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278917506658864'>","cpu_ms":6.9,"wall_ms":6.9,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400652,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278917499203136'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:2972 Erasure job started
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]
============================== 1 failed in 0.74s ===============================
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

voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

`test_a_restart_between_unlimited_and_the_boards_keeps_the_id`: as its name says. This case: `unlimited failed, boards asked`. Real path: the erasure route (api/settings_handler.py _continued_erasure) through POST /settings/erasure over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes, here at the freeze (no pre-judge): red with its own change reverted.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
