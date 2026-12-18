---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_supervisor.py::test_a_kiro_session_and_its_renewal_are_assumed_with_no_session_policy
digest: bc4f9e90f33abcf1429fe821edfc26dc447cd77136682cdb8287ca1d318ed439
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_supervisor.py::test_a_kiro_session_and_its_renewal_are_assumed_with_no_session_policy
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A Kiro session given the native policy (my pre-judge's break t7615c-py 0). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/launcher.py
+++ b/voc-datalake/lambda/engineering/runtime/launcher.py
@@ -109,1 +109,1 @@
-        policy = {} if kiro else {'Policy': _NATIVE_POLICY_TEXT}
+        policy = {'Policy': _NATIVE_POLICY_TEXT}
```

## Red

```
____ test_a_kiro_session_and_its_renewal_are_assumed_with_no_session_policy ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_supervisor.py:516: in test_a_kiro_session_and_its_renewal_are_assumed_with_no_session_policy
    assert (len(world.sts.calls) >= 2, ['Policy' in call for call in world.sts.calls]) == (
E   assert (True, [True, True]) == (True, [False, False])
E     
E     At index 1 diff: [True, True] != [False, False]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_supervisor.py::test_a_kiro_session_and_its_renewal_are_assumed_with_no_session_policy
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_supervisor.py::test_a_kiro_session_and_its_renewal_are_assumed_with_no_session_policy
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a Kiro session given the native policy (my pre-judge's break t7615c-py 0)).
- **real_path**: it drives the product's own code (launcher.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
