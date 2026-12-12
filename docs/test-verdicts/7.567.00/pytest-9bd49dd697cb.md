---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_a_malformed_mark_the_refusal_asks_an_administrator_and_is_logged[took-the-slug-switch-off]
digest: 61d1e6acdc00ccba3584da0ad8666a2712eae628d4110093d6db036c0f66e4fe
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_a_malformed_mark_the_refusal_asks_an_administrator_and_is_logged[took-the-slug-switch-off]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

Under a malformed mark, a refusal is told to do the write in the default workspace (a dead end) instead of to ask an administrator.

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -197,7 +197,7 @@
     administrator (``SHARED_MOVED_ASK_ADMINISTRATOR``)."""
     if state is None or state.moved is not True:
         return SHARED_IN_EVERY_WORKSPACE if RESOLVE else SHARED_UNTIL_SWITCHED
-    if context.slug == DEFAULT_WORKSPACE_SLUG or state.marked is None:
+    if context.slug == DEFAULT_WORKSPACE_SLUG and state.marked is not None:  # voc-eval break
         return SHARED_MOVED_ASK_ADMINISTRATOR
     return SHARED_IN_EVERY_WORKSPACE_MOVED if RESOLVE else SHARED_UNTIL_SWITCHED_MOVED
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_switch.py:206: in test_with_a_malformed_mark_the_refusal_asks_an_administrator_and_is_logged
E   assert ('Projects, p..._switched_on') == ('People and ..._switched_on')
E     
E     At index 0 diff: 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the default workspace.' != "People and agents can't be changed in this workspace until the deployment's move into the default workspace is finished: ask your administrator."
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_a_malformed_mark_the_refusal_asks_an_administrator_and_is_logged[took-the-slug-switch-off]
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With a malformed mark the refusal asks an administrator and is logged.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (under a malformed mark, a refusal is told to do the write in the default workspace (a dead end) instead of to ask an administrator), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
