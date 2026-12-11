---
item: 7.492.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_in_a_workspace_read_its_own_requests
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

3h, the feedback boards' workspace form, B2b-1 (voc-mp-g's design, voc-lead.md 21:15; on B4a, 7.491.00): a board's insights and the search act in the request's workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_in_a_workspace_read_its_own_requests
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

a named board's insights list the deployment's requests of that board id: label and count still match, but top's title is 'before workspaces offline mode' in A

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_insights_routes.py b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_insights_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
@@ -130,7 +130,7 @@
     """``(the named board or None, its requests / every visible board's)``, newest first, bounded."""
     if ref:
         board = scope.board(ref)
-        return board, requests_of_board(scope.table, str(board['board_id']), workspace=scope.workspace)
+        return board, requests_of_board(scope.table, str(board['board_id']), workspace=None)  # voc-eval break
     visible = {str(board['board_id']) for board in scope.boards()}
     return None, [request for request in list_requests(scope.table, workspace=scope.workspace)
                   if board_id_of(request) in visible]
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_insights_and_search_in_a_workspace_read_its_own_requests _________
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:153: in test_insights_and_search_in_a_workspace_read_its_own_requests
    assert [row['title'] for row in insights['top']] == [f'{mark} offline mode']
E   AssertionError: assert ['before work...offline mode'] == ['alderbrook offline mode']
E     
E     At index 0 diff: 'before workspaces offline mode' != 'alderbrook offline mode'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,702+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='246812517051296'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='246812517051968'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='246812517052304'>","cpu_ms":91.0,"wall_ms":91.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400703,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='246812517051296'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_in_a_workspace_read_its_own_requests
============================== 1 failed in 0.80s ===============================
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

============================== 1 passed in 0.79s ===============================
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

- **Tests the item.** Insights and search in a workspace read its own requests.
- **Real path.** The real board insights and search routes (lambda/shared/feature_requests_insights_routes.py, feature_request_evidence.py) through the API handler against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a named board's insights list the deployment's requests of that board id: label and count still match, but top's title is 'before workspaces offline mode' in A), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.492.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
