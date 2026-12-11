---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose
files were made equal to the carry's staged tree 3ae5d0e2, file by file from its index. `-c`, `--rootdir` and the
node id point into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2.
The author's tree was not edited.

## Break

The skip before 3h-S6 is put back in the avatar step: in a workspace it returns before any avatar. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2830,2 +2830,4 @@
     """
-    logger.info(f"[PERSONA] Generating {len(persona_items)} avatar(s) concurrently...")
+    if workspace is not None:
+        return
+    logger.info(f"[PERSONA] Generating {len(persona_items)} avatar(s) concurrently...")
```

## Red

```
_ test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it _
<scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:200: in test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it
    assert sorted((c.args[1], c.kwargs['workspace']) for c in avatar_for.call_args_list) == [
E   AssertionError: assert [] == [('pe_1', Wor...Y4A5B6C7D8'))]
E     
E     Right contains 2 more items, first extra item: ('pe_1', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it
============================== 1 failed in 0.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: the avatar step in a workspace asks for each persona's avatar with the workspace's scope, attaches each, and reports the avatar step once.
- **real_path**: api/projects.py's own `_attach_avatars`, with only `_avatar_for` (the image call) patched.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected scopes, calls and values are the test's literals, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved.
- **runs_in_gate**: a module-level `test_` function in `lambda/jobs/persona_generator/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
