---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]
digest: da458da57185132a00023c102460cffc3e480dc9602962663edcd1affce2ac52
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice B, its first half (docs/multi-workspace.md, the cut-over's precondition (e4); B1, question 1 of 2026-12-10): the projects' switch (PROJECTS_RESOLVE=true, -c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

is_moved_default accepts any well-formed mark, not only one naming this workspace, so default is the moved default even when the mark names another.

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -167,7 +167,7 @@
     closed. (``moved`` is never True under the freeze, and a workspace's id is never None, so neither a freeze nor a
     malformed mark's None can match.)"""
     return (state is not None and state.moved is True and context.slug == DEFAULT_WORKSPACE_SLUG
-            and context.ws == state.marked)
+            and state.marked is not None)  # voc-eval break
 
 
 def shared_refused(context: WorkspaceContext, state: deployment_freeze.FreezeState | None) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_switch.py:185: in test_default_is_moved_only_by_the_marks_own_workspace
E   AssertionError: assert True is False
E    +  where True = is_moved_default(WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA', role='editor', name='Default', slug='default', platform_admin=False, sub='', member_role=''), FreezeState(frozen=False, marked='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', guarded=None, moved=True, failure=None))
FAILED voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Default is moved only by the marks own workspace.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (is_moved_default accepts any well-formed mark, not only one naming this workspace, so default is the moved default even when the mark names another), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e): 7.575.00 (slices A and B's review follow-ups) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
