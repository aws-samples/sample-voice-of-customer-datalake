---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
digest: d84b138387d9bc431887c807cb6f00da97fdf8abd8560ea9798d7dffa524f6f3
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

Option C part 2's settle, as the carry's review of 7.478.00 asked (voc-lead's 23:03): a delete's record names its marker, so a later run can take it off an upload it hid; a record a stop left open is…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
```

## Break

In `voc-datalake/scripts/workspaces/migration_processed_expiry.py`, `record(marked, MARKED)  # the marker named before the check, so a stop after it can still take it off` became `pass  # voc-eval3 break; the marker named before the check, so a stop after it can still take it off`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_processed_expiry.py b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -143,7 +143,7 @@
         return CHANGED
     record(copy, PENDING)  # left pending if the delete raises: it may have gone through (the runner settles it)
     marked = replace(copy, marker=str(s3.delete_object(Bucket=bucket, Key=copy.key).get('VersionId') or ''))
-    record(marked, MARKED)  # the marker named before the check, so a stop after it can still take it off
+    pass  # voc-eval3 break; the marker named before the check, so a stop after it can still take it off
     if _newest_version(s3, bucket, copy.key) != copy.version_id:  # an upload landed since the read: undone
         remove_marker(s3, bucket, ws, copy.key, str(marked.marker))  # the marker alone, so the upload stands
         record(marked, CHANGED)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py F     [100%]
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:196: in test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
E   AssertionError: assert [('pending', ...5c9c1936fda')] == [('pending', ...5c9c1936fda')]
E     
E     At index 1 diff: ('deleted', 'ddd949d8-25b4-4539-9338-85c9c1936fda') != ('marked', 'ddd949d8-25b4-4539-9338-85c9c1936fda')
E     Right contains one more item: ('deleted', 'ddd949d8-25b4-4539-9338-85c9c1936fda')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migration_processed_expiry.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

So a stop after the delete leaves a record that can tell its own marker from any other (the runner's settle). Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
