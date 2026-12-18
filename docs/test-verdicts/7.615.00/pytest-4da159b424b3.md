---
item: 7.615.00
test: voc-datalake/lambda/engineering/test/test_kiro_models.py::test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order[both]
digest: 1822575be65f2ae8ae163ece6de49cef3c5c8cfb3509ad31243ed839a36e5371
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/test/test_kiro_models.py::test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order[both]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A third model offered (my pre-judge's break t615d2 m1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/kiro_models.py
+++ b/voc-datalake/lambda/engineering/kiro_models.py
@@ -38,1 +38,1 @@
-    offered = [name for name in order if name in listed]
+    offered = [name for name in order if name in listed] + [name for name in sorted(listed) if name not in order]
```

## Red

```
__ test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order[both] ___
<scratch>/voc-datalake/lambda/engineering/test/test_kiro_models.py:28: in test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order
    assert pick(DEFAULTS, listed) == expected
E   AssertionError: assert KiroPick(main... on_kiro=True) == KiroPick(main... on_kiro=True)
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['backup']
E     
E     Drill down into differing attribute backup:
E       backup: None != 'claude-sonnet-5.5'
FAILED <scratch>/voc-datalake/lambda/engineering/test/test_kiro_models.py::test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order[both]
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/test/test_kiro_models.py::test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order[both]
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a third model offered (my pre-judge's break t615d2 m1)).
- **real_path**: it drives the product's own code (kiro_models.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
