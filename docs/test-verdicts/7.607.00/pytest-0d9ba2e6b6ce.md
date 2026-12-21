---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_a_run_whose_role_on_kiro_would_run_fable_is_refused_at_its_start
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_a_run_whose_role_on_kiro_would_run_fable_is_refused_at_its_start
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The run's start checks for Fable only the roles not on Kiro, so a role on Kiro that would run Fable starts. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -1077,1 +1077,1 @@
-    for role in sorted(launched & kiro):
+    for role in sorted(launched - kiro):  # voc-eval2 break
```

## Red

```
____ test_a_run_whose_role_on_kiro_would_run_fable_is_refused_at_its_start _____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py:102: in test_a_run_whose_role_on_kiro_would_run_fable_is_refused_at_its_start
    with pytest.raises(RuntimeRefused, match='the builder runs on Kiro: fable runs only on the native harness'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'the builder runs on Kiro: fable runs only on the native harness'
E     Actual message: 'the coach runs on Kiro: fable runs only on the native harness: Kiro does not run it here. Choose it for a role on the native harness, or choose another model.'
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_a_run_whose_role_on_kiro_would_run_fable_is_refused_at_its_start
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_a_run_whose_role_on_kiro_would_run_fable_is_refused_at_its_start
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the run's start checks for Fable only the roles not on Kiro, so a role on Kiro that would run Fable starts).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first pytest.raises(RuntimeRefused, match='the builder runs on Kiro: ...') around handler._refuse_native('fable', {}, ''): DID NOT RAISE, in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
