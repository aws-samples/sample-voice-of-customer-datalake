---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
digest: a6980b384bf0d265022b77937993e316160df48ffc4b0405fc68a826d67918ed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A route in no table is shared after the move (fail open), not moved. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -514,1 +514,1 @@
-    return ROUTE_MOVED_EVEN if route in _MOVED_EVEN else ROUTE_MOVED
+    return ROUTE_MOVED_EVEN if route in _MOVED_EVEN else ROUTE_SHARED
```

## Red

```
_ test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409 _
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:144: in test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
    assert (result['statusCode'], json.loads(result['body'])) == (409, {
E   AssertionError: assert (200, {'ok': 'i1'}) == (409, {'succe...pace first.'})
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

## Reasons

- **tests_item**: After the close POST /plain/i1 naming no workspace answers 409 workspace_required, no Retry-After, its route never run.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
