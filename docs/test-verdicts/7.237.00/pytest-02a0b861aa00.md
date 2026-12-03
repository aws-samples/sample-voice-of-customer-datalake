---
item: 7.237.00
test: voc-datalake/lambda/research/test/test_research_workspace.py::test_a_model_step_records_its_progress_on_its_runs_job_row[analyze-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
digest: 2dd2b4d2836b667d5097f3201a394d110543ab5476890b4265d0d1c1a204c103
verdict: ACCEPT
evaluator: voc-eval/160
author: voc-mp-e/author
sha: c234f26e2
tree: 401c4335d309520ae78e953acc9a73908da9a932
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Persona generation and research take their workspace: in a workspace, research refuses a request for the board's requests, its no-feedback check reads the workspace's feedback and its methodology the workspace's project; a persona save checks the workspace's project and adding keeps the workspace's personas; every research step, the error step too, records its progress on the workspace's job row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/research/test/test_research_workspace.py::test_a_model_step_records_its_progress_on_its_runs_job_row[analyze-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c234f26e2, the carry's base.

## Break

research_step_handler: `update_job_status(project_id, job_id, 'running', 25, 'preparing_analysis', workspace=works` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/research/research_step_handler.py b/voc-datalake/lambda/research/research_step_handler.py
--- a/voc-datalake/lambda/research/research_step_handler.py
+++ b/voc-datalake/lambda/research/research_step_handler.py
@@ -606,7 +606,7 @@
     research_question = config.get('question', 'What are the main customer pain points?')
 
     logger.info(f"Starting analysis for job {job_id}")
-    update_job_status(project_id, job_id, 'running', 25, 'preparing_analysis', workspace=workspace)
+    update_job_status(project_id, job_id, 'running', 25, 'preparing_analysis', workspace=None)
 
     inference = _step_inference('data_analysis', config)
     inference['system_prompt'] = with_guidance(inference['system_prompt'], grounding)
```

## Red

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py F           [100%]
voc-datalake/lambda/research/test/test_research_workspace.py:121: in test_a_model_step_records_its_progress_on_its_runs_job_row
E   AssertionError: assert {'status': {N...Y4A5B6C7D8')}} == {'status': {W...Y4A5B6C7D8')}}
E     
E     Differing items:
E     {'status': {None, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}} != {'status': {WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/research/test/test_research_workspace.py::test_a_model_step_records_its_progress_on_its_runs_job_row[analyze-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `research_step_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A model step records its progress on its runs job row.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (research_step_handler: `update_job_status(project_id, job_id, 'running', 25, 'preparing_analysis', workspace=works` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
