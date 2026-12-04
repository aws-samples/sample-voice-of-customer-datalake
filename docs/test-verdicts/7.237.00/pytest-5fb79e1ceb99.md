---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py::test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
digest: 0d26df8d20467ec84d128641a0bef03f7dcd63497fcff253f06a47ccec3ea085
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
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
@@ -2744,7 +2744,7 @@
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
_ test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds _
<scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py:24: in test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
    assert [name for name in NEW_NAMES if name in stores.personas(WS)] == []
E   AssertionError: assert ['Ada Moreno', 'Grace Okafor'] == []
E     
E     Left contains 2 more items, first extra item: 'Ada Moreno'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py::test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_save_workspace.py::test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **Tests the item.** A workspaces save refuses when the workspaces project is gone whatever the deployments holds.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (projects: `saved_personas = persona_save.save_persona_items(projects_table, project_id, items, worksp` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
