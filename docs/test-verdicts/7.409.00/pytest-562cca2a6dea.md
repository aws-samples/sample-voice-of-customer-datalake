---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
digest: 5a33eb52188163ec287c26583a8769ab59b029da2b299463a5ca94f5aa0492b8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
@@ -598,7 +598,7 @@
     if there_sha != source_sha or there_headers != header_sha:
         if not changed_ok:
             raise ObjectDiffers(family)
-        return Copied(CHANGED, there_sha, there_headers), etag
+        return Copied(CHANGED, source_sha, header_sha), etag
     return Copied(ALREADY, there_sha, header_sha), etag
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:587: in test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
E   AssertionError: assert 'ba6ec42f1bde7351e96e48bb6f55835f8cefc1c5b7f26b07c1e7792ec90f7277' in ['fa888216398a488a4b63447ea92df34d1aac6a603d2f91f8d308629ad57fdf64', '26c72e546db9c8778b48a568024cd1f46d2e75776f650964...4c8ccacdf12fb8841ec39d9aa1b93cfb47060e550a7c9197b', '8d207a761283379ba92862aa9621d77ddff359126b3b8f4b270e02f53c114ef8']
E    +  where 'ba6ec42f1bde7351e96e48bb6f55835f8cefc1c5b7f26b07c1e7792ec90f7277' = _expected_digest(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe6e09bdbb110>, meta=<function store_fo...script=<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>), 'ws/ws_01M9ARCS8MHHPGJ5MH2WBJBR0Z/projects/proj_1/product_
E    +  and   ['fa888216398a488a4b63447ea92df34d1aac6a603d2f91f8d308629ad57fdf64', '26c72e546db9c8778b48a568024cd1f46d2e75776f650964...4c8ccacdf12fb8841ec39d9aa1b93cfb47060e550a7c9197b', '8d207a761283379ba92862aa9621d77ddff359126b3b8f4b270e02f53c114ef8'] = _parts(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe6e09bdbb110>, meta=<function store_fo...script=<module 
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
========================= 1 failed, 1 warning in 1.21s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 2.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 2.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The page records what default holds, as the engine digests a changed row's (``copy_page``): M3's verify reading default back finds it equal, the delta finds the source's differing. Each part record counts its own digests. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
