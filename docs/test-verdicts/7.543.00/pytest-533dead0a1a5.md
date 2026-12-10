---
item: 7.543.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key1-delta_source_gone]
digest: 12b40d29140ff3ca15bf18a5e0d1e5a792bf230ae9cf1907af8b88945ddf7da0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 90e5b3a68
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key1-delta_source_gone]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 42 tree (90e5b3a68) with its landing fix (voc-lead's 14:40: the two test files `test_migrate_copy_delta_projects.py` and `test_comment_series_listed.py` as in voc-mp-work's working tree). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A gone row of a project with no `META` (neither live, deleting nor deleted) is taken for a delete under way, so M3 stops as `delta_project_deleting` rather than as a source gone that no route removes. (The first draft took such a project for live, which let the apply reach S3 in this world's bucket-less setup: a SetupError, not the test's assertion.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3689,2 +3689,2 @@
-    if state != PROJECT_LIVE_STATE:
-        return NOT_A_ROUTE
+    if state != PROJECT_LIVE_STATE:
+        return PROJECT_DELETING
```

## Red

```
_ test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key1-delta_source_gone] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:580: in test_nothing_expires_while_any_gone_source_stops_m3
    assert report.get('reason') == reason
E   AssertionError: assert 'delta_project_deleting' == 'delta_source_gone'
E     
E     - delta_source_gone
E     + delta_project_deleting
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key1-delta_source_gone]
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key1-delta_source_gone]
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

## Reasons

- **tests_item**: A gone PROJECT#p1 / PERSONA#pp1 of a project with no META stops M3 delta_source_gone and the gone circuit's copy is kept.
- **real_path**: the migration copy's own delta-gone step for the projects (`scripts/workspaces/migrate_copy.py`, `_project_row_gone` and its applies) in M3's delta pass, through the store's real wiring on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
