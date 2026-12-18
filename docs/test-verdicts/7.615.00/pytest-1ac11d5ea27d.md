---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for
digest: bb88ac1ee9b54adafd1966c3e151ffd2ca8ebbff80c2f2897ef3fc98ce5a7325
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The answering model claimed as read (my pre-judge's break t615d2d 0). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/kiro.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/kiro.py
@@ -900,1 +900,1 @@
-                    model_source='unverified', asked=self.metered_model or None)
+                    model_source='kiro', asked=self.metered_model or None)
```

## Red

```
_ test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py:527: in test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for
    assert ends == [{'answered_by': None, 'model_source': 'unverified', 'asked': 'claude-sonnet-5.5'}]
E   AssertionError: assert [{'answered_b...-sonnet-5.5'}] == [{'answered_b...-sonnet-5.5'}]
E     
E     At index 0 diff: {'answered_by': None, 'model_source': 'kiro', 'asked': 'claude-sonnet-5.5'} != {'answered_by': None, 'model_source': 'unverified', 'asked': 'claude-sonnet-5.5'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the answering model claimed as read (my pre-judge's break t615d2d 0)).
- **real_path**: it drives the product's own code (kiro.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
