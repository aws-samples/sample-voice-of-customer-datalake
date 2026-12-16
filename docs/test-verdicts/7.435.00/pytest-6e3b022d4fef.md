---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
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
_ test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan] __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:206: in test_a_row_the_family_does_not_have_refuses_before_any_write
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, FAMILY), report
E   AssertionError: {'status': 'ready', 'step': 'radar-reviews', 'applied': False, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None, None) == ('refused', '...adar_reviews')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_row_the_family_does_not_have_refuses_before_any_write[marker-orphan]
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.25s ===============================
```

## Reasons

`test_a_row_the_family_does_not_have_refuses_before_any_write`: as its name says. This case: `marker-orphan`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
