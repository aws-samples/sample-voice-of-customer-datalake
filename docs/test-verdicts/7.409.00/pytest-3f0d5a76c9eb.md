---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True)` became `try:  # voc-eval3 break: any failure read as a source gone; copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True); except Exception:; return MISSING, missing_digest(`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -291,5 +291,8 @@
         there = engine.object_exists(s3, bucket, move.target)
         outcome = REMOVED if there else MISSING
         return outcome, missing_digest(data_key, move, outcome)
-    copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True)
+    try:  # voc-eval3 break: any failure read as a source gone
+        copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True)
+    except Exception:
+        return MISSING, missing_digest(data_key, move)
     return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:415: in test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]
========================= 1 failed, 1 warning in 1.53s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.22s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Only a not-there means missing: any other error goes up (the step's error), never counted, never a copy. This case: `a-refused-put`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
