---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) `version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/project_validation_routes.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
index 19d61406a..3d82cb542 100644
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -488,7 +488,7 @@ def save_validation_form(project_id: str) -> dict[str, Any]:
     # refused rather than read with the deployment's formula, whose lookup no workspace form has (3h-S7's card). A
     # version M2 moved into default names the formula's id (the one its copied form keeps, 7.422.00): its form's lookup
     # is written only by M3, so its testers' pins reach default only from M3 on (docs/multi-workspace.md, M3).
-    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=workspace)
+    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=None)
     if workspace is not None and not is_pin_form_id(version.get(PIN_FORM_FIELD)):
         raise NotFoundError('This prototype has no feedback form: build a new version of it first')
     form_id = form_id_of(version)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula _
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:296: in test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
    assert (status, answer.get('error')) == (404, 'This prototype has no feedback form: build a new version of it first')
E   AssertionError: assert (404, 'Prototype not found') == (404, 'This p... of it first')
E     
E     At index 1 diff: 'Prototype not found' != 'This prototype has no feedback form: build a new version of it first'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Not found: Prototype not found","timestamp":"2026-12-11 12:00:00,837+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256560528644752'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='256560528645088'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256560528645424'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256560528645760'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,838+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256560528644752'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='256560528645088'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256560528645424'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256560528645760'>","status_code":404,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,839+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256560528644752'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256560528645424'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256560528645760'>","cpu_ms":17.5,"wall_ms":18.2,"cpu_pct_of_allocation":664.6,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400839,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256560528644752'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.project_validation_routes.save_validation_form' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/project_validation_routes.py", line 491, in save_validation_form
    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=None)
  File "<scratch>/voc-datalake/lambda/shared/project_rows.py", line 19, in project_row
    raise NotFoundError(missing)
shared.exceptions.NotFoundError: Prototype not found
INFO     test-voc-api:api.py:486 Not found: Prototype not found
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
============================== 1 failed in 0.94s ===============================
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

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.88s ===============================
```

## Reasons

A workspace version row naming no form of its own (a row no workspace save writes) is the 404 of no feedback form, nothing written: never the deployment's formula's id, whose lookup routes testers to the deployment. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
