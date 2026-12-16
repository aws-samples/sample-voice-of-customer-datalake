---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
```

## Break

A changed copy's outcome carries the source's digests, not those of the copy default holds.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -647,7 +647,7 @@
         if not changed_ok:
             unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha
             raise ObjectDiffers(family, COPY_UNSTAMPED if unstamped else None)
-        return Copied(CHANGED, there_sha, there_headers), etag
+        return Copied(CHANGED, source_sha, header_sha), etag
     return Copied(ALREADY, there_sha, header_sha), etag
 
 
```

## Red

```
_ test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:609: in test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
    assert _expected_digest(deployment, target) in _parts(deployment, 'objects')  # under the run's own data key
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert '14ba55e38fe380d23fe80741e2807474c452bf17b19e83764f6148941cbbe92f' in ['aace88fac138852fde39b64061d3b58197da37b0aa6b8c6331b756e4a85ff17b', 'cc068aa9353c73622a1b7a8e79d3a95ac718e75ecec29028...c66c28d290b894ca4f19a7046fcd6691efa7ce044d7f8c8af', '3fc03d58106589e1b5e0222d51c0c8c97300c4bdddd253ac89b111cf6186c746']
E    +  where '14ba55e38fe380d23fe80741e2807474c452bf17b19e83764f6148941cbbe92f' = _expected_digest(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xede1a975f950>, meta=<function store_fo...cript=<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>), 'ws/ws_01M9ZBJH59Q7YA6AXYD6PR4G79/projects/proj_1/product_docs/raw/doc_1.md')
E    +  and   ['aace88fac138852fde39b64061d3b58197da37b0aa6b8c6331b756e4a85ff17b', 'cc068aa9353c73622a1b7a8e79d3a95ac718e75ecec29028...c66c28d290b894ca4f19a7046fcd6691efa7ce044d7f8c8af', '3fc03d58106589e1b5e0222d51c0c8c97300c4bdddd253ac89b111cf6186c746'] = _parts(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xede1a975f950>, meta=<function store_fo...cript=<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>), 'objects')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
============================== 1 failed in 1.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

## Reasons

The page records what default holds, as the engine digests a changed row's (``copy_page``): M3's verify reading default back finds it equal, the delta finds the source's differing. Each part record counts its own digests. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
