---
item: 7.586.00
test: voc-datalake/lambda/shared/test/test_route_marked.py::test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read[default]
digest: a90c1aa60792615ae868fab31e9f5ff719ee1e03aed54e7c5374aaa9483bcfae
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_route_marked.py::test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read[default]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The standing freeze row no longer holds the deployment back: a mark alone counts as moved. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -290,1 +290,1 @@
-    if mark is None or deployment_frozen(workspaces):
+    if mark is None:  # voc-eval2 break
```

## Red

```
_ test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read[default] _
<scratch>/voc-datalake/lambda/shared/test/test_route_marked.py:68: in test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read
    assert route_marked(reads) is None
E   AssertionError: assert RoutedWorkspace(scope=WorkspaceScope(ws='ws_01M9ARCS2EFQAKPB5HH2WG2Q6T')) is None
E    +  where RoutedWorkspace(scope=WorkspaceScope(ws='ws_01M9ARCS2EFQAKPB5HH2WG2Q6T')) = route_marked(<shared.test.test_route_marked._Reads object at 0xe227ca1a74d0>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_route_marked.py::test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read[default]
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_route_marked.py::test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read[default]
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (the standing freeze row no longer holds the deployment back: a mark alone counts as moved.).
- **real_path**: it drives the product's own code (workspace_routing.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert route_marked(reads) is None` fails because it returns default's RoutedWorkspace.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
