---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
digest: 667e9611963309517bf75364b40946f7f0f027dd09abc696218b4f9d09885713
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]'
```

## Break

The Break of its REJECT record (`pytest-6e3b022d4fef.reject-1.md`): the same rule broken, which the rewritten test now reports at its own assertion.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -160,5 +160,5 @@
         if kind_of(source_pk, source_sk) != 'marker':
             continue
         item_pk, item_sk = _review_of(row, source_pk.removeprefix(MARKER_PREFIX))
-        if read_source({'pk': item_pk, 'sk': item_sk}) is None:
+        if read_source({'pk': item_pk, 'sk': item_sk}) is None and False:  # voc-eval3 break
             raise Refused(MARKER_ORPHAN)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:206: in test_a_row_the_family_does_not_have_refuses_before_any_write
E   AssertionError: {'status': 'ready', 'step': 'radar-reviews', 'applied': False, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None, None) == ('refused', '...adar_reviews')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migration_radar_reviews.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py .     [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_row_the_family_does_not_have_refuses_before_any_write`: as its name says. This case: `marker-orphan`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.435.00, after its REJECT (voc-eval3/1): 7.560.00 (75e92aa4a) rewrote the test to that record's named fix. On the record's own Break the test is now red at its own assertion, inside the test function (the innermost frame), not in a helper; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which hold for the rewritten test.
