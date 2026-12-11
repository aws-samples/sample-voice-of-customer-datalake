---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
digest: d6eedf0693442a1d6c73f8babdec9c725c72013ea080fcd40234b5ff514255f8
verdict: ACCEPT
evaluator: voc-eval2/1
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

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

After the move every room vote answers as an unknown session, a workspace's (default's own) too, not only the deployment's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -1131,1 +1131,1 @@
-    if routed is None and deployment_freeze.deployment_moved(reason='read'):
+    if deployment_freeze.deployment_moved(reason='read'):
```

## Red

```
_ test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session _
<scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py:261: in test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
    assert status == 200, answer
E   AssertionError: {'success': False, 'reason': 'invalid', 'error': 'this ballot names a metric that is archived or does not exist; reload the page'}
E   assert 400 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: The deployment's session: 404 not_found, nothing written, its config closed/not_found; a workspace's session (WS_A) goes on with 200.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
