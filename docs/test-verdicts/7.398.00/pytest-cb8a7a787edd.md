---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
digest: 58b4ca2ccb77d4b6a30a60442d95442a45622353838dc0eb860c829f6a553346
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

The Validate step's testers' card is saved in its workspace (3h-S7's card, docs/multi-workspace.md's project plan), and with it the projects API has no route left in NOT_YET: every project route acts…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
```

## Break

`rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=workspace))` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
index d79e90079..9856266cb 100644
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -357,7 +357,7 @@ def public_card(form: Mapping[str, Any]) -> dict[str, Any]:
 def revisions_of(table: Any, form_id: str, *, workspace: WorkspaceScope | None) -> dict[int, dict[str, Any]]:
     """The form's earlier revisions' definitions by number (its ``FORMREV#`` snapshots, in ``workspace``'s forms
     partition)."""
-    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=workspace))
+    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=None))
                               & Key('sk').begins_with(f'{fv2.REVISION_PREFIX}{form_id}#')})
     out: dict[int, dict[str, Any]] = {}
     for row in rows:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_members_view_sums_their_answers_over_their_forms_own_revisions _____
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:328: in test_a_members_view_sums_their_answers_over_their_forms_own_revisions
    assert summary.call_args.args[2] == expected
E   AssertionError: assert {1: {'languag..., ...}], ...}} == {1: {'languag..., ...}], ...}}
E     
E     Differing items:
E     {1: {'language': 'fr', 'languages': ['en'], 'welcome': {'enabled': True, 'title': {'en': 'Prototype feedback'}, 'descr...: [{'id': 'q_text', 'type': 'open_text', 'headline': {'en': 'What should change here?'}, 'required': True, ...}], ...}} != {1: {'language': 'en', 'languages': ['en'], 'welcome': {'enabled': True, 'title': {'en': 'Prototype feedback'}, 'descr...: [{'id': 'q_text', 'type': 'open_text', 'headline': {'en': 'What should change here?'}, 'required': True, ...}], ...}}
E     Left contains 1 more item:
E     {2: {'endings': [{'id': 'end_thanks',
E                  ...
E     
E     ...Full output truncated, use '-vv' to show
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,758+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265162434922880'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='265162434927584'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265162434927920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265162434928256'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,758+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265162434922880'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265162434927920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265162434928256'>","cpu_ms":59.7,"wall_ms":59.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400759,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265162434922880'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,796+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265162434922880'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='265162434927584'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265162434927920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265162434928256'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,796+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265162434922880'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265162434927920'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265162434928256'>","cpu_ms":29.7,"wall_ms":29.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
============================== 1 failed in 0.90s ===============================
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

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

The view's results read A's form's earlier revisions in A's forms partition: A's snapshot of revision 1, never the deployment's partition's snapshots under the same form id (an other-language twin of revision 1 and a revision 2 only it holds; red with ``revisions_of`` read, or called, in the deployment's partition). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
