---
item: 7.586.00
test: voc-datalake/lambda/shared/test/test_route_marked.py::test_a_read_that_fails_raises_never_read_as_not_moved[mark]
digest: 02fe8b0fe4e2da7efd53c8f4ae44d3d48c948cc6bd4b24838b97171982a5cca6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C3 (docs/multi-workspace.md, the cut-over's precondition (e4), question 9): after the close, email to the deployment's aliases is default's.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_route_marked.py::test_a_read_that_fails_raises_never_read_as_not_moved[mark]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A failed read of the mark is read as no mark (not moved) instead of raising. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -293,1 +293,4 @@
-    mark = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
+    try:
+        mark = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
+    except ClientError:  # voc-eval2 break
+        mark = None  # voc-eval2 break
```

## Red

```
_________ test_a_read_that_fails_raises_never_read_as_not_moved[mark] __________
<scratch>/voc-datalake/lambda/shared/test/test_route_marked.py:93: in test_a_read_that_fails_raises_never_read_as_not_moved
    with pytest.raises(ClientError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_route_marked.py::test_a_read_that_fails_raises_never_read_as_not_moved[mark]
============================== 1 failed in 1.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_route_marked.py::test_a_read_that_fails_raises_never_read_as_not_moved[mark]
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (a failed read of the mark is read as no mark (not moved) instead of raising.).
- **real_path**: it drives the product's own code (workspace_routing.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `pytest.raises(ClientError)` fails with DID NOT RAISE because route_marked returns None.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
