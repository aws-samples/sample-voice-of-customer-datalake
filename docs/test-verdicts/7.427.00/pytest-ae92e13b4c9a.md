---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_each_brands_partition_is_listed_in_defaults_owner_list
digest: 173c8854adebb13794c5ad827b6d22bbbb1cbe73bf17c42a96f052d010112eb7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -462,7 +462,7 @@ def _radar_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any]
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_each_brands_partition_is_listed_in_defaults_owner_list __________
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:102: in test_each_brands_partition_is_listed_in_defaults_owner_list
    assert owned == {f'WS#{ws}#RADARSCAN#acme', f'WS#{ws}#RELEASE#acme'}
E   AssertionError: assert set() == {'WS#ws_01M9J...RELEASE#acme'}
E     
E     Extra items in the right set:
E     'WS#ws_01M9JFJY1Y9EMNF3PTGMJ5R4QK#RADARSCAN#acme'
E     'WS#ws_01M9JFJY1Y9EMNF3PTGMJ5R4QK#RELEASE#acme'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,578+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1Y9EMNF3PTGMJ5R4QK"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_each_brands_partition_is_listed_in_defaults_owner_list
============================== 1 failed in 0.80s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_each_brands_partition_is_listed_in_defaults_owner_list`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
