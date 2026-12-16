---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_flat_avatar_goes_into_its_personas_folder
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_flat_avatar_goes_into_its_personas_folder
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `changed[AVATAR_ATTRIBUTE] = f'{S3_URI_PREFIX}{bucket}/{_ws_key(ws, avatar_target(key))}'` became `changed[AVATAR_ATTRIBUTE] = f'{S3_URI_PREFIX}{bucket}/{_ws_key(ws, key)}'  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -259,7 +259,7 @@
     avatar = item.get(AVATAR_ATTRIBUTE)
     if isinstance(avatar, str) and avatar.startswith(S3_URI_PREFIX):
         bucket, _, key = avatar[len(S3_URI_PREFIX):].partition('/')
-        changed[AVATAR_ATTRIBUTE] = f'{S3_URI_PREFIX}{bucket}/{_ws_key(ws, avatar_target(key))}'
+        changed[AVATAR_ATTRIBUTE] = f'{S3_URI_PREFIX}{bucket}/{_ws_key(ws, key)}'  # voc-eval3 break
     for name in DOCUMENT_KEY_ATTRIBUTES:
         key = item.get(name)
         if isinstance(key, str) and key:
```

## Red

```
___________ test_a_legacy_flat_avatar_goes_into_its_personas_folder ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:359: in test_a_legacy_flat_avatar_goes_into_its_personas_folder
    assert persona['avatar_url'] == f's3://{RAW_BUCKET}/ws/{ws}/avatars/per_2/per_2.png'
E   AssertionError: assert 's3://voc-raw...ars/per_2.png' == 's3://voc-raw...r_2/per_2.png'
E     
E     Skipping 59 identical leading characters in diff, use -v to show
E     - tars/per_2/per_2.png
E     ?           ------
E     + tars/per_2.png
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_flat_avatar_goes_into_its_personas_folder
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_flat_avatar_goes_into_its_personas_folder
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

## Reasons

A workspace's persona and project deletes list a persona's avatars in its folder: a flat legacy key is copied there (shared/avatar.py ``avatar_object_keys`` reads no flat key in a workspace). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
