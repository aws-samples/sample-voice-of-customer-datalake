---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_still_not_default
digest: fdba9d751211c37aa9967eca16f7197d02c60a4f270c24008c049bcff8267450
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_still_not_default
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

M2's create-default record decides for a workspace whose slug is not default, not its slug. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/erasure_scope.py
+++ b/voc-datalake/lambda/shared/erasure_scope.py
@@ -125,2 +125,2 @@
-    if context is None or context.slug != DEFAULT_WORKSPACE_SLUG:
-        return True
+    if context is None or context.slug != DEFAULT_WORKSPACE_SLUG:
+        return not (aggregates is not None and is_migrations_default(aggregates, context.ws))
```

## Red

```
_____________ test_another_workspace_m2_named_is_still_not_default _____________
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:208: in test_another_workspace_m2_named_is_still_not_default
    assert route('GET', ws=ACME)[1]['sources'] == ['web_acme_reviews']
E   AssertionError: assert [] == ['web_acme_reviews']
E     
E     Right contains one more item: 'web_acme_reviews'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_still_not_default
============================== 1 failed in 2.07s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_still_not_default
============================== 1 passed in 2.04s ===============================
```

```
============================== 1 passed in 2.05s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (m2's create-default record decides for a workspace whose slug is not default, not its slug).
- **real_path**: it drives the product's own code (erasure_scope.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its first `==` gets `[]`: acme's own sources not listed.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
