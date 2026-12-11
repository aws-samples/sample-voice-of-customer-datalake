---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_server.py::test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so
digest: 849482b76f1780c5bd57c6fc4678f4dd3a5a28b840d653a9f783650876a7a249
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_server.py::test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

After the move enable_source still clears the deployment's breaker row (its family moved into default). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/integrations_handler.py
+++ b/voc-datalake/lambda/api/integrations_handler.py
@@ -1456,2 +1456,2 @@
-    if not moved:
-        _clear_tripped_circuit(source)
+    if moved is not None:
+        _clear_tripped_circuit(source)
```

## Red

```
__ test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so __
<scratch>/voc-datalake/lambda/api/test/test_route_split_server.py:73: in test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so
    clear.assert_not_called()
E   AssertionError: Expected 'clear_circuit' to not have been called. Called 1 times.
E   Calls: [call('webscraper', None)].
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_server.py::test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_server.py::test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **tests_item**: (200, True, circuit_reset False), no 'circuit', the rule enabled once, clear_circuit not called.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
