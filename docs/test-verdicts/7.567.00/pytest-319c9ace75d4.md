---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

deployment_shared never reads the move, so with the switch on the moved default still shows the shared-data banner.

```diff
diff --git a/voc-datalake/lambda/api/workspaces_handler.py b/voc-datalake/lambda/api/workspaces_handler.py
--- a/voc-datalake/lambda/api/workspaces_handler.py
+++ b/voc-datalake/lambda/api/workspaces_handler.py
@@ -363,7 +363,7 @@
     the switch off (no note: only a missing warning, never a read or a write elsewhere; where data lands is
     project_request_scope's); after the move it is not the mark's workspace, so it shows the note, the switch on or
     off, as its writes are refused."""
-    state = deployment_freeze.move_state() if context.slug == DEFAULT_WORKSPACE_SLUG else None
+    state = None  # voc-eval break
     return project_request_scope.shared_refused(context, state)
 
 
```

## Red

```
_______ test_with_the_switch_on_default_stops_sharing_once_moved[moved] ________
<scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py:77: in test_with_the_switch_on_default_stops_sharing_once_moved
    assert _current(with_default, lambda_context, DEFAULT_WS, resolve=True) is shared
E   AssertionError: assert True is False
E    +  where True = _current(dynamodb.Table(name='workspaces'), <MagicMock id='268876101649136'>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA', resolve=True)
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_default_stops_sharing_once_moved[moved]
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

- **Tests the item.** With the switch on default stops sharing once moved.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (deployment_shared never reads the move, so with the switch on the moved default still shows the shared-data banner), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.567.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
