---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar_reviews.py`, `_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#.+|category_sentiment#.+#[^#]+')` became `_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#[^#]+|category_sentiment#[^#]+#[^#]+')  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
index d81253e13..94a3503ac 100644
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -52,7 +52,7 @@ MARKER_ORPHAN: Final = 'radar_marker_orphan'
 LINKS: Final = ('s3_raw_uri', 'also_in_files')
 #: The counters' metrics (shared/radar_store.py ``_metrics`` and the daily total). A label is the model's own text
 #: (one segment: the writer adds it last); a category is a config name and may hold anything, ``#`` too.
-_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#.+|category_sentiment#.+#[^#]+')
+_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#[^#]+|category_sentiment#[^#]+#[^#]+')  # voc-eval3 break
 #: The feedback item's index keys a review drops (shared/radar_store.py ``_FEEDBACK_INDEX_KEYS``: voc-radar has no
 #: index); a review written before the writer dropped ``gsi4pk`` and ``gsi5pk`` still holds them, the deployment's.
 INDEX_KEYS: Final = ('gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk', 'gsi3pk', 'gsi3sk', 'gsi4pk', 'gsi5pk')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category _
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:228: in test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
    assert (report['status'], report.get('outcome')) == ('ready', 'copied'), report
E   AssertionError: {'status': 'refused', 'step': 'radar-reviews', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('refused', None) == ('ready', 'copied')
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,567+0000","service":"test-shared","workspace_id":"ws_01M9ARCS1KGZMH52776BCSWCK1"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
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

============================== 1 passed in 0.79s ===============================
```

## Reasons

The writer's own rows (shared/radar_store.py ``radar_item`` and ``store_item``: the review, its marker and its counters in one transaction), for a brand keyed from a name in another script, a label the model wrote in its own words and a category whose name holds ``#``: every one is a form the family has, copied, never refused. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
