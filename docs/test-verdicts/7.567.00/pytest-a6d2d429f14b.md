---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]
digest: ab2f147c1f6f2441e111eb217d8cf3306e7be0b2828860bf1bbe5ed2d28e839b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
________ test_default_is_moved_only_by_the_marks_own_workspace[another] ________
<scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py:223: in test_default_is_moved_only_by_the_marks_own_workspace
    assert is_moved_default(default, state) is moved
E   AssertionError: assert True is False
E    +  where True = is_moved_default(WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA', role='editor', name='Default', slug='default', platform_admin=False, sub='', member_role=''), FreezeState(frozen=False, marked='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', guarded=None, moved=True, failure=None))
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **Tests the item.** Default is moved only by the marks own workspace.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (is_moved_default accepts any well-formed mark, not only one naming this workspace, so default is the moved default even when the mark names another), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.567.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
