---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An erasure by email is refused past the move like any other field. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2966,1 +2966,1 @@
-    if not isinstance(field, str) or reaches_workspaces(field):
+    if not isinstance(field, str):
```

## Red

```
__________ test_a_deployment_erasure_by_email_goes_on_after_the_move ___________
<scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py:191: in test_a_deployment_erasure_by_email_goes_on_after_the_move
    assert status == 202, answer
E   AssertionError: {'success': False, 'error': 'This deployment has moved into its default workspace: start an erasure by author, source ...id, and one started here before keeps its record); an erasure by email still runs here.', 'code': 'moved_into_default'}
E   assert 409 == 202
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **tests_item**: A deployment erasure by email answers 202 and invokes the worker once.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
