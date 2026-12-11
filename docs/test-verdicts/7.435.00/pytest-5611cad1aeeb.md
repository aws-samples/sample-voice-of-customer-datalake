---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_each_partition_is_listed_in_defaults_owner_list_before_its_rows
digest: 636010b23bb9ced169d15c057186e48ce6433c9d3b9404974db5d81370ac4db7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h-M2, a blocker family's step: the Radar's reviews move into default (the Mac's 19:43; on voc-mp-c's 7.427.00, the radar step, which the lead carries first).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_each_partition_is_listed_in_defaults_owner_list_before_its_rows
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/scripts/workspaces/migration_copy.py`, `('voc-radar', 'radar_reviews'): _radar_listing,` became `# voc-eval3 break: the reviews not listed`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index 50eef7361..f2effab2f 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -579,7 +579,7 @@ LISTINGS: Final[Mapping[tuple[str, str], Listing]] = {('voc-aggregates', 'user_c
                                                       ('voc-watermarks', 'email_intake'): _email_intake_listing,
                                                       ('voc-conversations', 'conversations'): _conversants_listing,
                                                       ('voc-radar', 'radar'): _radar_listing,
-                                                      ('voc-radar', 'radar_reviews'): _radar_listing,
+                                                      # voc-eval3 break: the reviews not listed
                                                       ('voc-agents', 'agents'): _agents_listing,
                                                       ('voc-agents', 'agent_runs'): _runs_listing}
 #: By table and family: a family name may have forms in more than one table (``projects``: voc-projects and a
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_each_partition_is_listed_in_defaults_owner_list_before_its_rows _____
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:173: in test_each_partition_is_listed_in_defaults_owner_list_before_its_rows
    assert listed >= partitions
E   AssertionError: assert set() >= {'WS#ws_01M9J...RADARID#acme'}
E     
E     Extra items in the right set:
E     'WS#ws_01M9JFJY2TT2VFKGYZ5XFHH9H0#RADAR#acme#daily_sentiment#negative'
E     'WS#ws_01M9JFJY2TT2VFKGYZ5XFHH9H0#RADAR#acme#category_sentiment#delivery#negative'
E     'WS#ws_01M9JFJY2TT2VFKGYZ5XFHH9H0#RADAR#acme#daily_total'
E     'WS#ws_01M9JFJY2TT2VFKGYZ5XFHH9H0#RADAR#acme#ITEMS#2026-11'
E     'WS#ws_01M9JFJY2TT2VFKGYZ5XFHH9H0#RADARID#acme'
E     'WS#ws_01M9JFJY2TT2VFKGYZ5XFHH9H0#RADAR#acme#daily_category#delivery'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,606+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2TT2VFKGYZ5XFHH9H0"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_each_partition_is_listed_in_defaults_owner_list_before_its_rows
============================== 1 failed in 0.93s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.89s ===============================
```

## Reasons

`test_each_partition_is_listed_in_defaults_owner_list_before_its_rows`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
