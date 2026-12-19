---
item: 7.492.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_in_a_workspace_read_its_own_requests
digest: 817e9e1818353d45ed6c17e84de38de95b1d6735619eba73b4d47d82349af88a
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

3h, the feedback boards' workspace form, B2b-1 (voc-mp-g's design, voc-lead.md 21:15; on B4a, 7.491.00): a board's insights and the search act in the request's workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_in_a_workspace_read_its_own_requests
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

A named board's insights list the deployment's requests of that board id: label and count still match, but top's title is 'before workspaces offline mode' in A.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_insights_routes.py b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_insights_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
@@ -130,7 +130,7 @@
     """``(the named board or None, its requests / every visible board's)``, newest first, bounded."""
     if ref:
         board = scope.board(ref)
-        return board, requests_of_board(scope.table, str(board['board_id']), workspace=scope.workspace)
+        return board, requests_of_board(scope.table, str(board['board_id']), workspace=None)  # voc-eval break
     visible = {str(board['board_id']) for board in scope.boards()}
     return None, [request for request in list_requests(scope.table, workspace=scope.workspace)
                   if board_id_of(request) in visible]
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:184: in test_insights_and_search_in_a_workspace_read_its_own_requests
E   AssertionError: assert ['before work...offline mode'] == ['alderbrook offline mode']
E     
E     At index 0 diff: 'before workspaces offline mode' != 'alderbrook offline mode'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_in_a_workspace_read_its_own_requests
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `feature_requests_insights_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

## Reasons

- **Tests the item.** Insights and search in a workspace read its own requests.
- **Real path.** The real board insights and search routes (lambda/shared/feature_requests_insights_routes.py, feature_request_evidence.py) through the API handler against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a named board's insights list the deployment's requests of that board id: label and count still match, but top's title is 'before workspaces offline mode' in A), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.492.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.492.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
