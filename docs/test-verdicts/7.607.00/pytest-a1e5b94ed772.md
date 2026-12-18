---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_is_the_kiro_sessions_effort
digest: bb88ac1ee9b54adafd1966c3e151ffd2ca8ebbff80c2f2897ef3fc98ce5a7325
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_is_the_kiro_sessions_effort
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A Kiro session ignores the card's --effort and runs at the model's table level. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/kiro.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/kiro.py
@@ -780,1 +780,1 @@
-        wanted = (self.adapter.effort if model in KIRO_EFFORT else '') or KIRO_EFFORT.get(model, '')
+        wanted = KIRO_EFFORT.get(model, '')  # voc-eval2 break
```

## Red

```
_______________ test_a_cards_effort_is_the_kiro_sessions_effort ________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py:534: in test_a_cards_effort_is_the_kiro_sessions_effort
    assert ([(e['configured'], e['value']) for e in _log(log) if 'configured' in e],
E   AssertionError: assert ([('mode', 'f...edium effort') == ([('mode', 'f... high effort')
E     
E     At index 0 diff: [('mode', 'fixer'), ('model', 'claude-opus-5.5')] != [('mode', 'fixer'), ('model', 'claude-opus-5.5'), ('effortLevel', 'high')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_is_the_kiro_sessions_effort
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_is_the_kiro_sessions_effort
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a Kiro session ignores the card's --effort and runs at the model's table level).
- **real_path**: it drives the product's own code (kiro.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's second assert fails: no ('effortLevel', 'high') is configured and the step says 'at medium effort' (the first, == 'done', passes).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
