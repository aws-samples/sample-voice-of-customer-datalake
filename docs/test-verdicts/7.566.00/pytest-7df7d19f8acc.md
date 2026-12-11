---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_row_routed_path_after_the_move[deployment-moved]
digest: 80489debdadfd1f11b8373c7af822cc2b9204921db4cb49a510a021d1de38d8c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_row_routed_path_after_the_move[deployment-moved]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A row-routed public path on a deployment's route after the move is refused as a route that honours a header (workspace_required), though the path carries none to send. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -535,1 +535,1 @@
-    refuse_after_the_move(ROUTE_MOVED_EVEN, workspace=workspace, message=ROW_ROUTED_MOVED_MESSAGE)
+    refuse_after_the_move(ROUTE_MOVED, workspace=workspace, message=ROW_ROUTED_MOVED_MESSAGE)
```

## Red

```
___________ test_a_row_routed_path_after_the_move[deployment-moved] ____________
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:354: in test_a_row_routed_path_after_the_move
    assert answer.value.code == refused
E   AssertionError: assert 'workspace_required' == 'moved_into_default'
E     
E     - moved_into_default
E     + workspace_required
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_row_routed_path_after_the_move[deployment-moved]
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_row_routed_path_after_the_move[deployment-moved]
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **tests_item**: refuse_row_routed(None) after the move raises WorkspaceRequired with code moved_into_default.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
