---
item: 7.220.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_prd_through_the_state_machine_names_the_workspace_in_its_input
digest: 67b01f7d2ac209a563bec0c85c2a59381b9a6bd9a09b173556fa1992a4b19144
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Pursue and the document generator take the workspace (3h S8-4): a workspace's PRD, PR/FAQ and product report start their job in the request's scope and run there, on the direct path and every Step Functions step: the project's partition, its feedback window and labels, its product context, the document's listing and save and the job row are the workspace's; the grounding is that workspace's own company context (none when it has none) with no memory recalled; the feedback boards' requests are refused in a workspace (the route answers 400, the generator skips them); the deployment's documents are grounded as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_prd_through_the_state_machine_names_the_workspace_in_its_input
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The state machine's input names no workspace (the job event's scope not added).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1498,7 +1498,7 @@
         boto3.client('stepfunctions').start_execution(
             stateMachineArn=state_machine_arn,
             name=job_id,
-            input=json.dumps(_job_event({'job_id': job_id, 'project_id': project_id, 'doc_config': doc_config}))
+            input=json.dumps({'job_id': job_id, 'project_id': project_id, 'doc_config': doc_config})
         )
     else:
         invoke_lambda_async(DOCUMENT_GENERATOR_FUNCTION, _job_event({
```

## Red

```
____ test_a_prd_through_the_state_machine_names_the_workspace_in_its_input _____
<scratch>/voc-datalake/lambda/api/test/test_generator_routes_workspace.py:298: in test_a_prd_through_the_state_machine_names_the_workspace_in_its_input
    assert (started['name'], machine_input.get('workspace_id'), machine_input['doc_config']['doc_type']) == (
E   AssertionError: assert ('job_7fe3f61..., None, 'prd') == ('job_7fe3f61...6C7D8', 'prd')
E     
E     At index 1 diff: None != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_prd_through_the_state_machine_names_the_workspace_in_its_input
============================== 1 failed in 2.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_prd_through_the_state_machine_names_the_workspace_in_its_input
============================== 1 passed in 2.31s ===============================
```

```
============================== 1 passed in 2.29s ===============================
```

```
============================== 1 passed in 2.40s ===============================
```

## Reasons

- **Tests the item.** A PRD started through the state machine names the workspace in its input.
- **Real path.** The real Projects API handler over the suite's moto world, its signed-in callers and request scopes.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the state machine's input names no workspace (the job event's scope not added)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.220.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
