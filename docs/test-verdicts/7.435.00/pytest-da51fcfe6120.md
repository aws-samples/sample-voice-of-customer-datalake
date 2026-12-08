---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_step_refuses_before_the_objects_walk_ends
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_step_refuses_before_the_objects_walk_ends
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if step in (FEEDBACK_STEP, RADAR_REVIEWS_STEP) and not _objects_walk_done(store, found):` became `if step == FEEDBACK_STEP and not _objects_walk_done(store, found):  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 08cf8b99d..f3aec7c33 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1878,7 +1878,7 @@ def copy_step(step: str) -> Callable[..., dict[str, Any]]:
         if not store.has_table(table):
             # Nothing walked and no checkpoint written: a deploy that adds the table later is copied by a rerun.
             return report(m1.READY, outcome=TABLE_NOT_DEPLOYED, workspace_id=found)
-        if step in (FEEDBACK_STEP, RADAR_REVIEWS_STEP) and not _objects_walk_done(store, found):
+        if step == FEEDBACK_STEP and not _objects_walk_done(store, found):  # voc-eval3 break
             # The items' objects are the object copy's to copy: this step copies only those written since its walk, so
             # a page never holds the lock while it copies a whole bucket (the dry run refuses too, as --apply would).
             return report(m1.REFUSED, reason=OBJECTS_NOT_DONE, workspace_id=found)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_the_step_refuses_before_the_objects_walk_ends ______________
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:181: in test_the_step_refuses_before_the_objects_walk_ends
    assert (report['status'], report['reason']) == ('refused', 'objects_not_done')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,548+0000","service":"test-shared","workspace_id":"ws_01M9ARCS11887MFPMTRCM0FJER"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_step_refuses_before_the_objects_walk_ends
============================== 1 failed in 0.81s ===============================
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

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_the_step_refuses_before_the_objects_walk_ends`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
