---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar_reviews.py`, `if read_source({'pk': item_pk, 'sk': item_sk}) is None:` became `if read_source({'pk': item_pk, 'sk': item_sk}) is None and False:  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
index d81253e13..1adb12aa9 100644
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -161,5 +161,5 @@ def page_guard(now: Callable[[], datetime], read_lock: Callable[[], Mapping[str,
         if kind_of(source_pk, source_sk) != 'marker':
             continue
         item_pk, item_sk = _review_of(row, source_pk.removeprefix(MARKER_PREFIX))
-        if read_source({'pk': item_pk, 'sk': item_sk}) is None:
+        if read_source({'pk': item_pk, 'sk': item_sk}) is None and False:  # voc-eval3 break
             raise Refused(MARKER_ORPHAN)
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
_ test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan] __
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:206: in test_a_row_the_family_does_not_have_refuses_before_any_write
    assert (report['status'], report['reason'], report.get('family')) == ('refused', reason, FAMILY)
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,591+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2BR309Q96XY3JRGEZW"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
============================== 1 failed in 0.84s ===============================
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

============================== 1 passed in 0.83s ===============================
```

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

============================== 1 passed in 0.80s ===============================
```

## Reasons

`test_a_row_the_family_does_not_have_refuses_before_any_write`: as its name says. This case: `marker-orphan`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: 'reason'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that a marker whose review the deployment does not hold refuses the step (radar_marker_orphan); every break of it (the get skipped, its answer ignored, the wrong key read) lets the orphan marker through, and since review_row copies a marker by its own form alone, the dry run and the apply both return a ready report with no 'reason' key, so the test's `report['reason']` raises KeyError before its assert. Only a refusal under another reason would keep the key, which is a different (naming) rule, not this one.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** In test_a_row_the_family_does_not_have_refuses_before_any_write, read report.get('reason') and say the report on failure: `assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, FAMILY), report`.
