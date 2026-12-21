---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model
digest: 4d9c1b33accc8fc360209dc9650c0e35e848f9f8715e388d189dacb6753858e8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A call says it fell back when it ran the model it asked for, and not when the check moved it. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/converse.py
+++ b/voc-datalake/lambda/shared/converse.py
@@ -159,1 +159,1 @@
-        return self.requested_model_id is not None and self.model_id != self.requested_model_id
+        return self.requested_model_id is not None and self.model_id == self.requested_model_id
```

## Red

```
_ test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model __
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py:239: in test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model
    assert (result.model_id, result.requested_model_id, result.model_fallback) == (HAIKU45, HAIKU55, True)
E   AssertionError: assert ('global.anth...u-5-5', False) == ('global.anth...ku-5-5', True)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model
============================== 1 failed in 1.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.79s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a call says it fell back when it ran the model it asked for, and not when the check moved it).
- **real_path**: it drives the product's own code (converse.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
