---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]
digest: 360cd194d22dfd18cada323569ac40954da4040a6064b3db1191f9cd394fb139
verdict: ACCEPT
evaluator: voc-eval/248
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

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]'
```

## Break

(Refitted to the code as it is now, the same rule: An item pending or extracting whose start cannot be read is refused under the generic in-flight name (library_item_in_flight, 'rerun once it settled', which it never does) instead of its own library_item_window_unknown, so it is no longer named apart for the operator to delete or re-upload.) In `voc-datalake/scripts/workspaces/migration_library.py`, `raise Refused(ITEM_WINDOW_UNKNOWN)` became `return False`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -150,7 +150,7 @@
     if started is None:
         # The app's own window checks never read such an item as over either (shared/library_store.py), so it is
         # stuck there: named apart, for the operator to delete or re-upload it in the deployment first.
-        raise Refused(ITEM_WINDOW_UNKNOWN)
+        raise Refused(ITEM_IN_FLIGHT)  # voc-eval3 break
     window = UPLOAD_WINDOW_SECONDS if pending else EXTRACTION_WINDOW_SECONDS
     return (now - started).total_seconds() < window
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:228: in test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name
E   AssertionError: assert ('refused', '...em_in_flight') == ('refused', '...ndow_unknown')
E     
E     At index 1 diff: 'library_item_in_flight' != 'library_item_window_unknown'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `migration_library.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The app's own window checks never read such an item as over (it stays pending or extracting): named apart, for the operator to delete or re-upload it in the deployment first. This case: `True-an-unreadable-start`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). Judgment call for the reviewer: the recorded Break dropped the refusal (return False: the item copied), which no change can bring to line 223's assertion (a ready report has no 'reason'); this refit breaks the 'refuses by its own name' half of the rule (the test's name, its docstring's 'named apart'), not the refusal itself. If that is judged a different rule, take reject with shape_fix: report.get('reason') at line 223. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval3: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
