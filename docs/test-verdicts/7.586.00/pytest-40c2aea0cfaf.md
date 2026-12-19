---
item: 7.586.00
test: voc-datalake/lambda/shared/test/test_route_marked.py::test_once_moved_the_address_is_defaults_read_from_its_own_meta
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_route_marked.py::test_once_moved_the_address_is_defaults_read_from_its_own_meta
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once moved, the routed workspace is built from the mark's value and default's own META is never read. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -296,1 +296,1 @@
-    return route_workspace_id(workspaces, mark.get(MIGRATED_TO))
+    return RoutedWorkspace(WorkspaceScope(mark.get(MIGRATED_TO)))  # voc-eval2 break
```

## Red

```
________ test_once_moved_the_address_is_defaults_read_from_its_own_meta ________
<scratch>/voc-datalake/lambda/shared/test/test_route_marked.py:60: in test_once_moved_the_address_is_defaults_read_from_its_own_meta
    assert reads.keys == [MARK_KEY, FREEZE_KEY, META]
E   AssertionError: assert [{'pk': 'MIGR...k': 'freeze'}] == [{'pk': 'MIGR...'sk': 'META'}]
E     
E     Right contains one more item: {'pk': 'WS#ws_01M9ARCS2EFQAKPB5HH2WG2Q6T', 'sk': 'META'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_route_marked.py::test_once_moved_the_address_is_defaults_read_from_its_own_meta
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_route_marked.py::test_once_moved_the_address_is_defaults_read_from_its_own_meta
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (once moved, the routed workspace is built from the mark's value and default's own META is never read.).
- **real_path**: it drives the product's own code (workspace_routing.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The equality check passes, then `assert reads.keys == [MARK_KEY, FREEZE_KEY, META]` fails because META is never read.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
