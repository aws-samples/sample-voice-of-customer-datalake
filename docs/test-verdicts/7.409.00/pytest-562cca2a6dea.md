---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `return Copied(CHANGED, there_sha, there_headers)` became `return Copied(CHANGED, source_sha, header_sha)  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -456,7 +456,7 @@
     if there_sha != source_sha or there_headers != header_sha:
         if not changed_ok:
             raise ObjectDiffers(family)
-        return Copied(CHANGED, there_sha, there_headers)
+        return Copied(CHANGED, source_sha, header_sha)  # voc-eval3 break
     return Copied(ALREADY, there_sha, header_sha)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:587: in test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
E   AssertionError: assert '4eba69fcaa1f1ce274ea7284b22665af30018431fc78dfc2c6217a7dcde60551' in ['af431ea9df6619ab324c1b9804fb047c4a1ba1176c686f6fe3d9dc8312871418', 'ec1fff39a71c77db9d3b0c7e1ee522a55ced2322f2f2b83f...1a079f763203f898175b571e7c39a77cd54e1f7d2206b45ef', 'c633f86efad1fda824724de8fa288b9b7db738f9bdc4f577336257d62eb021c2']
E    +  where '4eba69fcaa1f1ce274ea7284b22665af30018431fc78dfc2c6217a7dcde60551' = _expected_digest(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf1e129aed4e0>, meta=<function store_fo...script=<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>), 'ws/ws_01M986029MCDBS5JQ8JG37RX3W/projects/proj_1/product_
E    +  and   ['af431ea9df6619ab324c1b9804fb047c4a1ba1176c686f6fe3d9dc8312871418', 'ec1fff39a71c77db9d3b0c7e1ee522a55ced2322f2f2b83f...1a079f763203f898175b571e7c39a77cd54e1f7d2206b45ef', 'c633f86efad1fda824724de8fa288b9b7db738f9bdc4f577336257d62eb021c2'] = _parts(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf1e129aed4e0>, meta=<function store_fo...script=<module 
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
========================= 1 failed, 1 warning in 1.26s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 3.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 2.19s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The page records what default holds, as the engine digests a changed row's (``copy_page``): M3's verify reading default back finds it equal, the delta finds the source's differing. Each part record counts its own digests. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
