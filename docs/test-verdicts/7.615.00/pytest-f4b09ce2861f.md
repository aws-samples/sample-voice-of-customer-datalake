---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

Removing the key empties the listing's row again, its lock with it (the code before this fix). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_kiro_key.py
+++ b/voc-datalake/lambda/shared/engineering_kiro_key.py
@@ -194,1 +194,2 @@
-    logger.info('engineering: the Kiro key removed', extra={'kind': 'kiro_key.remove'})
+    table.put_item(Item={'pk': SETTINGS_PK, 'sk': 'KIRO_MODELS'})  # voc-eval2 break
+    logger.info('engineering: the Kiro key removed', extra={'kind': 'kiro_key.remove'})
```

## Red

```
_ test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing _
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py:294: in test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing
    assert (_lock()['listing']['id'], stored['listing']['status'], refreshed, len(stack['requests'])) == (
E   AssertionError: assert ('01MA4GC0PQJ...rted', 409, 2) == ('01MA4GC0NVH..._way', 409, 1)
E     
E     At index 0 diff: '01MA4GC0PQJYHTBXEP865103KQ' != '01MA4GC0NVHRQEJQ3ZXC4C5MYW'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing
============================== 1 failed in 2.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_refresh.py::test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing
============================== 1 passed in 2.82s ===============================
```

```
============================== 1 passed in 2.85s ===============================
```

```
============================== 1 passed in 2.87s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (removing the key empties the listing's row again, its lock with it (the code before this fix)).
- **real_path**: it drives the product's own code (engineering_kiro_key.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its tuple gets a new lock id, the store `started` and a second start.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
