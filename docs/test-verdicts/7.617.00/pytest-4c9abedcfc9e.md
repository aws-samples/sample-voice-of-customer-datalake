---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
digest: 3379986323bd28f728fad595b70e41ba4e5a91d2580c00748cb047c6174edb5d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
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
@@ -87,1 +87,1 @@
-        applied = judgement_fable.applied(judgement or judgement_fable.Setting(), env, listed).choices
+        applied = judgement_fable.applied(judgement_fable.Setting(), env, listed).choices
```

## Red

```
_ test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:523: in test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
    assert (on.status, FABLE in on.detail, 'Chosen:' in on.detail) == ('pass', True, False)
E   AssertionError: assert ('pass', False, False) == ('pass', True, False)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.03s ===============================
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
- **Refitted** by voc-eval2/1 at 956c28fc7da744168f48f4d877bf66b90526081d: the Break above is the earlier one's rule on the code as 7.625.00's S3 left it (the same rule (readiness reads the judgement setting it is given), on the call as S3 left it, which now passes the listed models); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
