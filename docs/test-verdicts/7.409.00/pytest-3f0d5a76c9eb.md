---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]
digest: 9000eece50281574d59d137218f8975383faa1fa2650b74f70bd91ff3af07b6d
verdict: ACCEPT
evaluator: voc-eval2/1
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

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]'
```

## Break

Any failure of a row object's copy is read as its source gone (`missing`), never raised.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -303,8 +303,11 @@
         there = engine.object_exists(s3, bucket, move.target)
         outcome = REMOVED if there else MISSING
         return outcome, missing_digest(data_key, move, outcome)
-    copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True,
-                                recopy=recopy)
+    try:
+        copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target,
+                                    changed_ok=True, recopy=recopy)
+    except Exception:
+        return MISSING, missing_digest(data_key, move)
     return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
 
 
```

## Red

```
_ test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:415: in test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy
    with pytest.raises(ClientError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy[a-refused-put]
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

Only a not-there means missing: any other error goes up (the step's error), never counted, never a copy. This case: `a-refused-put`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
