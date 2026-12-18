---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409
digest: 26855997c05f8a15cd3033c96aacc0af42a857a500b16eddc18cb9f480db89b7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

C2 no under-way check before the put (my pre-judge's break t615d2b2 c2c). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_kiro_listing.py
+++ b/voc-datalake/lambda/shared/engineering_kiro_listing.py
@@ -88,1 +88,1 @@
-        if not ended and now - _started_at(listing) < CAP_SECONDS:
+        if False:
```

## Red

```
_ test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409 _
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py:204: in test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409
    assert (status, 'may be under way' in str(body), 'listing' in _lock(), again,
E   AssertionError: assert (503, True, T...', 'unknown']) == (503, True, T...', 'unknown'])
E     
E     At index 3 diff: 202 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409
============================== 1 failed in 2.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409
============================== 1 passed in 2.76s ===============================
```

```
============================== 1 passed in 2.69s ===============================
```

```
============================== 1 passed in 2.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (c2 no under-way check before the put (my pre-judge's break t615d2b2 c2c)).
- **real_path**: it drives the product's own code (engineering_kiro_listing.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
