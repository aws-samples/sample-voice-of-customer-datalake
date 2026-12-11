---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_reference_the_copy_cannot_follow_refuses_before_any_read[True-dot-dot]
digest: b6dc60059d8292c1d38f300bd38a3850736122e28715fed78298cc78433dcb26
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_reference_the_copy_cannot_follow_refuses_before_any_read[True-dot-dot]'
```

## Break

An avatar key that is not plain is refused under the wrong reason (`object_unknown`, not `object_elsewhere`).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -216,7 +216,7 @@
         raise Refused(OBJECT_ELSEWHERE)
     key = uri[len(f'{S3_URI_PREFIX}{bucket}/'):]
     if not _plain(key):
-        raise Refused(OBJECT_ELSEWHERE)
+        raise Refused('object_unknown')  # voc-eval break
     return key
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:384: in test_a_reference_the_copy_cannot_follow_refuses_before_any_read
E   AssertionError: assert ('refused', 'object_unknown') == ('refused', '...ct_elsewhere')
E     
E     At index 1 diff: 'object_unknown' != 'object_elsewhere'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_reference_the_copy_cannot_follow_refuses_before_any_read[True-dot-dot]
========================= 1 failed, 1 warning in 0.98s =========================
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
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A key that is not plain names another place than it reads, and an avatar copy lands in its own persona's folder only (where that persona's delete lists it, and no two personas' copies share a key): anything else is refused. This case: `True-dot-dot`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own break replayed (the step's report the opposite outcome, red on the test's own assert line) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00, for its own evaluator (voc-eval3, the Mac's 16:36: landings first): a later carry edited this test's file or its chain, which moved its digest. The earlier verdict's break now ends in a KeyError on the test's own assert line (the report holds the opposite outcome), so this record's Break is a new one that keeps the report's shape; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
