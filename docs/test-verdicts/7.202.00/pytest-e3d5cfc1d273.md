---
item: 7.202.00
test: voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_a_second_run_finds_nothing_and_writes_nothing
digest: e17c678c3780a679c3117969c58d9882adecf6afd0676a6369d88c896b2352c8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The audit backfill (one-off, operator-run): every finished deployment project delete that has no `AUDIT#delete` row gets one. scripts/projects/backfill_project_delete_audit.py lists them from the project registry (dry run by default) and with `--apply --operator ID` writes each missing row once, marked as backfilled, with the delete's own time (`unknown` without one) and the operator as its actor. Its shared core, shared/project_delete_record.py, finds a row by its key or an older timestamped one around the finish, and the API's late row uses the same core.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_a_second_run_finds_nothing_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

No recorded project is ever found: every finished delete is listed again on each run.

```diff
diff --git a/voc-datalake/scripts/projects/backfill_project_delete_audit.py b/voc-datalake/scripts/projects/backfill_project_delete_audit.py
--- a/voc-datalake/scripts/projects/backfill_project_delete_audit.py
+++ b/voc-datalake/scripts/projects/backfill_project_delete_audit.py
@@ -56,7 +56,7 @@
     rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(AUDIT_PK), 'ConsistentRead': True,
                               'FilterExpression': Attr('kind').eq('project') & Attr('target.workspace').not_exists(),
                               'ProjectionExpression': '#target', 'ExpressionAttributeNames': {'#target': 'target'}})
-    return {str(row['target'].get('project_id')) for row in rows if isinstance(row.get('target'), dict)}
+    return set()
 
 
 def finished_without_a_row(table: Any) -> list[tuple[str, dict[str, Any]]]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py F [100%]
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py:109: in test_a_second_run_finds_nothing_and_writes_nothing
E   AssertionError: assert ([('gone', {'...d', ...})], 0) == ([], 0)
E     
E     At index 0 diff: [('gone', {'pk': 'PROJECT#gone', 'sk': 'META', 'project_id': 'gone', 'status': 'deleted', 'deletion_started_at': '2026-11-20T10:00:00+00:00', 'deleted_at': '2026-11-20T10:00:00+00:00'}), ('kept', {'pk': 'PROJECT#kept', 'sk': 'META', 'project_id': 'kept', 'status': 'deleted', 'deletion_started_at': '2026-11-20T10:00:00+00:00', 'deleted_at': '2026-11-20T10:00:00+00:00'}), ('ol
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_a_second_run_finds_nothing_and_writes_nothing
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `backfill_project_delete_audit.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

## Reasons

- **Tests the item.** A second run finds nothing and writes nothing.
- **Real path.** The real backfill script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, ids, reasons and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With no recorded project ever found, the second run lists every finished delete again.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.202.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
