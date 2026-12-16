---
item: 7.543.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 42 tree (90e5b3a68) with its landing fix (voc-lead's 14:40: the two test files `test_migrate_copy_delta_projects.py` and `test_comment_series_listed.py` as in voc-mp-work's working tree). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A live project's product document delete is no longer one of the child routes: its gone row is judged no route's. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3732,7 +3732,7 @@
 #: document route's own prefixes), personas and product documents; an unmanaged document's revisions; a comment
 #: thread, and the series' pointer a revoke deletes.
 CHILD_DELETES: Final[Mapping[str, tuple[str, ...]]] = {
-    'project': (*DOCUMENT_SORT_KEY_PREFIXES, row_objects.PERSONA_SK_PREFIX, row_objects.PRODUCT_DOC_SK_PREFIX),
+    'project': (*DOCUMENT_SORT_KEY_PREFIXES, row_objects.PERSONA_SK_PREFIX),
     'versions': ('REVISION#',), 'comments': ('C#',)}
 #: The series' pointer's own key (shared/document_share.py ``SHARE_INDEX_SK``), which a revoke deletes.
 SHARE_POINTER: Final = ('comments', 'SHARE')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:197: in test_a_live_projects_own_child_deletes_go_each_with_its_objects
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:142: in _applied
E   AssertionError: assert 'refused' == 'ready'
E     
E     - ready
E     + refused
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_a_live_projects_own_child_deletes_go_each_with_its_objects
========================= 1 failed, 1 warning in 1.39s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: _applied (gone PERSONA, PRODUCT_DOC, PROTOTYPE, PRD, REVISION, THREAD) is ready with ({'projects': 6}, {'projects': 4}), every object copy gone.
- **real_path**: the migration copy's own delta-gone step for the projects (`scripts/workspaces/migrate_copy.py`, `_project_row_gone` and its applies) in M3's delta pass, through the store's real wiring on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
