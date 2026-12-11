---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A deployment erasure while the move cannot be told is refused for good (409 moved_into_default), not the retryable 503. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2969,4 +2969,4 @@
-    if moved is None:
-        raise deployment_freeze.DeploymentMoving
-    if moved:
-        message = WHOLE_SOURCE_PAST_THE_MOVE if field == SOURCE_FIELD else ERASURE_PAST_THE_MOVE
+    if moved is None:
+        raise ConflictError(ERASURE_PAST_THE_MOVE, code=deployment_freeze.MOVED_INTO_DEFAULT_CODE)
+    if moved:
+        message = WHOLE_SOURCE_PAST_THE_MOVE if field == SOURCE_FIELD else ERASURE_PAST_THE_MOVE
```

## Red

```
_ test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503 _
<scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py:209: in test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
    assert (status, answer['code']) == (503, 'deployment_moving')
E   AssertionError: assert (409, 'moved_into_default') == (503, 'deployment_moving')
E     
E     At index 0 diff: 409 != 503
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **tests_item**: (503, deployment_moving), no invoke, DeploymentFreezeUnreadable counted.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
