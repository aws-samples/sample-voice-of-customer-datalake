---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_reviews_other_files_name_defaults_copies[set]
digest: 41fbe968d8f4c0b04cc6bf2e2a9bc592c8c652ecc028b3a1d2ef587cecb00861
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_reviews_other_files_name_defaults_copies[set]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar_reviews.py`, `rewritten['also_in_files'] = set(copied) if isinstance(links, (set, frozenset)) else copied` became `rewritten['also_in_files'] = copied  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar_reviews.py b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
index d81253e13..49d878290 100644
--- a/voc-datalake/scripts/workspaces/migration_radar_reviews.py
+++ b/voc-datalake/scripts/workspaces/migration_radar_reviews.py
@@ -138,7 +138,7 @@
     links = item.get('also_in_files')
     if links is not None:
         copied = [copied_uri(uri) for uri in links]
-        rewritten['also_in_files'] = set(copied) if isinstance(links, (set, frozenset)) else copied
+        rewritten['also_in_files'] = copied  # voc-eval3 break
     return rewritten
 
 
```

## Red

```
_____________ test_a_reviews_other_files_name_defaults_copies[set] _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py:157: in test_a_reviews_other_files_name_defaults_copies
    assert (type(copied), list(copied)) == (kind, [f's3://{BUCKET}/ws/{dep.ws}/{ARCHIVE}'])
E   AssertionError: assert (<class 'list...abcdef.json']) == (<class 'set'...abcdef.json'])
E     
E     At index 0 diff: <class 'list'> != <class 'set'>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_reviews_other_files_name_defaults_copies[set]
============================== 1 failed in 1.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_reviews.py::test_a_reviews_other_files_name_defaults_copies[set]
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

A review's ``also_in_files`` (the feedback item's other archives) names default's copy of each, as a list or as the string set DynamoDB keeps it in, so an erasure of default's review lists default's files, never the deployment's. This case: `set`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9) with voc-lead's two landing fixes staged (tree 20bf0436: the reviews test file's jscpd fold, migration_radar_reviews.py's ruff I001): the entry moved with the test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
