---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native[sol-gpt-5.6-sol]
digest: 1835b7fd5d7f126a5757ba75ed1d91c93b5b6780c9608e48f8b7fef8900578f9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 12f9613e8d27930df7165dd2accf0b2865e263e1
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native[sol-gpt-5.6-sol]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A Kiro-only GPT choice on the native harness is refused with the generic not-enabled words instead of its own. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -153,1 +153,1 @@
-    if model in KIRO_ONLY:
+    if False:  # voc-eval2 break
```

## Red

```
_ test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native[sol-gpt-5.6-sol] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py:73: in test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native
    with pytest.raises(RuntimeRefused, match=f'{choice} is a Kiro model \\({kiro}\\): it runs only for a role on the '
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'sol is a Kiro model \\(gpt-5.6-sol\\): it runs only for a role on the Kiro harness'
E     Actual message: "sol isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices (docs/deployment.md)."
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native[sol-gpt-5.6-sol]
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_choice.py::test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native[sol-gpt-5.6-sol]
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a Kiro-only GPT choice on the native harness is refused with the generic not-enabled words instead of its own).
- **real_path**: it drives the product's own code (model_choice.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's last pytest.raises(RuntimeRefused, match='sol is a Kiro model \(gpt-5.6-sol\) ...') fails on its regex (the message is "sol isn't enabled in this deployment ...").
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8fe7cd1c at 12f9613e8d27930df7165dd2accf0b2865e263e1 with voc-mp-e's 2713e4530 applied, unstaged (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
