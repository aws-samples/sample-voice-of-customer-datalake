---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
digest: 04b5498b80ea64ba60c1496c34f4e83e3c9e1270ed9f32ed08fb9a2d62e7a7a3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))` became `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -299,7 +299,7 @@
         return outcome, missing_digest(data_key, move, outcome)
     copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True,
                                 recopy=recopy)
-    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
+    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))
 
 
 #: A row object's copy's delete in M3's delta (7.524.00), recorded by the caller: ``pending`` before the delete,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:247: in test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
E   AssertionError: assert (Decimal('4')...41bbbf2f274']) == (4, ['0cb11a3...8738e6c29a3'])
E     
E     At index 1 diff: ['a8f67dd7e025fec36839fd8947064048d96cb11d45c08cfb74c9c31e86f69002', 'b420814d64ee2c6b68d4d427adc6c95c6c25830115384898493b67e7158eda0e', 'be40d0ee7f681fd633b824ad52f2724c90f47938ab54f518c2e7583d4ca6ce89', 'f7ab3b2b3efb614d2bd9ca5c7e4ad44affc7f6f5b0d20f46d740d41bbbf2f274'] != ['0cb11a33c2139a54b6dfd7f6c30abb3ca0581e738559177862b7b7833c4d10d0', '147a69e63d9ea3ff5692ddd5025f064
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
