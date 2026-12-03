---
item: 7.237.00
test: voc-datalake/lambda/research/test/test_research_step_status_workspace.py::test_the_synthesis_and_validation_steps_record_their_progress_on_the_workspaces_job_row
digest: 00d2c3d822e4d197081bca64af50a584830aa42c2030385195237049350bf1e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/research/test/test_research_step_status_workspace.py::test_the_synthesis_and_validation_steps_record_their_progress_on_the_workspaces_job_row
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c234f26e2, the carry's base.

## Break

research_step_handler: `update_job_status(project_id, job_id, 'running', 50, 'preparing_synthesis', workspace=work` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/research/research_step_handler.py b/voc-datalake/lambda/research/research_step_handler.py
--- a/voc-datalake/lambda/research/research_step_handler.py
+++ b/voc-datalake/lambda/research/research_step_handler.py
@@ -666,7 +666,7 @@
     config = event.get('research_config', {})
 
     logger.info(f"Synthesizing findings for job {job_id}")
-    update_job_status(project_id, job_id, 'running', 50, 'preparing_synthesis', workspace=workspace)
+    update_job_status(project_id, job_id, 'running', 50, 'preparing_synthesis', workspace=None)
 
     inference = _step_inference('synthesis', config)
     grounding = _grounding_for(event)
```

## Red

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_status_workspace.py F [100%]
voc-datalake/lambda/research/test/test_research_step_status_workspace.py:22: in test_the_synthesis_and_validation_steps_record_their_progress_on_the_workspaces_job_row
E   AssertionError: assert {'synthesize'...A5B6C7D8')}})} == {'synthesize'...A5B6C7D8')}})}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'synthesize': (['MODEL TEXT'], {'status': {None, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}})} != {'synthesize': (['MODEL TEXT'], {'status': {WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}})}
E     Use -v to get more diff
FAILED voc-datalake/lambda/research/test/test_research_step_status_workspace.py::test_the_synthesis_and_validation_steps_record_their_progress_on_the_workspaces_job_row
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `research_step_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_status_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_status_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_status_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The synthesis and validation steps record their progress on the workspaces job row.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (research_step_handler: `update_job_status(project_id, job_id, 'running', 50, 'preparing_synthesis', workspace=work` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
