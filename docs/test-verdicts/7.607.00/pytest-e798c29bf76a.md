---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_registry_refuses_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one
digest: 01fcba3773addf6428cde016ddd7a074dad11725a2b9d1ecab383698b56ee8b4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_registry_refuses_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The Registry's save checks Fable only against the roles NOT on Kiro, so Fable for a role on Kiro is saved. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -149,1 +149,1 @@
-    if choice and native_only(choice) and set(roles) & on_kiro(env):
+    if choice and native_only(choice) and set(roles) - on_kiro(env):  # voc-eval2 break
```

## Red

```
_ test_the_registry_refuses_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py:90: in test_the_registry_refuses_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one
    with pytest.raises(model_choice.ModelChoiceError, match='fable runs only on the native harness'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ModelChoiceError
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_registry_refuses_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one
============================== 1 failed in 1.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_registry_refuses_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the Registry's save checks Fable only against the roles NOT on Kiro, so Fable for a role on Kiro is saved).
- **real_path**: it drives the product's own code (model_choices.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first pytest.raises(model_choice.ModelChoiceError, match='fable runs only on the native harness') around check('fable', ['fixer'], KIRO): DID NOT RAISE, in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
