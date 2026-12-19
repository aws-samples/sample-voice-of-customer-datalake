---
item: 7.301.00
test: voc-datalake/lambda/shared/test/test_workspace_routing.py::TestRouteVoteId::test_a_session_id_already_routed_is_never_taken_over
digest: bbd5ddc3bd1f1d88a54ae358d108730d1b3a67102e30285774593252b9ba364c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_routing.py::TestRouteVoteId::test_a_session_id_already_routed_is_never_taken_over
```

Every run below is this command, run from the root of a scratch tree checked out at d1d9b550a (the carry's base) whose
files were made equal to the carry's staged tree 50439859 (V1, first judged on 8d7e16989
with its own staged tree 4a37efaa), file by file from its index. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was
added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A vote's routing row is written unconditionally, so a second claim overwrites it. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -274,4 +274,3 @@
     rows separately (each up to about two days late), so a dead vote whose route went first reads as an unknown
     session rather than as expired: the vote was over either way."""
-    aggregates.put_item(Item={**vote_route_key(session_id), WORKSPACE_FIELD: scope.ws, 'created_at': at, 'ttl': ttl},
-                        ConditionExpression='attribute_not_exists(pk)')
+    aggregates.put_item(Item={**vote_route_key(session_id), WORKSPACE_FIELD: scope.ws, 'created_at': at, 'ttl': ttl})
```

## Red

```
_____ TestRouteVoteId.test_a_session_id_already_routed_is_never_taken_over _____
<scratch>/voc-datalake/lambda/shared/test/test_workspace_routing.py:176: in test_a_session_id_already_routed_is_never_taken_over
    with pytest.raises(ClientError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_routing.py::TestRouteVoteId::test_a_session_id_already_routed_is_never_taken_over
============================== 1 failed in 1.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_routing.py::TestRouteVoteId::test_a_session_id_already_routed_is_never_taken_over
============================== 1 passed in 1.57s ===============================
```

```
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.58s ===============================
```

## Reasons

- **tests_item**: a session id already routed to A is never taken over by a second claim naming B: the claim raises, and the row still names A.
- **real_path**: `shared/workspace_routing.py`'s own `claim_vote_route` over a moto table, its conditional put as written.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a `test_` method of a `Test` class in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
