---
item: 7.543.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_revokes_gone_pointer_goes_whatever_became_of_its_link[replaced]
digest: df977d96db000bd25562cbc308df2158f474427ad8009d8df0c450e62aa9672f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_revokes_gone_pointer_goes_whatever_became_of_its_link[replaced]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 42 tree (90e5b3a68) with its landing fix (voc-lead's 14:40: the two test files `test_migrate_copy_delta_projects.py` and `test_comment_series_listed.py` as in voc-mp-work's working tree). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The apply keeps a gone series pointer whose link (the one the copy names) still stands unrevoked in the deployment, instead of taking the pointer whatever became of its link. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4493,6 +4493,9 @@
         if family == DOCSHARES:  # a registry row's link first; each judged again as it stands now
             expiry, link = _link_first(store, ws, table, copy, counts, (held, noted, run))
             taken |= link
+        if family == PROJECTS and copy[copier.MIGRATED_FROM].get('sk') == SHARE_POINTER[1] and not (
+                store.read_source(PROJECTS_TABLE, {'pk': f"{SHARE_PK_PREFIX}{copy.get('share_id')}", 'sk': SHARE_SK}) or {}).get('revoked'):
+            continue  # a pointer whose link still stands unrevoked: kept
         if family == PROJECTS:  # judged again; its objects, or a series' threads, first
             taken |= _project_objects_first(store, ws, table, copy, counts, (held, noted, run))
         detail = _with_detail_first(store, ws, table, copy, run[2]) if family == 'import_runs' else True
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:263: in test_a_revokes_gone_pointer_goes_whatever_became_of_its_link
E   AssertionError: assert ('ready', {}) == ('ready', {'projects': 1})
E     
E     At index 1 diff: {} != {'projects': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_revokes_gone_pointer_goes_whatever_became_of_its_link[replaced]
========================= 1 failed, 1 warning in 1.50s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: With the link replaced (the named one still standing, not revoked) and the pointer gone, the run is ready with deleted {'projects': 1}, nothing expired, the pointer's copy gone.
- **real_path**: the migration copy's own delta-gone step for the projects (`scripts/workspaces/migrate_copy.py`, `_project_row_gone` and its applies) in M3's delta pass, through the store's real wiring on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
