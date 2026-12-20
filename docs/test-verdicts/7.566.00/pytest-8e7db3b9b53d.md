---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
digest: 53c2c386dcc7ff7ba395d680f819878ac68c066af2bb04d75ceaa7edbe7881bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: a4c747b4d15cc0f50f6d15d237a19e9a2603beda
tree: 8411108793cc568efc9a126b3a6130e0ff5d6ec7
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
@@ -559,1 +559,1 @@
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
============================== 1 failed in 1.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_moved_write_naming_no_workspace_is_refused_409
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

## Reasons

- **tests_item**: After the close POST /plain/i1 naming no workspace answers 409 workspace_required, no Retry-After, its route never run.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 84111087 at a4c747b4d15cc0f50f6d15d237a19e9a2603beda (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
