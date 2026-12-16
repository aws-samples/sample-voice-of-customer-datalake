---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
digest: 41fbe968d8f4c0b04cc6bf2e2a9bc592c8c652ecc028b3a1d2ef587cecb00861
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

3h-M2, a blocker family's step: the Radar's reviews move into default (the Mac's 19:43; on voc-mp-c's 7.427.00, the radar step, which the lead carries first).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar_reviews.py`, `_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#.+|category_sentiment#.+#[^#]+')` became `_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#[^#]+|category_sentiment#[^#]+#[^#]+')  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -51,7 +51,7 @@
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

```
_ test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:228: in test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
    assert (report['status'], report.get('outcome')) == ('ready', 'copied'), report
E   AssertionError: {'status': 'refused', 'step': 'radar-reviews', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('refused', None) == ('ready', 'copied')
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

The writer's own rows (shared/radar_store.py ``radar_item`` and ``store_item``: the review, its marker and its counters in one transaction), for a brand keyed from a name in another script, a label the model wrote in its own words and a category whose name holds ``#``: every one is a form the family has, copied, never refused. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.435.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.435.00: 7.560.00 (75e92aa4a, the freeze fix and the REJECT rewrites) edited this test's file (test_migrate_copy_radar_reviews.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
