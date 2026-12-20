---
item: 7.220.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_replayed_save_completes_its_runs_own_job_row
digest: fb27c5756c8524e917663d6dd9415f789fbe8adf63542f2f723e357de0e46344
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_replayed_save_completes_its_runs_own_job_row
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The state machine's save step saves and completes in the deployment's scope.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -2422,7 +2422,7 @@
         return _assemble_and_save(
             project_id, job_id,
             event['doc_type'], event['title'], event['feature_idea'],
-            event['num_steps'], workspace=workspace,
+            event['num_steps'], workspace=None,
         )
 
     raise ValueError(f"Unknown step: {step}")
```

## Red

```
_____________ test_a_replayed_save_completes_its_runs_own_job_row ______________
<scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py:210: in test_a_replayed_save_completes_its_runs_own_job_row
    assert stores.scopes() == {'allocation': {WorkspaceScope(WS)}, 'status': {WorkspaceScope(WS)}}
E   AssertionError: assert {'allocation'...atus': {None}} == {'allocation'...Y4A5B6C7D8')}}
E     
E     Differing items:
E     {'status': {None}} != {'status': {WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}}
E     {'allocation': {None}} != {'allocation': {WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_replayed_save_completes_its_runs_own_job_row
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_replayed_save_completes_its_runs_own_job_row
============================== 1 passed in 1.51s ===============================
```

```
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

## Reasons

- **Tests the item.** A replayed save completes its run's own job row.
- **Real path.** The real document generator (`handle_job`, its gather, run and save steps) over moto's tables, with real company contexts and the real shared grounding; only the model and the memory recall are recorded stubs.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the state machine's save step saves and completes in the deployment's scope), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.220.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.220.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
