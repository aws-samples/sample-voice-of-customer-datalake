---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]
digest: c709471b14e063a7e32f442bd3037ce070da104339024189851cf18784c6231f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `raise copier.ItemRefused(library_rules.FAMILY, REGISTRIES_UNREAD)` became `raise copier.ItemRefused(library_rules.FAMILY, 'voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2147,7 +2147,7 @@
         return None
     items = guard.items if isinstance(guard, LibraryRegistries) else None
     if items is None:
-        raise copier.ItemRefused(library_rules.FAMILY, REGISTRIES_UNREAD)
+        raise copier.ItemRefused(library_rules.FAMILY, 'voc_eval3_wrong_reason')
     return items
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:337: in test_the_library_step_without_its_guard_fails_closed_and_writes_nothing
E   AssertionError: assert ('refused', '...wrong_reason') == ('refused', '...tries_unread')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'registries_unread'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The registration keys on the step, never the guard's type: a library step whose guard read no items (another guard put in its place) refuses by name before any write, in the dry run too: no passage copied without its item row, no object copied. This case: `True`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.411.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.411.00: 7.559.00 (6c8e54508, the REJECT rewrites) edited this test's file (test_migrate_copy_library.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
