---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll
digest: 6da46a0ec6ba0d7fa51b9deebce64091c8895929f67f9cc36fd7715a026922cb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

C1 no terminate at all (my pre-judge's break t615d2b2 c1a). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/kiro_models_run.py
+++ b/voc-datalake/lambda/engineering/runtime/kiro_models_run.py
@@ -214,1 +214,1 @@
-        if held.vm is not None and not held.handed:
+        if False:
```

## Red

```
___ test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll ___
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py:166: in test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll
    assert (answer, [row['unread'] for row in rows], runtime.named('poll_exec'), runtime.named('terminate')) == (
E   AssertionError: assert ({'outcome': ...tes'], [], []) == ({'outcome': ... [], ['vm-1'])
E     
E     At index 3 diff: [] != ['vm-1']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (c1 no terminate at all (my pre-judge's break t615d2b2 c1a)).
- **real_path**: it drives the product's own code (kiro_models_run.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
