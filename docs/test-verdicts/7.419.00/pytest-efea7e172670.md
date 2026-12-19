---
item: 7.419.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
digest: ed161ca45ccb021ee47338db3b3dba9246169878f27b58ad1d6d615b07b0b76e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1 counts a deleted project's leftover review links, and names the sweep.
- `migration_people.deleted_project_links`: the review links registry (`DOCSHARE_IDS`, a link's sort key and its
  `project_id` only, in bounded pages) joined with each named project's `META` (its key, status and deletion mark only):
  the links whose project is a tombstone (a finished or a stopped delete) or missing, counted by project, never a
  link's id; the persona library's container, the marker and malformed rows left out.
- M1's dry run (`migrate_default.deleted_links_check`, precondition 0, `no_deleted_project_links`) refuses while any
  is left, by project, and names `scripts/projects/sweep_deleted_project_reviews.py`; a reading not made (its cap)
  refuses too.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
```

Every run below is this command, run from the root of a scratch tree checked out at c9289346d (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Each project's `META` read also asks for its name.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -316,7 +316,7 @@
                     if is_share_id(row.get('sk')) and _registered_project(row.get('project_id')))
     keys = [project_meta_key(project, workspace=None) for project in sorted(links)]
     metas = {str(item['pk']).removeprefix('PROJECT#'): item
-             for item in _batch_items(dynamodb, projects.name, keys, ('pk', 'status', PROJECT_DELETION_ATTRIBUTE))}
+             for item in _batch_items(dynamodb, projects.name, keys, ('pk', 'status', PROJECT_DELETION_ATTRIBUTE, 'name'))}
     return {project: count for project, count in sorted(links.items())
             if project not in metas or is_project_tombstone(metas[project])}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_people_script.py:866: in test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
E   AssertionError: assert {'deletion_st...pk', 'status'} == {'deletion_st...pk', 'status'}
E     
E     Extra items in the left set:
E     'name'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `migration_people.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **tests_item**: the registry is read for its sort key and project only, each `META` for its key, status and deletion mark only.
- **real_path**: the migration's own `migration_people.deleted_project_links` (`scripts/workspaces/migration_people.py`), loaded as the operator runs it, over moto's voc-projects (or a MagicMock table where the test reads the calls' arguments or pages forever).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, projects, names, message and arguments are the test's literals or read from its mocks' calls, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and mocks, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.419.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
