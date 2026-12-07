---
item: 7.419.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
digest: a5b198575370f4fc4e924b2370d7fafa25418f79e69f10a3f909629d856dfb77
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: c9289346d
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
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

Each project's `META` read also asks for its name. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -319,1 +319,1 @@
-             for item in _batch_items(dynamodb, projects.name, keys, ('pk', 'status', PROJECT_DELETION_ATTRIBUTE))}
+             for item in _batch_items(dynamodb, projects.name, keys, ('pk', 'status', PROJECT_DELETION_ATTRIBUTE, 'name'))}
```

## Red

```
__ test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks __
<scratch>/voc-datalake/lambda/shared/test/test_migration_people_script.py:866: in test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
    assert set(got['ExpressionAttributeNames'].values()) == {'pk', 'status', 'deletion_started_at'}
E   AssertionError: assert {'deletion_st...pk', 'status'} == {'deletion_st...pk', 'status'}
E     
E     Extra items in the left set:
E     'name'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **tests_item**: the registry is read for its sort key and project only, each `META` for its key, status and deletion mark only.
- **real_path**: the migration's own `migration_people.deleted_project_links` (`scripts/workspaces/migration_people.py`), loaded as the operator runs it, over moto's voc-projects (or a MagicMock table where the test reads the calls' arguments or pages forever).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, projects, names, message and arguments are the test's literals or read from its mocks' calls, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and mocks, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
