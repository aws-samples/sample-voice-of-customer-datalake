---
item: 7.557.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
digest: b0f1980807963ce78a727f594938c12f3e87aa011c06ccbaaecbd96ec8d4de30
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's feedback boards take writes (7.557.00, voc-mp-g, the owner's F3 (a) and viewers (a)): a member or a viewer files and +1s in the workspace, an admitted visitor of an open board on its public page files and +1s there alone, never in another workspace or on a board its audience hides; exactly five writes opt in to the public page.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
```

Every run below is this command, run from the root of a scratch tree checked out at 7bbe541a2 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A new request on a workspace's anyone board is charged on the deployment's daily counters (RATE#… unprefixed) instead of the workspace's, so a visitor's filing writes outside its workspace. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -244,1 +244,1 @@
-    charge_request(scope.table, board, viewer, workspace=scope.workspace)
+    charge_request(scope.table, board, viewer)
```

## Red

```
_ test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone _
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:208: in test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
    assert _outside(rows) == before
E   AssertionError: assert [{'table': 'r...'), ...}, ...] == [{'table': 'r...00000a'}, ...]
E     
E     At index 5 diff: {'table': 'requests', 'pk': 'RATE#brd_0000000a#*#2026-12-17', 'sk': 'COUNT', 'requests': Decimal('1'), 'ttl': Decimal('1797681601')} != {'table': 'requests', 'pk': 'SLUG#brd-0000000a', 'sk': 'BOARD', 'board_id': 'brd_0000000a'}
E     Left contains 2 more items, first extra item: {'table': 'requests', 'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SLUG#brd-0000000b', 'sk': 'BOARD', 'board_id': 'brd_0000000b'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
============================== 1 failed in 2.07s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 2.16s ===============================
```

```
============================== 1 passed in 3.28s ===============================
```

## Reasons

- **tests_item**: The visitor's request and +1 are A's alone: every row outside A unchanged, the caps' RATE rows all in A's partition, archive/enrich given A's scope.
- **real_path**: the feedback boards' own routes (`lambda/shared/feature_requests_routes.py`, `feature_boards_access.py`) through their Lambda's app, on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
