---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_with_no_listing_every_role_shows_its_defaults_and_stays_native
digest: c5429ef354853a0a723e2eebc806884138b6d970c2c243e522ac79971574f5a4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_with_no_listing_every_role_shows_its_defaults_and_stays_native
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The backup before the main (my pre-judge's break t615d2 m2). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/kiro_models.py
+++ b/voc-datalake/lambda/engineering/kiro_models.py
@@ -37,1 +37,1 @@
-    order = (main, backup)
+    order = (backup, main)
```

## Red

```
_____ test_with_no_listing_every_role_shows_its_defaults_and_stays_native ______
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py:38: in test_with_no_listing_every_role_shows_its_defaults_and_stays_native
    assert (cards['fixer'], cards['coach']) == ({
E   AssertionError: assert ({'defaults':...], ...}, None) == ({'defaults':...], ...}, None)
E     
E     At index 0 diff: {'defaults': {'main': 'claude-sonnet-5.5', 'backup': 'claude-opus-5.5'}, 'main': None, 'backup': None, 'not_listed': ['claude-opus-5.5', 'claude-sonnet-5.5'], 'on_kiro': False, 'listed_at': None, 'key_set': False} != {'defaults': {'main': 'claude-sonnet-5.5', 'backup': 'claude-opus-5.5'}, 'main': None, 'backup': None, 'not_listed': ['claude-sonnet-5.5', 'claude-opus-5.5'], 'on_kiro': False, 'listed_at': None, 'key_set': False}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_with_no_listing_every_role_shows_its_defaults_and_stays_native
============================== 1 failed in 2.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_with_no_listing_every_role_shows_its_defaults_and_stays_native
============================== 1 passed in 2.16s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

```
============================== 1 passed in 2.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the backup before the main (my pre-judge's break t615d2 m2)).
- **real_path**: it drives the product's own code (kiro_models.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
