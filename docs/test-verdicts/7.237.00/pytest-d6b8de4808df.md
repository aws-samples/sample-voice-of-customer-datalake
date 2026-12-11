---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
digest: 1cc83dd2bb80959b6295c832e99ba718dcc86e497e5379f2ac2d8d0cd9b3cb94
verdict: ACCEPT
evaluator: voc-eval2/1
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
_ test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8] _
<scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:271: in test_the_persona_grounding_recalls_memories_for_the_deployment_only
    assert (grounding.call_args.kwargs['workspace'], retrieve.called) == (_scope(ws), ws is None)
E   AssertionError: assert (None, True) == (WorkspaceSco...C7D8'), False)
E     
E     At index 0 diff: None != WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_the_persona_grounding_recalls_memories_for_the_deployment_only[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

## Reasons

- **Tests the item.** The persona grounding recalls memories for the deployment only.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (persona_knowledge: `workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
