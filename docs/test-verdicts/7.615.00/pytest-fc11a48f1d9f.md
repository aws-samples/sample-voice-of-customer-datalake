---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_two_starts_racing_over_an_ended_listing_take_one_lock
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_two_starts_racing_over_an_ended_listing_take_one_lock
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

C2 the lock put unconditional over an ended listing (my pre-judge's break t615d2b2 c2b). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_kiro_listing.py
+++ b/voc-datalake/lambda/shared/engineering_kiro_listing.py
@@ -92,1 +92,1 @@
-        condition, values = 'listing.id = :seen', {':seen': listing['id']}
+        condition, values = 'attribute_exists(pk) OR attribute_not_exists(pk)', {}
```

## Red

```
__________ test_two_starts_racing_over_an_ended_listing_take_one_lock __________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py:139: in test_two_starts_racing_over_an_ended_listing_take_one_lock
    with pytest.raises(listing.ListingUnderWay):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ListingUnderWay
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_two_starts_racing_over_an_ended_listing_take_one_lock
============================== 1 failed in 2.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_two_starts_racing_over_an_ended_listing_take_one_lock
============================== 1 passed in 2.13s ===============================
```

```
============================== 1 passed in 2.09s ===============================
```

```
============================== 1 passed in 2.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (c2 the lock put unconditional over an ended listing (my pre-judge's break t615d2b2 c2b)).
- **real_path**: it drives the product's own code (engineering_kiro_listing.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
