---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_seats_split_between_the_harnesses_each_take_their_own_rule
digest: b608947a3738bcadacbea10e95cb3cb4aea89092eaa1d0d7eab648d4afb34b81
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_seats_split_between_the_harnesses_each_take_their_own_rule
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A Kiro seat takes the first listed model, Fable or not (my pre-judge's t616.json#j3). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/judgement_fable.py
+++ b/voc-datalake/lambda/engineering/judgement_fable.py
@@ -69,1 +69,1 @@
-    return next((name for name in listed if native_only(name)), None)
+    return next(iter(listed), None)
```

## Red

```
_______ test_seats_split_between_the_harnesses_each_take_their_own_rule ________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py:77: in test_seats_split_between_the_harnesses_each_take_their_own_rule
    assert (found.choices['hunter'], found.choices['coordinator']) == (KIRO_FABLE + 'claude-fable-5.2', 'fable')
E   AssertionError: assert ('kiro-fable:...5.5', 'fable') == ('kiro-fable:...5.2', 'fable')
E     
E     At index 0 diff: 'kiro-fable:claude-opus-5.5' != 'kiro-fable:claude-fable-5.2'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_seats_split_between_the_harnesses_each_take_their_own_rule
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_seats_split_between_the_harnesses_each_take_their_own_rule
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a Kiro seat takes the first listed model, Fable or not (my pre-judge's t616.json#j3)).
- **real_path**: it drives the product's own code (judgement_fable.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
