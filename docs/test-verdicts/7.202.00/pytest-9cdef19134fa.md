---
item: 7.202.00
test: voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not
digest: e17c678c3780a679c3117969c58d9882adecf6afd0676a6369d88c896b2352c8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The audit backfill (one-off, operator-run): every finished deployment project delete that has no `AUDIT#delete` row gets one. scripts/projects/backfill_project_delete_audit.py lists them from the project registry (dry run by default) and with `--apply --operator ID` writes each missing row once, marked as backfilled, with the delete's own time (`unknown` without one) and the operator as its actor. Its shared core, shared/project_delete_record.py, finds a row by its key or an older timestamped one around the finish, and the API's late row uses the same core.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

The workspace filter dropped: a workspace's row stands for the deployment's project.

```diff
diff --git a/voc-datalake/scripts/projects/backfill_project_delete_audit.py b/voc-datalake/scripts/projects/backfill_project_delete_audit.py
--- a/voc-datalake/scripts/projects/backfill_project_delete_audit.py
+++ b/voc-datalake/scripts/projects/backfill_project_delete_audit.py
@@ -54,7 +54,7 @@
     consistent read of the audit partition (the project rows of the deployment kept), never a window around the
     finish, so an older row written long after its delete counts and is never doubled."""
     rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(AUDIT_PK), 'ConsistentRead': True,
-                              'FilterExpression': Attr('kind').eq('project') & Attr('target.workspace').not_exists(),
+                              'FilterExpression': Attr('kind').eq('project'),
                               'ProjectionExpression': '#target', 'ExpressionAttributeNames': {'#target': 'target'}})
     return {str(row['target'].get('project_id')) for row in rows if isinstance(row.get('target'), dict)}
 
```

## Red

```
___ test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not ___
<scratch>/voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py:103: in test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not
    assert [project_id for project_id, _meta in missing] == ['gone', 'timeless']
E   AssertionError: assert ['timeless'] == ['gone', 'timeless']
E     
E     At index 0 diff: 'timeless' != 'gone'
E     Right contains one more item: 'timeless'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not
============================== 1 failed in 1.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

## Reasons

- **Tests the item.** An older row of the project counts even a day after its finish, and a workspace's row for the same id does not.
- **Real path.** The real backfill script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, ids, reasons and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the workspace filter dropped, a workspace's row stands for the deployment's project.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.202.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
