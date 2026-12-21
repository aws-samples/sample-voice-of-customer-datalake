---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_model_passed_over_records_its_fallback_to_the_next
digest: 4f546a099c218ab8d561122b6c5cbc38ff01ada094e066fc40b92bff7299f107
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_model_passed_over_records_its_fallback_to_the_next
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The walk moving on from a failed model is not recorded as a fallback. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_fallback.py
+++ b/voc-datalake/lambda/shared/model_fallback.py
@@ -201,2 +201,1 @@
-                if index + 1 < len(ordered):  # (the walk moved on from it: recorded, as from any model)
-                    record_fallback(surface, model, ordered[index + 1], reason(error))
+                pass
```

## Red

```
_______ test_a_failed_model_passed_over_records_its_fallback_to_the_next _______
<scratch>/voc-datalake/lambda/shared/test/test_model_fallback.py:330: in test_a_failed_model_passed_over_records_its_fallback_to_the_next
    assert (served, [call.args[1:3] for call in recorded.call_args_list]) == (
E   AssertionError: assert (('global.ant...-haiku-5-5')]) == (('global.ant...51001-v1:0')])
E     
E     At index 1 diff: [('global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-haiku-5-5')] != [('global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-haiku-5-5'), ('global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-haiku-4-5-20251001-v1:0')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_model_passed_over_records_its_fallback_to_the_next
============================== 1 failed in 2.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_model_passed_over_records_its_fallback_to_the_next
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.76s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the walk moving on from a failed model is not recorded as a fallback).
- **real_path**: it drives the product's own code (model_fallback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 25887c96 at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
