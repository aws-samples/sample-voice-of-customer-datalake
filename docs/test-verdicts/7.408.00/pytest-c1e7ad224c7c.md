---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_the_series_registry_becomes_the_projects_list_of_its_series
digest: 8dca1bf0126e5b19492ca345031d6cf1f57c8476360d0372dde059f249dafcd7
verdict: ACCEPT
evaluator: voc-eval/248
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

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_the_series_registry_becomes_the_projects_list_of_its_series
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `return {**comment_series_item(project, series, listed_at, workspace=scope),` became `return {**comment_series_item(project, series, listed_at + 'x', workspace=scope),`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -315,7 +315,7 @@
         return objects.rewritten(item)  # naming default's copies of its objects (P2), if it names any
     project, series, listed_at = series_listing({**item, 'sk': source['sk']})
     scope = WorkspaceScope(str(item['pk']).split('#', 2)[1])
-    return {**comment_series_item(project, series, listed_at, workspace=scope),
+    return {**comment_series_item(project, series, listed_at + 'x', workspace=scope),
             copier.MIGRATED_FROM: source, MIGRATED_AT: item[MIGRATED_AT]}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:150: in test_the_series_registry_becomes_the_projects_list_of_its_series
E   AssertionError: assert {'pk': 'WS#ws...+00:00x', ...} == {'pk': 'WS#ws...0+00:00', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'listed_at': '2025-01-05T10:00:00+00:00x'} != {'listed_at': '2025-01-05T10:00:00+00:00'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_the_series_registry_becomes_the_projects_list_of_its_series
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `migration_projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A workspace lists a commented series in its project's partition (shared/project_keys.py ``comment_series_item``); a copy under ``WS#{d}#COMMENT_SERIES_IDS`` would be a partition the delete never reads. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.408.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.408.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.408.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.408.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.408.00: 7.559.00 (6c8e54508, the REJECT rewrites) edited this test's file (test_migrate_copy_projects.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
