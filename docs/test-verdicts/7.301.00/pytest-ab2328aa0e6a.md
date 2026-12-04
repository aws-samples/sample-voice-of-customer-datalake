---
item: 7.301.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
digest: edfb019163ddb2c7a5472796fe423f7bf61152d4a53bc55c2594bcbc316fc578
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: d1d9b550a
tree: 5043985a66c47beb650a4f8e7efbb2b76cb0cada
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
@@ -4094,2 +4094,2 @@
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
============================== 1 failed in 1.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: deleting A's row closes A's open vote of it and removes its pointer, and the deployment's vote of the same id stays open.
- **real_path**: the projects API's own row delete runs through its Powertools app and middleware over moto's tables, with the real close (`shared/voting_session_close.close_row_sessions`); the seam's `RESOLVE` is set on by the test.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
