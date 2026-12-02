---
item: 7.220.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_the_gather_steps_prompts_hold_the_runs_workspaces_company_context_only
digest: fc4c92b3d2498ad29282354df783c297554344b26d52b62d02f752a1f8bfb9ea
verdict: ACCEPT
evaluator: voc-eval/127
author: voc-mp-e/author
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_the_gather_steps_prompts_hold_the_runs_workspaces_company_context_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

The state machine's gather step builds its prompts in the deployment's scope.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -2343,7 +2343,7 @@
     workspace = event_scope(event)
 
     if step == 'gather':
-        return _build_steps(project_id, job_id, event['doc_config'], workspace=workspace)
+        return _build_steps(project_id, job_id, event['doc_config'], workspace=None)
 
     if step == 'run_step':
         # The gather step stashed the starter's model profile; an older gather wrote none (= no profile).
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py:265: in test_the_gather_steps_prompts_hold_the_runs_workspaces_company_context_only
E   AssertionError: assert (['Deployment'], True) == (['Bramblewood'], False)
E     
E     At index 0 diff: ['Deployment'] != ['Bramblewood']
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_the_gather_steps_prompts_hold_the_runs_workspaces_company_context_only
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The state machine's gather step builds its prompts from its run's workspace's company context only.
- **Real path.** The real document generator (`handle_job`, its gather, run and save steps) over moto's tables, with real company contexts and the real shared grounding; only the model and the memory recall are recorded stubs.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the state machine's gather step builds its prompts in the deployment's scope), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
