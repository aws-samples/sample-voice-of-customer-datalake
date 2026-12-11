---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspace_project_deleted_during_the_model_calls_ends_not_writable_and_writes_no_persona[True]
digest: 1cc83dd2bb80959b6295c832e99ba718dcc86e497e5379f2ac2d8d0cd9b3cb94
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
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

Persona generation and research take their workspace (3h-S8, part 5b), with the seam on: the routes start a member's job in their workspace and name it in the work, check and read that workspace's feedback, refuse board requests there; the generator and the research steps read and write that workspace's keys only (the personas, their names to avoid, the replace and its audit, the report, the job status), make no avatars there yet, never read the boards, and ground on the deployment's memories only; NOT_YET is emptied for the slice.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspace_project_deleted_during_the_model_calls_ends_not_writable_and_writes_no_persona[True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

projects: `persona_save.require_writable_project(projects_table, project_id, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3024,7 +3024,7 @@
 
         if generate_avatars and persona_items:
             # The avatars are the billed tail: none for a project deleted during the model calls.
-            persona_save.require_writable_project(projects_table, project_id, workspace=workspace)
+            persona_save.require_writable_project(projects_table, project_id, workspace=None)
             _attach_avatars(project_id, persona_items, update_progress, workspace=workspace)
 
         saved_personas = _save_personas(project_id, persona_items, now, workspace=workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py F [100%]
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:228: in test_a_workspace_project_deleted_during_the_model_calls_ends_not_writable_and_writes_no_persona
E   AssertionError: assert {'writable': ...Y4A5B6C7D8')}} == {'writable': ...Y4A5B6C7D8')}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'writable': {None}} != {'writable': {WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspace_project_deleted_during_the_model_calls_ends_not_writable_and_writes_no_persona[True]
========================= 1 failed, 1 warning in 1.35s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 1.19s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace project deleted during the model calls ends not writable and writes no persona.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (projects: `persona_save.require_writable_project(projects_table, project_id, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
