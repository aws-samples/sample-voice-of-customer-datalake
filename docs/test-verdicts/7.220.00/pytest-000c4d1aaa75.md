---
item: 7.220.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory
digest: 56dc8ed5f8b66b2881e9b26fa114ec0d23eead4a66402ae44780371a4cdd2785
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The document's grounding is the deployment's (company context and memory).

```diff
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -219,1 +219,1 @@
-    grounding = _document_grounding(doc_config, workspace=workspace)
+    grounding = _document_grounding(doc_config, workspace=None)
```

## Red

```
___ test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory ___
<scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py:252: in test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory
    assert _visions(text) == ['Alderbrook']
E   AssertionError: assert ['Deployment'] == ['Alderbrook']
E     
E     At index 0 diff: 'Deployment' != 'Alderbrook'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory
============================== 1 failed in 1.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

## Reasons

- **Tests the item.** A workspace's PRD prompt holds its own company context and no memory.
- **Real path.** The real document generator (`handle_job`, its gather, run and save steps) over moto's tables, with real company contexts and the real shared grounding; only the model and the memory recall are recorded stubs.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the document's grounding is the deployment's (company context and memory)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.220.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.220.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at 243444ff4: the Break above is the earlier one's rule on the code as 7.617.00 (W1a, and the document generator's paging) left it (the same rule (the document's grounding read as the deployment's), on the line as it stands now: the lines around it changed in 7.617.00, so the old hunk's context no longer matched); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
