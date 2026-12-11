---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]
digest: e97fede1b0072b1b14c951e92d62965120bd9cc7fb24523df89610e6d96b8ed4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The recall asks only the freeze (write_refused), so after the move it marks the deployment's moved memories used. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/memory_handler.py
+++ b/voc-datalake/lambda/api/memory_handler.py
@@ -690,1 +690,1 @@
-    return deployment_freeze.read_may_write(None if workspace is None else workspace.ws, reason='recall')
+    return not deployment_freeze.write_refused(None if workspace is None else workspace.ws, reason='recall')
```

## Red

```
__ test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved] ___
<scratch>/voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py:72: in test_the_routes_recall_asks_with_the_requests_workspace
    assert retrieve.call_args.kwargs['touch'] is touch
E   assert True is False
FAILED <scratch>/voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]
============================== 1 failed in 1.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **tests_item**: After the move (no header) POST /memory/retrieve answers (200, {items: []}) and store.retrieve got touch=False.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
