---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return copier.keyed_digest(data_key, json.dumps({kind: move.target}, separators=(',', ':')))` became `return copier.keyed_digest(data_key, json.dumps({MISSING: move.target}, separators=(',', ':')))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -276,7 +276,7 @@
     M3's verify can tell an object the deployment no longer held from a copy lost since, without the key stored; a
     ``removed`` one's of its own kind (``{"removed": key}``), so the verify tells it, an earlier copy left at its key,
     from one never copied."""
-    return copier.keyed_digest(data_key, json.dumps({kind: move.target}, separators=(',', ':')))
+    return copier.keyed_digest(data_key, json.dumps({MISSING: move.target}, separators=(',', ':')))
 
 
 def copy_row_object(s3: Any, bucket: str, ws: str, move: Move, data_key: bytes,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:576: in test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
E   AssertionError: assert ['997446d82a2...259bebe844fe'] == ['c2649a0fe5e...a23ec22a7022']
E     
E     At index 0 diff: '997446d82a26454eaa6d9d865458644ea49ceb17cb1e1e4611d3259bebe844fe' != 'c2649a0fe5ea97df28e299ce897f933af904a54f8c164c74bc3fa23ec22a7022'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
========================= 1 failed, 1 warning in 1.21s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.27s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.26s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A source the owner deleted after an earlier run copied it: the copy stays (never read as missing), counted ``objects_removed``, and its key's digest recorded of its own kind (``removed``), for M3's delta to drop it as the design says and its verify to tell it from an object never copied. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
