---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_shared_route_goes_on_without_a_header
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_shared_route_goes_on_without_a_header
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The move's refusal no longer lets a shared route through: after the move every class naming no workspace is refused. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -494,1 +494,1 @@
-    if route_class == ROUTE_SHARED or state.frozen:
+    if state.frozen:
```

## Red

```
_________________ test_a_shared_route_goes_on_without_a_header _________________
<scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py:143: in test_a_shared_route_goes_on_without_a_header
    assert status == 200, answer
E   AssertionError: {'success': False, 'error': 'This deployment has moved into its default workspace: open a workspace first.', 'code': 'workspace_required'}
E   assert 409 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_shared_route_goes_on_without_a_header
============================== 1 failed in 1.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_shared_route_goes_on_without_a_header
============================== 1 passed in 1.33s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

- **tests_item**: PUT /settings/my-onboarding (shared) with no header answers 200.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
