---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py::test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
digest: 12f029d3d35c5cfcf8dcb56d56f07f606bd7cce857f8b8220c81efc5aa2c167c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py::test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c234f26e2, the carry's base.

## Break

projects: `saved_personas = persona_save.save_persona_items(projects_table, project_id, items, worksp` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2746,7 +2746,7 @@
     """
     items = [item for _pid, _persona, item in persona_items]
     try:
-        saved_personas = persona_save.save_persona_items(projects_table, project_id, items, workspace=workspace)
+        saved_personas = persona_save.save_persona_items(projects_table, project_id, items, workspace=None)
         persona_save.store_persona_count(projects_table, project_id, now, workspace=workspace)
     except persona_save.ProjectNotWritableError:
         _sweep_removed_persona_avatars(project_id, [str(item['persona_id']) for item in items if item.get('avatar_url')],
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py F [100%]
voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py:24: in test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
E   AssertionError: assert ['Ada Moreno', 'Grace Okafor'] == []
E     
E     Left contains 2 more items, first extra item: 'Ada Moreno'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py::test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces save refuses when the workspaces project is gone whatever the deployments holds.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (projects: `saved_personas = persona_save.save_persona_items(projects_table, project_id, items, worksp` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
