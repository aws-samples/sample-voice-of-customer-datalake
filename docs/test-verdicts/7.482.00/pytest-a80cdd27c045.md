---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_asks_land_on_defaults_form_listed_first_and_nothing_else_is_copied
digest: 1cca9b7e2f1e64bbf2ee6e12c2697d2005bb479d4afdba85cdbf41a4842cb9a2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M2 copies the deployment's asks into default: each ask's partition, its recipients and their mirrors land on default's workspace form (7.482.00), each partition listed in default's index first, and p…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_asks_land_on_defaults_form_listed_first_and_nothing_else_is_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

the asks' transform upper-cases created_by_email

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1148,6 +1148,8 @@
     if index is not None and str(index).split('#', 2)[-1] != ASKS_LISTING_INDEX:
         raise copier.ItemRefused('participant_asks', UNKNOWN_LISTING_INDEX)
     _listed_or_refused('voc-participants', 'participant_asks', item)
+    if 'created_by_email' in item:  # voc-eval break
+        item['created_by_email'] = str(item['created_by_email']).upper()  # voc-eval break
     return item
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_asks_land_on_defaults_form_listed_first_and_nothing_else_is_copied __
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:94: in test_the_asks_land_on_defaults_form_listed_first_and_nothing_else_is_copied
    assert (meta['gsi1pk'], meta['gsi1sk'], meta['created_by_email']) == (f'{prefix}ASKS', META['gsi1sk'],
E   AssertionError: assert ('WS#ws_01M9D...@EXAMPLE.COM') == ('WS#ws_01M9D...@example.com')
E     
E     At index 2 diff: 'ADA@EXAMPLE.COM' != 'ada@example.com'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:01,381+0000","service":"test-shared","workspace_id":"ws_01M9DASGTXDGCZZQXSS8YMWMMN"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_asks_land_on_defaults_form_listed_first_and_nothing_else_is_copied
============================== 1 failed in 1.89s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 1.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 1.07s ===============================
```

## Reasons

- **Tests the item.** The asks land on defaults form listed first and nothing else is copied.
- **Real path.** The real M2 copy step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the asks' transform upper-cases created_by_email), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval (its 09:06): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
