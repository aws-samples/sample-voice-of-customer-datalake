---
item: 7.301.00
test: voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_a_route_to_a_workspace_being_deleted_is_an_unknown_session
digest: 3a9f5b7441953949929bbdb198c4c47f6513078e06599e5ad3d7c0f30677e032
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_a_route_to_a_workspace_being_deleted_is_an_unknown_session
```

Every run below is this command, run from the root of a scratch tree checked out at d1d9b550a (the carry's base) whose
files were made equal to the carry's staged tree 50439859 (V1, first judged on 8d7e16989
with its own staged tree 4a37efaa), file by file from its index. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was
added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A vote's route to a workspace is followed whatever the workspace's status (deleting included). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -91,2 +91,2 @@
     meta = consistent_item(table, {'pk': ws_key(ws), 'sk': LOOKUP_SORT_KEY}, STATUS_READ_ATTRIBUTES)
-    if meta is None or meta.get('status') != ACTIVE:
+    if meta is None:
```

## Red

```
_______ test_a_route_to_a_workspace_being_deleted_is_an_unknown_session ________
<scratch>/voc-datalake/lambda/api/test/test_ballots_routes_workspace.py:276: in test_a_route_to_a_workspace_being_deleted_is_an_unknown_session
    _assert_answered_as_an_unknown_session(world, session_id)
<scratch>/voc-datalake/lambda/api/test/test_ballots_routes_workspace.py:291: in _assert_answered_as_an_unknown_session
    assert world(method, f'/voting-sessions/{session_id}/{suffix}', None, body=body) == world(
E   AssertionError: assert (200, {'succe...None, ...}]}}) == (200, {'succe... 'axes': []}})
E     
E     At index 1 diff: {'success': True, 'session': {'open': True, 'reason': None, 'row_title': 'vote', 'axes': [{'id': 'reach', 'label': 'Reach', 'description': None, 'low_label': None, 'high_label': None, 'direction': 'higher_better', 'builtin': False}]}} != {'success': True, 'session': {'open': False, 'reason': 'not_found', 'row_title': '', 'axes': []}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_a_route_to_a_workspace_being_deleted_is_an_unknown_session
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_a_route_to_a_workspace_being_deleted_is_an_unknown_session
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

## Reasons

- **tests_item**: a vote whose workspace is being deleted answers every public request (the config, a ballot checked against the default setup, a ballot of A's axis) exactly as an unknown session, a 404 `not_found`, writing nothing.
- **real_path**: the ballots API's own routes run through its Powertools app (`workspace_route_call`) over moto's voc-aggregates, projects and workspaces tables (test_project_routes_workspace.py's world: workspaces A and B, a project in each and one of the deployment's), with the handler's own seam, project gate, routing row (`shared/workspace_routing.py`) and session keys (`shared/voting_session_close.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
