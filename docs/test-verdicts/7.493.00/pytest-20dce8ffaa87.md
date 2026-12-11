---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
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

3h, the feedback boards' workspace form, B2b-2 (voc-mp-g's design, voc-lead.md 21:15; on B2b-1, 7.492.00): a workspace's requests are enriched in that workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

the enrich queues the workspace's claimed requests without naming the workspace in the job's message

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_insights_routes.py b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_insights_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
@@ -181,7 +181,7 @@
     waiting = [str(request['request_id']) for request in list_requests(scope.table, workspace=scope.workspace)
                if isinstance(request.get('request_id'), str) and wants_backfill(request)]
     claimed = claim_for_backfill(scope.table, waiting[:MAX_BACKFILL], scope.workspace)
-    queued_ids = queue(claimed, scope.workspace)
+    queued_ids = queue(claimed)  # voc-eval break
     # A job that could not be queued must not hold its requests' lease: the next call retries them.
     taken = set(queued_ids)
     release_claims(scope.table, [request_id for request_id in claimed if request_id not in taken], scope.workspace)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin __
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:137: in test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
    assert enrich.call_args.args[1] == {
E   AssertionError: assert {'engagement_...000000000a1']} == {'engagement_...X2Y4A5B6C7D8'}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Authorization error: Only an administrator can do this","timestamp":"2026-12-11 12:00:00,696+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260655204281248'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260655204281584'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260655204281920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260655204282256'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,696+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260655204281248'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260655204281920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260655204282256'>","cpu_ms":72.7,"wall_ms":72.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400697,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260655204281248'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"post_backfill:189","message":"Feature request enrichment backfill queued","timestamp":"2026-12-11 12:00:00,707+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260655204281248'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260655204281584'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260655204281920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260655204282256'>","queued":1,"waiting":1,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,707+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260655204281248'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260655204281920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260655204282256'>","cpu_ms":10.2,"wall_ms":10.2,"cpu_pct_of_allocation":690.8,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_insights_routes.post_backfill' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_insights_routes.py", line 180, in post_backfill
    scope = _admin_scope()
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_insights_routes.py", line 155, in _admin_scope
    raise AuthorizationError(ADMIN_REQUIRED)
shared.exceptions.AuthorizationError: Only an administrator can do this
INFO     test-voc-api:api.py:486 Authorization error: Only an administrator can do this
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:feature_requests_insights_routes.py:189 Feature request enrichment backfill queued
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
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

============================== 1 passed in 0.78s ===============================
```

## Reasons

- **Tests the item.** The enrich queues a workspaces requests naming it and takes its admin.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the enrich queues the workspace's claimed requests without naming the workspace in the job's message), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
