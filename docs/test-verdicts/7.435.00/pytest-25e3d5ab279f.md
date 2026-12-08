---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_running_scan_refuses_the_step
digest: 7d6e6a738995d067f1a7c432e2f98c83e5186a1410c638ce89814af37c2c077f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 20bf0436faf0ed836b753e629ea572bb45a8814e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_running_scan_refuses_the_step
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar_reviews.py`, `try:; radar_rules.scan_running(now, read_lock, {radar_rules.FAMILY: rows}); except radar_rules.Refused as refused:; raise Refused(refused.reason) from refused` became `# voc-eval3 break: no scan check`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
index d81253e13..2d92c8bd6 100644
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -152,10 +152,7 @@ def page_guard(now: Callable[[], datetime], read_lock: Callable[[], Mapping[str,
     rows = by_family.get(FAMILY) or ()
     if not rows:
         return
-    try:
-        radar_rules.scan_running(now, read_lock, {radar_rules.FAMILY: rows})
-    except radar_rules.Refused as refused:
-        raise Refused(refused.reason) from refused
+    # voc-eval3 break: no scan check
     for row in rows:
         source_pk, source_sk = str(row['pk']), str(row['sk'])
         if kind_of(source_pk, source_sk) != 'marker':
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________________ test_a_running_scan_refuses_the_step _____________________
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:261: in test_a_running_scan_refuses_the_step
    assert (report['status'], report['reason']) == ('refused', 'radar_scan_running')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,579+0000","service":"test-shared","workspace_id":"ws_01M9ARCS1Z727CT03V7BZ1GFBJ"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_running_scan_refuses_the_step
============================== 1 failed in 0.87s ===============================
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

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

`test_a_running_scan_refuses_the_step`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
