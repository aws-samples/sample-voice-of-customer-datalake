---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_no_avatar_and_the_image_generator_is_never_called
digest: 37ef410e1674fbb838b800be2fd0d0525792dab5a80395ecff578134ad705cf6
verdict: ACCEPT
evaluator: voc-eval/145
author: voc-mp-e/author
sha: cf863f02f
tree: 99c5271fa3fdbd5791e1811bb8f0ced53d41af2d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_no_avatar_and_the_image_generator_is_never_called
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

projects: `_attach_avatars(project_id, persona_items, update_progress, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2896,7 +2896,7 @@
         if generate_avatars and persona_items:
             # The avatars are the billed tail: none for a project deleted during the model calls.
             persona_save.require_writable_project(projects_table, project_id, workspace=workspace)
-            _attach_avatars(project_id, persona_items, update_progress, workspace=workspace)
+            _attach_avatars(project_id, persona_items, update_progress, workspace=None)
 
         saved_personas = _save_personas(project_id, persona_items, now, workspace=workspace)
         overall_elapsed = time.time() - overall_start
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py F [100%]
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:188: in test_a_workspaces_personas_get_no_avatar_and_the_image_generator_is_never_called
E   AssertionError: Expected 'mock' to not have been called. Called 2 times.
E   Calls: [call({'persona_id': 'persona_20261203120000_9f9b1e7b_0', 'name': 'Ada Moreno', 'tagline': 'The Ada Moreno', 'confidence': 'high', 'feedback_count': 7, 'identity': {'occupation': 'Engineer', 'bio': 'Bio', 'age_range': '30-40'}, 'goals_motivations': {'primary_goal': 'Ship'}, 'pain_points': {'current_challenges': ['Slow']}, 'behaviors': {'tech_savviness': 'high'}, 'context_environment': {
E    call({'persona_id': 'persona_20261203120000_9f9b1e7b_1', 'name': 'Grace Okafor', 'tagline': 'The Grace Okafor', 'confidence': 'high', 'feedback_count': 7, 'identity': {'occupation': 'Engineer', 'bio': 'Bio', 'age_range': '30-40'}, 'goals_motivations': {'primary_goal': 'Ship'}, 'pain_points': {'current_challenges': ['Slow']}, 'behaviors': {'tech_savviness': 'high'}, 'context_environment': {'us
FAILED voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_no_avatar_and_the_image_generator_is_never_called
========================= 1 failed, 1 warning in 1.13s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces personas get no avatar and the image generator is never called.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (projects: `_attach_avatars(project_id, persona_items, update_progress, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
