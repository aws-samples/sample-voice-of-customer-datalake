---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_kiro_listing.py::test_anything_else_is_unread_by_its_kind_and_lists_nothing[exit]
digest: 32c5a678d34063c37e48bf3e02acd763798d18e0b9ffdb4b428f97c3df47618a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_kiro_listing.py::test_anything_else_is_unread_by_its_kind_and_lists_nothing[exit]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A non-zero exit read (my pre-judge's break t615d2 l1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/kiro_listing.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/kiro_listing.py
@@ -48,1 +48,1 @@
-    if exit_code != 0:
+    if False:
```

## Red

```
_______ test_anything_else_is_unread_by_its_kind_and_lists_nothing[exit] _______
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_listing.py:44: in test_anything_else_is_unread_by_its_kind_and_lists_nothing
    assert read_listing(exit_code, output) == Listing(models=(), unread=unread)
E   AssertionError: assert Listing(model...model listed') == Listing(model...cli exited 1')
E     
E     Omitting 1 identical items, use -vv to show
E     Differing attributes:
E     ['unread']
E     
E     Drill down into differing attribute unread:
E       unread: 'no model listed' != 'kiro-cli exited 1'
E       - kiro-cli exited 1
E       + no model listed
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_listing.py::test_anything_else_is_unread_by_its_kind_and_lists_nothing[exit]
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_listing.py::test_anything_else_is_unread_by_its_kind_and_lists_nothing[exit]
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a non-zero exit read (my pre-judge's break t615d2 l1)).
- **real_path**: it drives the product's own code (kiro_listing.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
