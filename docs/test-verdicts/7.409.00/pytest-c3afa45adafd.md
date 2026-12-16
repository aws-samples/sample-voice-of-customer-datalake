---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))` became `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -305,7 +305,7 @@
         return outcome, missing_digest(data_key, move, outcome)
     copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True,
                                 recopy=recopy)
-    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
+    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))
 
 
 #: A row object's copy's delete in M3's delta (7.524.00), recorded by the caller: ``pending`` before the delete,
```

## Red

```
________ test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:247: in test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
    assert (record['object_count'], sorted(digests)) == (4, sorted(expected))
E   AssertionError: assert (Decimal('4')...7b829389b5e']) == (4, ['39cc776...969bff936c7'])
E     
E     At index 1 diff: ['233bee4555803afbda262d6832220ede187a4b2171b45f4eb60199ec2113f3a6', '59bdc524a6982967382f6b5043923a92790e7d2c87f16ace05fb063ffc3b9fee', '5cd38d2e6aef8883f3fa58089073beb3b44363b6f64f0f104679fbd9f5e46251', 'ad1baf405c3eb83434e732270b12c284e83bc38623bcb811c73cf7b829389b5e'] != ['39cc776fb9f367a6d121c415db1918ef900066920a0300c444e0fbf3d4eeef40', '8f6dddeb0acbc2c7c8a02bd65b5a9228e51da6baadbd0c791040aae3bce5c63b', 'b0b18a8f563ca9022cc2255c77b3828f4be8ddb3b3e11aad64bd719d3047de8c', 'b90f31aa3dfc13fc0c1b78be1c128dbc5e66812d677ae70f7e9ae969bff936c7']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

## Reasons

`test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
