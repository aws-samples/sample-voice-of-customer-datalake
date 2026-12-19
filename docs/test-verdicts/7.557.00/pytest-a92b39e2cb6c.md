---
item: 7.557.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
digest: 911e98e94b4fba95fa14fffc67dc0388bb1b03bcedbf0e02fbd202f08b83d3c3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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

A new request on a workspace's anyone board is charged on the deployment's daily counters (RATE#… unprefixed) instead of the workspace's, so a visitor's filing writes outside its workspace. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -241,7 +241,7 @@
     values = field_values(board, 'request', body)
     name = poster_name(body) or viewer.name
     support = {**_reporter_support(board, body, values), 'name': name}
-    charge_request(scope.table, board, viewer, workspace=scope.workspace)
+    charge_request(scope.table, board, viewer)
     status = statuses_of(board)[0]['key']
     meta, sup = create_request(scope.table, board, {**text, 'status': status, 'fields': values}, support,
                                (viewer.email, name), workspace=scope.workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:208: in test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
E   AssertionError: assert [{'table': 'r...'), ...}, ...] == [{'table': 'r...00000a'}, ...]
E     
E     At index 5 diff: {'table': 'requests', 'pk': 'RATE#brd_0000000a#*#2026-12-19', 'sk': 'COUNT', 'requests': Decimal('1'), 'ttl': Decimal('1797854400')} != {'table': 'requests', 'pk': 'SLUG#brd-0000000a', 'sk': 'BOARD', 'board_id': 'brd_0000000a'}
E     Left contains 2 more items, first extra item: {'table': 'requests', 'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SLUG#brd-0000000b', 'sk': 'BOARD', 'board_id': 'brd_0000000b'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `feature_requests_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

## Reasons

- **tests_item**: The visitor's request and +1 are A's alone: every row outside A unchanged, the caps' RATE rows all in A's partition, archive/enrich given A's scope.
- **real_path**: the feedback boards' own routes (`lambda/shared/feature_requests_routes.py`, `feature_boards_access.py`) through their Lambda's app, on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
