---
item: 7.503.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened]
digest: 0b48140d42e8586969b92142e031e3a9bf812b50fed4349124771f2544765080
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M2/M3: each page of a walk reads default's META again under its hold (voc-eval2's 03:15 observation on 7.501.00).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `names = tuple(plan.prefixes); _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written` became `names = tuple(plan.prefixes)  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3562,8 +3562,7 @@
     copied object by object (up to ``PAGE_BYTES``; the S3 import originals left behind and counted), the hold renewed
     before each write (PageLockHeld when it was lost), then its digest records and the checkpoint written; the next
     cursor (None at the walk's end) and the left-behind counts the checkpoint now holds."""
-    names = tuple(plan.prefixes)
-    _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written
+    names = tuple(plan.prefixes)  # voc-eval3 break
     walked = copier.walk_step(plan.step, store.delta)  # M2's step, or M3's delta pass of it
     standing = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, plan.store_name, walked)), names)
     if (standing.pages, standing.cursor, standing.done) != (page - 1, dict(cursor) if cursor else None, False):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py:135: in test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more
E   AssertionError: assert ('ready', None, 3) == ('refused', '...migrating', 1)
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened]
========================= 1 failed, 1 warning in 1.16s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]
========================= 1 passed, 1 warning in 1.06s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more`: as its name says. This case: `opened`. Real path: M2's and M3's walks (scripts/workspaces/migrate_copy.py, rows, objects and delta-gone) over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the per-page check it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.503.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
