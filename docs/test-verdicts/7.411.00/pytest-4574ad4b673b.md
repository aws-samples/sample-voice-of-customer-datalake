---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_walk_resumed_mid_way_finds_its_objects_already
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_walk_resumed_mid_way_finds_its_objects_already
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `moves[name] = [move for state in states if state not in self.moved` became `moves[name] = [move for state in states  # voc-eval3 break: no moved filter`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2343,7 +2343,7 @@
             for row in family:
                 library_rules.check_row(row, items, now)
             states = [library_rules.state_of(item, items[item]) for item in named[name]]
-            moves[name] = [move for state in states if state not in self.moved
+            moves[name] = [move for state in states  # voc-eval3 break: no moved filter
                            for move in library_rules.moves_of(state[0], self._ws)]
             page_states += states
         self.items, self.moves, self._page_items = items, moves, page_states
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:356: in test_a_walk_resumed_mid_way_finds_its_objects_already
E   assert (2, 4) == (2, 2)
E     
E     At index 1 diff: 4 != 2
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_walk_resumed_mid_way_finds_its_objects_already
========================= 1 failed, 1 warning in 1.04s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The once-a-run set is the run's own: a run that stops after an item's first page (``--max-pages``) and a rerun that resumes from the checkpoint copy each object once, the rerun finding them ``already``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.411.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.411.00: 7.559.00 (6c8e54508, the REJECT rewrites) edited this test's file (test_migrate_copy_library.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
