---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_their_avatars_made_in_the_workspace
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

A workspace's persona generation and import make their avatars in that workspace (3h-S6, 7.304.00, lifting the
skip this item's tests pinned before it): each image is asked for with the workspace's scope, so it is stored under
`ws/{ws}/avatars/`, and the persona row names it. Without a workspace every call names the deployment, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_their_avatars_made_in_the_workspace
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose
files were made equal to the carry's staged tree 3ae5d0e2, file by file from its index. `-c`, `--rootdir` and the
node id point into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2.
The author's tree was not edited.

## Break

Each new persona's avatar is asked for in the deployment's scope whatever the generation's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2757,2 +2757,2 @@
     """One persona's avatar in ``workspace`` (stored under that scope's avatar prefix, 3h-S6)."""
-    return generate_persona_avatar({'persona_id': persona_id, **persona}, project_id=project_id, workspace=workspace)
+    return generate_persona_avatar({'persona_id': persona_id, **persona}, project_id=project_id, workspace=None)
```

## Red

```
______ test_a_workspaces_personas_get_their_avatars_made_in_the_workspace ______
<scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:187: in test_a_workspaces_personas_get_their_avatars_made_in_the_workspace
    assert [c.kwargs['workspace'] for c in stores.avatar.call_args_list] == [_scope(WS)] * len(NEW_NAMES)
E   AssertionError: assert [None, None] == [WorkspaceSco...2Y4A5B6C7D8')]
E     
E     At index 0 diff: None != WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_their_avatars_made_in_the_workspace
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_personas_get_their_avatars_made_in_the_workspace
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **tests_item**: a workspace's generation asks for each new persona's image with the workspace's scope, and each saved row names its avatar.
- **real_path**: the generator's own `handle_job` and api/projects.py's `generate_personas`, with only the stores and the image generator patched (the edges), each call's `workspace` being what is pinned.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected scopes, calls and values are the test's literals, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved.
- **runs_in_gate**: a module-level `test_` function in `lambda/jobs/persona_generator/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
