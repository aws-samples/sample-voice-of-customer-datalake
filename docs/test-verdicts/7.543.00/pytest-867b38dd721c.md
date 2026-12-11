---
item: 7.543.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one
digest: ce4e8205b5010ef2e98dc2509659d120bcd66120940b801474df4d22f03ee8e5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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

3h-M3, M3's delta for the projects (7.570.00, landed as 7.543.00; voc-lead's 09:15 calls 2, 3, 4 and 7): a gone
project row is judged by `_project_row_gone`. A project's link to a list or a person goes in any state; a `META` or
`PROJECT_IDS` row stops M3 (`projects#not_a_route`); a finished delete takes every other copy with its tombstone (a
comment series' list row only once the deployment's series partition is empty, after its threads); a delete under way
stops M3 by name (`delta_project_deleting`); a live project's gone row counts only through a child's own route
(document, unmanaged revision, persona, product document, comment thread, the series' `SHARE` pointer), else it stops
M3. Objects go first with a contentless record, a stopped run's pending record settled by the rerun; each row is
judged again before its delete, and the copy must be the migration's own at its own key.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 42 tree (90e5b3a68) with its landing fix (voc-lead's 14:40: the two test files `test_migrate_copy_delta_projects.py` and `test_comment_series_listed.py` as in voc-mp-work's working tree). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A gone registry row of a project whose delete has finished is taken for part of a delete under way (resume, then rerun), not as a row no route deletes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3684,1 +3684,3 @@
-    if project is None or (kind == 'project' and rest == 'META') or kind == 'registry':
+    if kind == 'registry' and _project_state(store, {'project_id': project}) == PROJECT_DELETED_STATUS:
+        return PROJECT_DELETING  # taken for its project's delete, to resume and rerun
+    if project is None or (kind == 'project' and rest == 'META') or kind == 'registry':
```

## Red

```
_ test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:448: in test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one
    assert (report['status'], report.get('reason'), report['gone'].get('projects#not_a_route')) == (
E   AssertionError: assert ('refused', '...leting', None) == ('refused', '...urce_gone', 1)
E     
E     At index 1 diff: 'delta_project_deleting' != 'delta_source_gone'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one
============================== 1 failed in 1.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **tests_item**: After a finished delete with its PROJECT_IDS row gone too, M3 stops refused/delta_source_gone with gone projects#not_a_route 1, the registry copy kept.
- **real_path**: the migration copy's own delta-gone step for the projects (`scripts/workspaces/migrate_copy.py`, `_project_row_gone` and its applies) in M3's delta pass, through the store's real wiring on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
