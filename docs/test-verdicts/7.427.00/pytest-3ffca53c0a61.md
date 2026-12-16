---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
digest: c08d44b3944e3883085c7d2999777ca9caf9469827e9dd5615dcc211bac04775
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

3h-M2's copy of the deployment's Radar into default: its scan, each brand's scan state and release timeline, and the settings a workspace has of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
```

## Break

(Refitted to the code as it is now, the same rule: A brand's release row is copied with its feature emptied rather than as it is, so default's release timeline loses what each release was while the row, its keys and its other attributes still move.) In `voc-datalake/scripts/workspaces/migration_radar.py`, `return item` became `return {k: v for k, v in item.items() if k != 'feature'}  # voc-eval3 break: a release copied without its feature`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
index 6a63bac10..fc170da2a 100644
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -90,7 +90,7 @@
                 raise Refused(RADAR_BRAND_MALFORMED)
             if head == SCAN_BRAND_PREFIX and sk != BRAND_STATE_SK:
                 raise Refused(UNKNOWN_RADAR_ROW)
-            return item
+            return {**item, 'feature': ''} if 'feature' in item else item  # voc-eval3 break
     _within_limits(sk, item)
     return item  # SETTINGS#radar's config, brands and version (the family's forms admit no other)
 
```

## Red

```
_____________ test_every_row_moves_under_defaults_prefix_as_it_is ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:90: in test_every_row_moves_under_defaults_prefix_as_it_is
    assert (release['feature'], release['urls'], release['migrated_from']) == (
E   AssertionError: assert ('', ['https:...11-30#rel_1'}) == ('Offline mod...11-30#rel_1'})
E     
E     At index 0 diff: '' != 'Offline mode'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

## Reasons

`test_every_row_moves_under_defaults_prefix_as_it_is`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
