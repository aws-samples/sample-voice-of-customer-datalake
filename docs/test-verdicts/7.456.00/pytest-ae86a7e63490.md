---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
digest: 02611d904c9fd26fc120f5942ef3bfd7d624fbfffdb8a093643bab3acd0b8b25
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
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

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
```

## Break

In `voc-datalake/lambda/api/users_handler.py`, `if workspace is not None and not is_current_member(workspace.ws, sub):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/users_handler.py b/voc-datalake/lambda/api/users_handler.py
index b3f4a75f8..0b4ddd2d1 100644
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -730,7 +730,7 @@ def _access_subject(workspace: WorkspaceScope | None, name: str) -> str:
 
 def _require_member(workspace: WorkspaceScope | None, sub: str) -> None:
     """A workspace's admin sets access only for one of its members (the one 404 for anyone else)."""
-    if workspace is not None and not is_current_member(workspace.ws, sub):
+    if False:  # voc-eval3 break
         raise NotFoundError(USER_NOT_FOUND)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404 _______
voc-datalake/lambda/api/test/test_users_category_access_workspace.py:116: in test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
    assert status == 404
E   assert 200 == 404
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,510+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274305525468864'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274305525469536'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274305525469872'>","cpu_ms":13.2,"wall_ms":13.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400511,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274305525468864'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
============================== 1 failed in 0.66s ===============================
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

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

`test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
