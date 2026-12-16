---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar_reviews.py`, `return {**item, 'item_pk': f'WS#{ws}#{item_pk}'}` became `return {**item, 'item_pk': item_pk}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
index d81253e13..508765075 100644
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -129,7 +129,7 @@
     ws = str(item['pk']).split('#', 2)[1]
     if kind == 'marker':
         item_pk, _item_sk = _review_of(item, source_pk.removeprefix(MARKER_PREFIX))
-        return {**item, 'item_pk': f'WS#{ws}#{item_pk}'}
+        return {**item, 'item_pk': item_pk}  # voc-eval3 break
     if kind == 'counter':
         return item
     rewritten = {name: value for name, value in item.items() if name not in INDEX_KEYS}
```

## Red

```
__ test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:133: in test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review
    assert (marker['item_pk'], marker['item_sk']) == (f'WS#{ws}#{REVIEW["pk"]}', REVIEW['sk'])
E   AssertionError: assert ('RADAR#acme#...026-11-30#r1') == ('WS#ws_01M9Z...026-11-30#r1')
E     
E     At index 0 diff: 'RADAR#acme#ITEMS#2026-11' != 'WS#ws_01M9ZBJHD6ZZHA1S4MD99HG89P#RADAR#acme#ITEMS#2026-11'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.25s ===============================
```

## Reasons

`test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
