---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
```

## Break

`return {'pk': pin_forms_pk(workspace=workspace), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
index d79e90079..285cc7267 100644
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -179,7 +179,7 @@ def form_key(form_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str
 
 
 def revision_key(form_id: str, revision: int, *, workspace: WorkspaceScope | None) -> dict[str, str]:
-    return {'pk': pin_forms_pk(workspace=workspace), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}
+    return {'pk': pin_forms_pk(workspace=None), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}
 
 
 def read_pin_form(table: Any, form_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace __
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:255: in test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
    assert world.world.aggregates.get_item(
E   AssertionError: assert {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revision': Decimal('1'), ...} is None
E    +  where {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revision': Decimal('1'), ...} = <built-in method get of dict object at 0xe463d9cba540>('Item')
E    +    where <built-in method get of dict object at 0xe463d9cba540> = {'Item': {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revisi...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revisi...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001'})
E    +        where get_item = dynamodb.Table(name='aggregates').get_item
E    +          where dynamodb.Table(name='aggregates') = World(call=<function world.<locals>.call at 0xe463da019170>, projects=dynamodb.Table(name='projects'), aggregates=dyna..., s3=<botocore.client.S3 object at 0xe463dabd5fd0>, invoke=<MagicMock name='invoke_lambda_async' id='251117562338608'>).aggregates
E    +            where World(call=<function world.<locals>.call at 0xe463da019170>, projects=dynamodb.Table(name='projects'), aggregates=dyna..., s3=<botocore.client.S3 object at 0xe463dabd5fd0>, invoke=<MagicMock name='invoke_lambda_async' id='251117562338608'>) = <test_jobs_workspace.JobWorld object at 0xe463d9fbd940>.world
E    +        and   {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001'} = <function revision_key at 0xe463de1f2f00>('pf_4f8090a585b747cb', 1, workspace=None)
E    +          where <function revision_key at 0xe463de1f2f00> = <module 'shared.prototype_validation' from '<scratch>/voc-datalake/lambda/shared/prototype_validation.py'>.revision_key
E    +            where <module 'shared.prototype_validation' from '<scratch>/voc-datalake/lambda/shared/prototype_validation.py'> = routes.proto
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,760+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251117510052224'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251117510056928'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251117510057264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251117510057600'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,761+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251117510052224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251117510057264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251117510057600'>","cpu_ms":50.5,"wall_ms":50.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400761,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251117510052224'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
============================== 1 failed in 0.87s ===============================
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

============================== 1 passed in 0.82s ===============================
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

============================== 1 passed in 0.85s ===============================
```

## Reasons

3h-S7's card: A's tasks go on A's version's own form, in A's forms partition (its questions and open), the block names that form, and the deployment's form of the same document id is left as it was (red with the deployment's formula's id or partition). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
