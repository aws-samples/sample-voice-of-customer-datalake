---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_app_pool_caller_keeps_the_member_path[app-pool]
digest: 47476c7622735414c2b858108b4ee969b82159d248dc6cef347122989da988e6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_app_pool_caller_keeps_the_member_path[app-pool]'
```

## Break

In `voc-datalake/lambda/shared/feature_boards_access.py`, `if viewer.pool == POOL_APP or context is not None:` became `if context is not None:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -185,7 +185,7 @@
     workspace whose members never opened its boards has none for a visitor."""
     # A board-pool caller naming X-Workspace-Id is no member, so request_workspace refused it already: the context
     # arm is a backstop, should a board-pool subject ever hold a membership.
-    if viewer.pool == POOL_APP or context is not None:
+    if context is not None:  # voc-eval3 break
         raise NotFoundError(BOARD_NOT_FOUND)
     workspace = board_page_workspace(event, FAILED_WORKSPACE)
     if workspace is None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_an_app_pool_caller_keeps_the_member_path[app-pool] ____________
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:128: in test_an_app_pool_caller_keeps_the_member_path
    assert call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers=headers, caller=APP_ADA) == (
E   AssertionError: assert (200, {'board...n': '', ...}}) == (404, {'succe...d not found'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,635+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259182487743392'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259182487744400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259182487744736'>","cpu_ms":11.1,"wall_ms":11.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796904000636,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259182487743392'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_app_pool_caller_keeps_the_member_path[app-pool]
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

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

Ada is A's admin, but the public header is the board pool's only: the one 404; she opens A by membership. This case: `app-pool`. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
