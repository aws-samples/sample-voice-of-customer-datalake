---
item: 7.586.00
test: voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_the_old_address_is_told_by_shareds_route_marked[not-moved]
digest: 0e43d45908a8b855fdd35d9f4586b571946a9823154522983fc73c56eaf9803d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_the_old_address_is_told_by_shareds_route_marked[not-moved]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A not-moved answer from route_marked refuses the delivery instead of serving it deployment-wide. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -176,3 +176,3 @@
-        routed = route()
-        if routed is None:
-            return False, None
+        routed = route()
+        if routed is None:
+            return True, None  # voc-eval2 break
```

## Red

```
_______ test_the_old_address_is_told_by_shareds_route_marked[not-moved] ________
<scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_marked.py:59: in test_the_old_address_is_told_by_shareds_route_marked
    assert base_webhook._marked_delivery() == delivery
E   assert (True, None) == (False, None)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_the_old_address_is_told_by_shareds_route_marked[not-moved]
============================== 1 failed in 0.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_the_old_address_is_told_by_shareds_route_marked[not-moved]
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.30s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (a not-moved answer from route_marked refuses the delivery instead of serving it deployment-wide.).
- **real_path**: it drives the product's own code (base_webhook.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert base_webhook._marked_delivery() == (False, None)` fails with (True, None).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
