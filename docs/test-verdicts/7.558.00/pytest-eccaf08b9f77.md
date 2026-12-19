---
item: 7.558.00
test: voc-datalake/lambda/api/test/test_project_delete_participant_links.py::test_without_the_participants_table_the_delete_refuses_before_its_fence
digest: 5e61ef13e339f877359267f8343576bbe8975312dea3eb1e6599aabeaf5a41b7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

A project's delete removes its participant links (7.558.00, voc-mp-h, TENETS.md D5): the delete takes every link of
the project (its list's and people's `project_ids` forgotten first, so a rerun finishes), a link a writer puts while
the delete runs is taken back (each writer reads again whether the project stands), a delete stopped at its links stays
deleting and its retry finishes them, a workspace's delete never reaches the deployment's links; a backfill script
removes the links of deletes finished before this release, dry run first and `--apply` only with an operator and an
audit row; M3's delta copies a deleted project's links as a route of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_participant_links.py::test_without_the_participants_table_the_delete_refuses_before_its_fence
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 48 tree at 6e6183324 with its landing fix staged (tree efe02c90). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The participants table is required only when the links are reached, after the fence and the audit row, not before the fence. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1737,1 +1737,1 @@
-    participants = configured_table(get_participants_table(), 'Participants')
+    participants = None
@@ -1786,1 +1786,2 @@
-    _delete_project_participant_links(participants, project_id, workspace=workspace)
+    participants = configured_table(get_participants_table(), 'Participants')
+    _delete_project_participant_links(participants, project_id, workspace=workspace)
```

## Red

```
___ test_without_the_participants_table_the_delete_refuses_before_its_fence ____
<scratch>/voc-datalake/lambda/api/test/test_project_delete_participant_links.py:118: in test_without_the_participants_table_the_delete_refuses_before_its_fence
    assert (meta['status'], PROJECT_DELETION_ATTRIBUTE in meta) == ('active', False)
E   AssertionError: assert ('deleting', True) == ('active', False)
E     
E     At index 0 diff: 'deleting' != 'active'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_delete_participant_links.py::test_without_the_participants_table_the_delete_refuses_before_its_fence
============================== 1 failed in 2.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_delete_participant_links.py::test_without_the_participants_table_the_delete_refuses_before_its_fence
============================== 1 passed in 2.05s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

```
============================== 1 passed in 2.24s ===============================
```

## Reasons

- **tests_item**: With no participants table the delete raises ConfigurationError('Participants...'), META stays active with no deletion mark, the links stay.
- **real_path**: the participant links' own code (`lambda/shared/participants_lists.py`, the project delete in `lambda/shared/projects.py`, the link routes, `scripts/projects/` backfill, `migrate_copy.py`'s delta) through their real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
