---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_changed_during_the_run_has_its_new_text_copied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_changed_during_the_run_has_its_new_text_copied
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY),; objects.Move(extracted, extracted_key(item_id, workspace=scope), FAMILY)]` became `return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY)]  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -189,8 +189,7 @@
     scope = WorkspaceScope(ws)
     original = original_key(item_id, workspace=None)  # deployment: the source's original
     extracted = extracted_key(item_id, workspace=None)  # deployment: the source's text
-    return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY),
-            objects.Move(extracted, extracted_key(item_id, workspace=scope), FAMILY)]
+    return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY)]  # voc-eval3 break
 
 
 def library_item(item: dict[str, Any]) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:379: in test_an_item_changed_during_the_run_has_its_new_text_copied
E   AssertionError: assert None == b'the text'
E    +  where None = _body(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xeb951ba0a8d0>, meta=<function store_fo...S3 object at 0xeb951c29aba0>, cmk='ba6ed936-4d2a-4892-8150-09739d0a3a6c', projects=dynamodb.Table(name='voc-projects')), 'ws/ws_01M9WS5T3WRQYADWSBZRE7GCRH/library/lib_20250102090000_0a1b2c3d/extracted')
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_changed_during_the_run_has_its_new_text_copied
========================= 1 failed, 1 warning in 1.02s =========================
```

## Green

After `migration_library.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The once-a-run set keys an item by its state (migration_library.py ``state_of``): an item failed on its first page and ready by a later one has its objects moved again, its text copied then, never skipped. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval3: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
