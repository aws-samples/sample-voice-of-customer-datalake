---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]'
```

## Break

`shows_card = _shows_card(project_id, version, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/project_validation_routes.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
index e6947273f..35b5961a9 100644
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -490,7 +490,7 @@ def save_validation_form(project_id: str) -> dict[str, Any]:
     if workspace is not None and not is_pin_form_id(version.get(PIN_FORM_FIELD)):
         raise NotFoundError('This prototype has no feedback form: build a new version of it first')
     form_id = form_id_of(version)
-    shows_card = _shows_card(project_id, version, workspace=workspace)
+    shows_card = _shows_card(project_id, version, workspace=None)
     forms = _forms()
     card: dict[str, Any] = {}
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A] _
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:342: in test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object
    assert _block(world, WS_A, P_A).get('card_in_prototype') is (marked == 'A')
E   AssertionError: assert False is ('A' == 'A'
E    +  where False = <built-in method get of dict object at 0xf90eb751fbc0>('card_in_prototype')
E    +    where <built-in method get of dict object at 0xf90eb751fbc0> = {'criteria': [{'id': 'c000001', 'text': 'alderbrook criterion', 'target': 4}], 'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'revision': 2, 'prototype_document_id': 'proto_1', ...}.get
E    +      where {'criteria': [{'id': 'c000001', 'text': 'alderbrook criterion', 'target': 4}], 'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'revision': 2, 'prototype_document_id': 'proto_1', ...} = _block(<test_jobs_workspace.JobWorld object at 0xf90eb74dd940>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'proj_20261128090000_aaaa0000')
E     
E       A)
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,765+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273841600192464'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273841600193472'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273841600193136'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273841600193808'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,766+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273841600192464'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273841600193136'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273841600193808'>","cpu_ms":39.5,"wall_ms":39.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400766,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273841600192464'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]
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

============================== 1 passed in 0.80s ===============================
```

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

============================== 1 passed in 0.84s ===============================
```

## Reasons

Whether the card is drawn in the prototype (``card_in_prototype``) is read off A's version's own object under A's prefix, never the deployment's object under the same ids: only the marked one holds the card widget's marker (red with ``_shows_card`` reading the deployment's object). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
