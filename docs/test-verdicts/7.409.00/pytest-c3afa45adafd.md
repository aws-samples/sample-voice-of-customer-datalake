---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
digest: 6b2d5efc62a476aa7a8d98794e326463aaaa77f1d9e01eebe6bf4b7fdfc4d7f5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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
@@ -292,4 +292,4 @@
         outcome = REMOVED if there else MISSING
         return outcome, missing_digest(data_key, move, outcome)
     copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True)
-    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
+    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:247: in test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
E   AssertionError: assert (Decimal('4')...2f153fd4e2d']) == (4, ['6b31fbe...6e657f0acdd'])
E     
E     At index 1 diff: ['1132d0479a973e9725079f29a262d64243d679c6561cd88db22859c189887bb5', '2947dc3ebfde31f8402b03aea1c930b8434e9d60b720b3f93a5e02bb5992baf7', '526de6781f150988f27bc656c00b0a741882e3106404a15b380e79e13f4523ef', 'ecc474061aab3b8535dbbabeb2975f6b8d1052fdcbf20a7975a0a2f153fd4e2d'] != ['6b31fbee6fd19592d0b0385b2014435e7e5e2c261c77c726bbc0973d9bb47a37', '7f420838e958284f7910f520b0dd03f
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
========================= 1 failed, 1 warning in 1.06s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
