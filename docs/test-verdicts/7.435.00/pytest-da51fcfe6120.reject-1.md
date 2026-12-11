---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_step_refuses_before_the_objects_walk_ends
digest: 636010b23bb9ced169d15c057186e48ce6433c9d3b9404974db5d81370ac4db7
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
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

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
______________ test_the_step_refuses_before_the_objects_walk_ends ______________
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:181: in test_the_step_refuses_before_the_objects_walk_ends
    assert (report['status'], report['reason']) == ('refused', 'objects_not_done')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,602+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2PG679P9E24J184AVW"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_step_refuses_before_the_objects_walk_ends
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

============================== 1 passed in 0.82s ===============================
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

## Reasons

`test_the_step_refuses_before_the_objects_walk_ends`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: 'reason'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that radar-reviews refuses before the objects walk has ended (objects_not_done); every break of it (the step left out of the gate in copy_step, or _objects_walk_done answering done) lets the walk go on, and in the test's world the review's object copy is already in the bucket, so the step returns a ready 'copied' report with no 'reason' key and the test's `report['reason']` raises KeyError before its assert. Only a refusal under another reason would keep the key, which breaks the naming, not this rule.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** In test_the_step_refuses_before_the_objects_walk_ends, read report.get('reason') and say the report: `assert (report['status'], report.get('reason')) == ('refused', 'objects_not_done'), report`.
