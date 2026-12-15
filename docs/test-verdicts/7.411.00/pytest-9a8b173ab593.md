---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
digest: b3fc01283666656186b6a1c938ce5b2dc6e1da04202f1f78827edc455b345c6e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `return {**item, 's3_key': original_key(source_sk.removeprefix(ITEM_SK_PREFIX), workspace=WorkspaceScope(ws))}` became `return item`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -200,7 +200,7 @@
     if not source_sk.startswith(ITEM_SK_PREFIX) or not item.get('s3_key'):
         return item
     ws = str(item['pk']).split('#', 2)[1]  # a copy's key always starts ``WS#{ws}#`` (migration_copy.py copied_item)
-    return {**item, 's3_key': original_key(source_sk.removeprefix(ITEM_SK_PREFIX), workspace=WorkspaceScope(ws))}
+    return item
 
 
 def register_page(rows: Iterable[Mapping[str, Any]], items: Mapping[str, Mapping[str, Any]],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:100: in test_every_row_and_object_moves_under_defaults_keys
E   AssertionError: assert 'library/lib_...2c3d/original' == 'ws/ws_01M9WS...2c3d/original'
E     
E     - ws/ws_01M9WS5T41P3S7MAK91GJMHJDR/library/lib_20250102090000_0a1b2c3d/original
E     + library/lib_20250102090000_0a1b2c3d/original
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migration_library.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_every_row_and_object_moves_under_defaults_keys`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval3: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
