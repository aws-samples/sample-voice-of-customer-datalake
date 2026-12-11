---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]
digest: d2ad7af656e83d5fdffcba449340326fe8a71b90d1feb9e04c3d3a92b0776d6f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

deployment_shared never reads the move, so with the switch on the moved default still shows the shared-data banner.

```diff
diff --git a/voc-datalake/lambda/api/workspaces_handler.py b/voc-datalake/lambda/api/workspaces_handler.py
--- a/voc-datalake/lambda/api/workspaces_handler.py
+++ b/voc-datalake/lambda/api/workspaces_handler.py
@@ -362,7 +362,7 @@
     the switch off (no note: only a missing warning, never a read or a write elsewhere; where data lands is
     project_request_scope's); after the move it is not the mark's workspace, so it shows the note, the switch on or
     off, as its writes are refused."""
-    state = deployment_freeze.move_state() if context.slug == DEFAULT_WORKSPACE_SLUG else None
+    state = None  # voc-eval break
     return project_request_scope.shared_refused(context, state)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_switch.py:76: in test_with_the_switch_on_default_stops_sharing_once_moved
E   AssertionError: assert True is False
E    +  where True = _current(dynamodb.Table(name='workspaces'), <MagicMock id='246886853412240'>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA', resolve=True)
FAILED voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `workspaces_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the switch on default stops sharing once moved.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (deployment_shared never reads the move, so with the switch on the moved default still shows the shared-data banner), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
