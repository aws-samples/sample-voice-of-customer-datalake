---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_route_the_deployment_owns_is_by_its_class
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_route_the_deployment_owns_is_by_its_class
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

With a header, a route the deployment owns that is not moved-even is read as moved, so a shared route with a header is refused after the move. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -417,2 +417,2 @@
-        if workspace is not None and route_class != deployment_freeze.ROUTE_MOVED_EVEN:
-            route_class = deployment_freeze.ROUTE_SHARED
+        if workspace is not None and route_class != deployment_freeze.ROUTE_MOVED_EVEN:
+            route_class = deployment_freeze.ROUTE_MOVED
```

## Red

```
__ test_marked_without_the_freeze_a_route_the_deployment_owns_is_by_its_class __
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:169: in test_marked_without_the_freeze_a_route_the_deployment_owns_is_by_its_class
    assert resolver.resolve(_event('POST', '/participants/lists', workspace=workspace),
E   assert 409 == 200
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_route_the_deployment_owns_is_by_its_class
============================== 1 failed in 0.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_marked_without_the_freeze_a_route_the_deployment_owns_is_by_its_class
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: For no header and WS: POST /participants/lists (shared) answers 200, POST /feature-requests answers 409 moved_into_default with REQUESTS_MOVED_MESSAGE.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
