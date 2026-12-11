---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group
digest: 43033bdcb2810f3cc2fa9c6b410ef65cb47dc716ae5e7f59d27f87296fd9eb09
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h, the feedback boards' workspace form, B2a (voc-mp-g's design, voc-lead.md 21:15 and 00:09): the boards' and requests' routes act in the request's workspace, the engagement API's first routes to.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group
```

## Break

In `voc-datalake/lambda/shared/feature_boards_routes.py`, `scope = _admin_scope()` became `scope = _scope(write=True)  # voc-eval break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_routes.py b/voc-datalake/lambda/shared/feature_boards_routes.py
index 4a45ac956..51889a3bd 100644
--- a/voc-datalake/lambda/shared/feature_boards_routes.py
+++ b/voc-datalake/lambda/shared/feature_boards_routes.py
@@ -79,7 +79,7 @@ def get_boards():
 @tracer.capture_method
 def post_board():
     """Admin: a board from a template (``slug`` from the name when absent); 409 ``slug_taken``."""
-    scope = _admin_scope()
+    scope = _scope(write=True)  # voc-eval break
     values = validate_create(json_object_body(app))
     scope.boards()  # the seeded board first, so a fresh scope never loses the old requests' home
     board = create_board(scope.table, engagement_config.participants_table(), values, scope.viewer.subject,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group _
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:54: in test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group
    assert status == 403
E   assert 201 == 403
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_board:87","message":"Board created","timestamp":"2026-12-11 12:00:00,702+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249204651568032'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='249204651568368'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='249204651568704'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='249204651569040'>","board_id":"brd_21588c10","template":"blank","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,703+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249204651568032'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='249204651568704'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='249204651569040'>","cpu_ms":100.2,"wall_ms":100.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400703,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249204651568032'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:feature_boards_routes.py:87 Board created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group
============================== 1 failed in 0.81s ===============================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

`test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
