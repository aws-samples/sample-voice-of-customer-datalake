---
item: 7.301.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
digest: 8244f234bdb7758700458456325ac99b8b1d689867ac8205ae138cdf57b98db6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The room votes per workspace (area 5, V1), behind the projects seam.
- A room vote scores one board: the deployment's (`PRIORITIZATION`) or a workspace's own (`WS#{ws}#PRIORITIZATION`).
  Its session, the row's pointer and its ballots are rows of that board's scope, and its scoring setup is that
  board's.
- The facilitator routes (open, find, status, close) take their workspace from the projects seam and are gated on the
  row's project there.
- The public routes (a phone's config and submit) never read a header. A vote opened in a workspace writes a routing
  row, `VOTE#{id}` / `META`, before the session, expiring with it, and the phone's id finds its workspace only
  through it. A route to a workspace that is not active answers as an unknown session.
- A row's or a project's delete closes its own board's votes only.
- With the seam off (`RESOLVE` off, as in production until the flip) every facilitator request is the deployment's,
  whatever the header, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
```

Every run below is this command, run from the root of a scratch tree checked out at d1d9b550a (the carry's base) whose
files were made equal to the carry's staged tree 50439859 (V1, first judged on 8d7e16989
with its own staged tree 4a37efaa), file by file from its index. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was
added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A row's delete closes the deployment's vote of that row id, whatever the request's scope. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -4112,2 +4112,2 @@
     # workspace's row id never closes the deployment's vote of the same id, nor the other way round.
-    close_row_sessions(table, [path_row_id], workspace=_request_scope().workspace)
+    close_row_sessions(table, [path_row_id], workspace=None)
```

## Red

```
____________ test_a_workspace_rows_delete_closes_its_own_room_vote _____________
<scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py:331: in test_a_workspace_rows_delete_closes_its_own_room_vote
    assert _session(world, 'vs_a', WorkspaceScope(WS_A))['status'] == 'closed'
E   AssertionError: assert 'open' == 'closed'
E     
E     - closed
E     + open
FAILED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **tests_item**: deleting A's row closes A's open vote of it and removes its pointer, and the deployment's vote of the same id stays open.
- **real_path**: the projects API's own row delete runs through its Powertools app and middleware over moto's tables, with the real close (`shared/voting_session_close.close_row_sessions`); the seam's `RESOLVE` is set on by the test.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
