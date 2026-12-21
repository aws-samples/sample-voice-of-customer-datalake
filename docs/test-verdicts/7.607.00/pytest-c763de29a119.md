---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_no_name_that_merely_contains_fable_is_taken_for_it
digest: 1f1da7891ff283d088d807500219239cfc0c399d10fb3addbb1cff5e4dfed605
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_no_name_that_merely_contains_fable_is_taken_for_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The Fable pattern loses its token boundaries, so any id that merely contains 'fable' (vendor.unfable-1) is taken for Fable. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -71,1 +71,1 @@
-_FABLE = re.compile(r'(?:\A|[^a-z])fable(?:[^a-z]|\Z)')
+_FABLE = re.compile(r'fable')  # voc-eval2 break
```

## Red

```
___________ test_no_name_that_merely_contains_fable_is_taken_for_it ____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py:84: in test_no_name_that_merely_contains_fable_is_taken_for_it
    assert not model_choice.native_only('vendor.unfable-1')
E   AssertionError: assert not True
E    +  where True = <function native_only at 0xf55a4a889fe0>('vendor.unfable-1')
E    +    where <function native_only at 0xf55a4a889fe0> = model_choice.native_only
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_no_name_that_merely_contains_fable_is_taken_for_it
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_no_name_that_merely_contains_fable_is_taken_for_it
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the Fable pattern loses its token boundaries, so any id that merely contains 'fable' (vendor.unfable-1) is taken for Fable).
- **real_path**: it drives the product's own code (model_choice.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert not model_choice.native_only('vendor.unfable-1'), in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
