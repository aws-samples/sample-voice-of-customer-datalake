---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_server.py::test_with_the_switch_on_default_goes_on_after_the_move_until_the_split[moved]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_server.py::test_with_the_switch_on_default_goes_on_after_the_move_until_the_split[moved]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

After the move the shared stores' refusal lets every workspace through, not only default. (Refitted to 9b39c653f, slice A carried as 7.566.00 with its landing fix and slice B's first half on it: the same break of the same rule.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -185,2 +185,2 @@
-    if context.slug != DEFAULT_WORKSPACE_SLUG:
-        return True
+    if context.slug != DEFAULT_WORKSPACE_SLUG:
+        return not (state is not None and state.moved is True)
```

## Red

```
_ test_with_the_switch_on_default_goes_on_after_the_move_until_the_split[moved] _
<scratch>/voc-datalake/lambda/api/test/test_route_split_server.py:107: in test_with_the_switch_on_default_goes_on_after_the_move_until_the_split
    with _resolved('acme'), pytest.raises(ValidationError):
                            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValidationError
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_server.py::test_with_the_switch_on_default_goes_on_after_the_move_until_the_split[moved]
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_server.py::test_with_the_switch_on_default_goes_on_after_the_move_until_the_split[moved]
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: Moved, switch on: default is not refused (None); another workspace ('acme') is refused either way (ValidationError).
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
