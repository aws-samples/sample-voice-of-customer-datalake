---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_the_listing_shown_is_only_the_key_stored_nows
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_the_listing_shown_is_only_the_key_stored_nows
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A listing of a key replaced or removed since is still shown. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_kiro_listing.py
+++ b/voc-datalake/lambda/shared/engineering_kiro_listing.py
@@ -129,1 +129,1 @@
-    if shown is None or of is None or not key_at or of.get('key_at') != key_at:
+    if shown is None or of is None:
```

## Red

```
______________ test_the_listing_shown_is_only_the_key_stored_nows ______________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py:233: in test_the_listing_shown_is_only_the_key_stored_nows
    assert (first, replaced['models'], replaced['under_way'], relisted, removed['models'], removed['under_way'],
E   AssertionError: assert (['claude-opu...], False, ...) == (['claude-opu...], False, ...)
E     
E     At index 1 diff: ['claude-opus-5.5'] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_the_listing_shown_is_only_the_key_stored_nows
============================== 1 failed in 2.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_the_listing_shown_is_only_the_key_stored_nows
============================== 1 passed in 2.89s ===============================
```

```
============================== 1 passed in 2.78s ===============================
```

```
============================== 1 passed in 2.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a listing of a key replaced or removed since is still shown).
- **real_path**: it drives the product's own code (engineering_kiro_listing.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its tuple gets the old key's models after the replace.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
