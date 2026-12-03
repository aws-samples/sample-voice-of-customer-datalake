---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

persona_knowledge: `workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/shared/persona_knowledge.py b/voc-datalake/lambda/shared/persona_knowledge.py
--- a/voc-datalake/lambda/shared/persona_knowledge.py
+++ b/voc-datalake/lambda/shared/persona_knowledge.py
@@ -45,7 +45,7 @@
         parts.extend(c for c in categories if isinstance(c, str))
     query = ' '.join(p for p in parts if p) or PERSONA_QUERY_FALLBACK
     return shared_grounding(query, filters.get(category_access.SCOPE_CONFIG_KEY), kinds=PERSONA_MEMORY_KINDS,
-                            workspace=workspace)
+                            workspace=None)
 
 
 def with_persona_knowledge(chain_steps: list[dict], knowledge: Grounding | None) -> list[dict]:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py F [100%]
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:269: in test_the_persona_grounding_recalls_memories_for_the_deployment_only
E   AssertionError: assert (None, True) == (WorkspaceSco...C7D8'), False)
E     
E     At index 0 diff: None != WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `persona_knowledge.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The persona grounding recalls memories for the deployment only.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (persona_knowledge: `workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
