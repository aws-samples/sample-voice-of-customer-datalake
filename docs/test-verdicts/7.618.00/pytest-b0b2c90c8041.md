---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_a_check_of_other_models_than_those_offered_now_starts_the_check
digest: 2daaa7d191806ef34cfd201da9d002b1d6455d4857c36eb12954266199aab66a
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_a_check_of_other_models_than_those_offered_now_starts_the_check
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

A check of other models than those offered now is not stale. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -376,1 +376,1 @@
-    if frozenset(check.models) != offered_ids or any(_unreadable(e) for e in check.models.values()):
+    if any(_unreadable(e) for e in check.models.values()):
```

## Red

```
_____ test_a_check_of_other_models_than_those_offered_now_starts_the_check _____
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:262: in test_a_check_of_other_models_than_those_offered_now_starts_the_check
    assert _start_if_stale(table, invoke, offered_ids=frozenset({OPUS, LUNA}))[1] == model_check.STARTED
E   AssertionError: assert None == 'started'
E    +  where 'started' = model_check.STARTED
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_check_of_other_models_than_those_offered_now_starts_the_check
============================== 1 failed in 1.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_check_of_other_models_than_those_offered_now_starts_the_check
============================== 1 passed in 1.51s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (a check of other models than those offered now is not stale).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at b737a8ada: the Break above is the earlier one's rule on the code as 7.623.00 (S2a) left it (the same rule (a check of other models than those offered now is stale), on `_stale_by`, where S2a added an unreadable entry beside it); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
