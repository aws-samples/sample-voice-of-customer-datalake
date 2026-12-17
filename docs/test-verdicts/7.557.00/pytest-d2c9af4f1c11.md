---
item: 7.557.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides
```

Every run below is this command, run from the root of a scratch tree checked out at 7bbe541a2 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

BoardScope.board no longer holds a board named by id or slug to its audience: a board the visitor's audience hides (A's company board, no company domains) is used for a new request. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -144,2 +144,2 @@
-        board = self._default() if ref is None or ref == '' else find_board(self.table, ref, workspace=self.workspace)
-        if board is None or not self.visible(board):
+        board = self._default() if ref is None or ref == '' else find_board(self.table, ref, workspace=self.workspace)
+        if board is None:
```

## Red

```
_ test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides _
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:244: in test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides
    assert call('POST', '/feature-requests', headers=_in('acme'), body={**new, 'board': HIDDEN_BOARD}) == hidden
E   AssertionError: assert (201, {'reque...mple', ...}]}) == (404, {'succe...d not found'})
E     
E     At index 0 diff: 201 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides
============================== 1 failed in 2.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides
============================== 1 passed in 2.22s ===============================
```

```
============================== 1 passed in 2.39s ===============================
```

```
============================== 1 passed in 2.29s ===============================
```

## Reasons

- **tests_item**: B's board through A's slug, A's hidden company board, and an unrouted slug each answer the one 404 (404, {success: False, error: BOARD_NOT_FOUND}), the four B request writes 404, nothing written.
- **real_path**: the feedback boards' own routes (`lambda/shared/feature_requests_routes.py`, `feature_boards_access.py`) through their Lambda's app, on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
