---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
digest: 5ee2de5aa3a876f012a6da5e47ba838f7af0922773222e19997a6324537bb4b4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

Readiness's settings ignore the stored judgement setting (always off). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/readiness_aws.py
+++ b/voc-datalake/lambda/engineering/readiness_aws.py
@@ -83,1 +83,1 @@
-        applied = judgement_fable.applied(judgement or judgement_fable.Setting(), env, ()).choices
+        applied = judgement_fable.applied(judgement_fable.Setting(), env, ()).choices
```

## Red

```
_ test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:518: in test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
    assert (on.status, FABLE in on.detail, 'Chosen:' in on.detail) == ('pass', True, False)
E   AssertionError: assert ('pass', False, False) == ('pass', True, False)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (readiness and the judgement seats' Fable setting)'s rules, the one the break above breaks (readiness's settings ignore the stored judgement setting (always off)).
- **real_path**: it drives the product's own code (readiness_aws.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
