---
item: 7.519.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_failed_read_of_the_mark_is_a_500_with_nothing_written
digest: adad282470501ae9919712d24ff1f7584c7e9075137135eb33812793852d4955
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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

3h-M4: a hard delete of the workspace M3-4's mark names is refused until M4's cleanup has ended (voc-mp-d's 7.509.00 follow-up, its 16:40 notes).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_failed_read_of_the_mark_is_a_500_with_nothing_written
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `named = migration_mark.mark_names(workspaces)` became `try:  # voc-eval3 break; named = migration_mark.mark_names(workspaces); except migration_mark.MalformedMark:; raise; except Exception:; named = None`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -195,7 +195,12 @@
     try:
         # The strict reader every fail-closed reader shares (shared/migration_mark.py, 7.483.00): one rule of a
         # well-formed mark.
-        named = migration_mark.mark_names(workspaces)
+        try:  # voc-eval3 break
+            named = migration_mark.mark_names(workspaces)
+        except migration_mark.MalformedMark:
+            raise
+        except Exception:
+            named = None
     except migration_mark.MalformedMark:
         raise ConflictError(MARK_UNREADABLE) from None
     if named is not None and named == ws:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_failed_read_of_the_mark_is_a_500_with_nothing_written _________
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py:292: in test_a_failed_read_of_the_mark_is_a_500_with_nothing_written
    assert _call(world, lambda_context)[0] == 500
E   assert 202 == 500
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"request_delete:409","message":"Workspace delete requested","timestamp":"2026-12-11 12:00:00,537+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271500115701984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271500115702320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271500115702656'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271500115702992'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,538+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271500115701984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271500115702656'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271500115702992'>","cpu_ms":16.9,"wall_ms":16.9,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400538,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271500115701984'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:workspace_deletes.py:409 Workspace delete requested
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_failed_read_of_the_mark_is_a_500_with_nothing_written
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

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

`test_a_failed_read_of_the_mark_is_a_500_with_nothing_written`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py and the strict mark reader) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
