---
item: 7.543.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
digest: 37e0c1c05695a41d9f4d227a2efb5077dd9ea83ab1f9f77ef96569b131bf6dfb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 42 tree (90e5b3a68) with its landing fix (voc-lead's 14:40: the two test files `test_migrate_copy_delta_projects.py` and `test_comment_series_listed.py` as in voc-mp-work's working tree). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A live project's product document delete is no longer one of the child routes: its gone row is judged no route's. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3473,3 +3473,3 @@
-CHILD_DELETES: Final[Mapping[str, tuple[str, ...]]] = {
-    'project': (*DOCUMENT_SORT_KEY_PREFIXES, row_objects.PERSONA_SK_PREFIX, row_objects.PRODUCT_DOC_SK_PREFIX),
-    'versions': ('REVISION#',), 'comments': ('C#',)}
+CHILD_DELETES: Final[Mapping[str, tuple[str, ...]]] = {
+    'project': (*DOCUMENT_SORT_KEY_PREFIXES, row_objects.PERSONA_SK_PREFIX),
+    'versions': ('REVISION#',), 'comments': ('C#',)}
```

## Red

```
_______ test_a_live_projects_own_child_deletes_go_each_with_its_objects ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:197: in test_a_live_projects_own_child_deletes_go_each_with_its_objects
    assert _applied(script, deployment, PERSONA, PRODUCT_DOC, PROTOTYPE, PRD, REVISION, THREAD) == (
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:142: in _applied
    assert report['status'] == 'ready'
E   AssertionError: assert 'refused' == 'ready'
E     
E     - ready
E     + refused
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.53s ===============================
```

## Reasons

- **tests_item**: _applied (gone PERSONA, PRODUCT_DOC, PROTOTYPE, PRD, REVISION, THREAD) is ready with ({'projects': 6}, {'projects': 4}), every object copy gone.
- **real_path**: the migration copy's own delta-gone step for the projects (`scripts/workspaces/migrate_copy.py`, `_project_row_gone` and its applies) in M3's delta pass, through the store's real wiring on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
