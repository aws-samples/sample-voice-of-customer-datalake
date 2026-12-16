---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_each_brands_partition_is_listed_in_defaults_owner_list
digest: c08d44b3944e3883085c7d2999777ca9caf9469827e9dd5615dcc211bac04775
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the deployment's Radar into default: its scan, each brand's scan state and release timeline, and the settings a workspace has of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_each_brands_partition_is_listed_in_defaults_owner_list
```

## Break

In `voc-datalake/scripts/workspaces/migration_copy.py`, `if not pk.startswith(RADAR_BRAND_HEADS):` became `if True:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index e55e6c537..b3562d0af 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -526,7 +526,7 @@
     ``owned_row``), which default's hard delete reads (jobs/workspace_delete/sweeps.py ``_radar_partitions``); the
     fixed partitions (``RADARSCAN``, ``SETTINGS#radar``) list nothing: the delete sweeps them whole."""
     pk = str(item['pk'])
-    if not pk.startswith(RADAR_BRAND_HEADS):
+    if True:  # voc-eval3 break
         return None
     scope = WorkspaceScope(ws)
     return _listing_row(owned_row(scope, scope.prefix + pk), item, at)
```

## Red

```
_________ test_each_brands_partition_is_listed_in_defaults_owner_list __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:102: in test_each_brands_partition_is_listed_in_defaults_owner_list
    assert owned == {f'WS#{ws}#RADARSCAN#acme', f'WS#{ws}#RELEASE#acme'}
E   AssertionError: assert set() == {'WS#ws_01M9Z...RELEASE#acme'}
E     
E     Extra items in the right set:
E     'WS#ws_01M9ZBJH61C1TAJ10B33TAW120#RADARSCAN#acme'
E     'WS#ws_01M9ZBJH61C1TAJ10B33TAW120#RELEASE#acme'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_each_brands_partition_is_listed_in_defaults_owner_list
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_each_brands_partition_is_listed_in_defaults_owner_list
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

## Reasons

`test_each_brands_partition_is_listed_in_defaults_owner_list`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
