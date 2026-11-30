---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_finished_delete_without_its_row_gets_exactly_one_from_the_retry
digest: 4917f55168c9c5ee4889771bd74398d56c6e25816fdbc523863a1cf83e6a68ec
verdict: ACCEPT
evaluator: voc-eval/102
author: voc-mp-d/author
sha: 747e4d4af
tree: cfad9b02cbae661eae4c82d54ae160e63d4ab803
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete writes its one `AUDIT#delete` row (`project#<id>`, `record_delete_once`) at the decision, right after the fence and before any sweep, so a delete that cannot write it deletes nothing and one that stops later keeps the first actor. A deployment admin's retry of a finished delete with no row writes only that row, labelled late (`deleted_at` the META's in UTC, `recorded_at` the retry's, the retrying admin the actor); with the row there it writes nothing and the route answers 404. An older `<iso>#<uuid>` row is found in a window around the META's `deleted_at`. No other route, nor the owner, reaches a finished delete.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_finished_delete_without_its_row_gets_exactly_one_from_the_retry
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

A finished delete is reopened: its retry runs the whole delete again (no early return to the late row).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1628,9 +1628,6 @@
     project_key = project_pk(project_id, workspace=None)
     meta_key = project_meta_key(project_id, workspace=None)
     meta = projects_table.get_item(Key=meta_key, ConsistentRead=True).get('Item') or {}
-    if meta.get('status') == PROJECT_DELETED_STATUS:
-        # A finished delete: only its audit row, if that was lost (7.199.00); the fence must not reopen it.
-        return _record_a_finished_delete(project_id, meta, actor)
     now = now_iso()
     _start_project_deletion(project_id, meta_key, now)
     # The audit row at the decision (7.199.00): after the fence, before any sweep, once only (``record_delete_once``,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py F          [100%]
voc-datalake/lambda/api/test/test_project_delete_audit_row.py:55: in test_a_finished_delete_without_its_row_gets_exactly_one_from_the_retry
E   AssertionError: assert {'success': True} == {'success': T...corded': True}
E     
E     Omitting 1 identical items, use -vv to show
E     Right contains 1 more item:
E     {'recorded': True}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_finished_delete_without_its_row_gets_exactly_one_from_the_retry
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A retry of a finished delete with no row writes exactly that row, labelled late, and nothing else.
- **Real path.** The real `delete_project` over the suite's moto projects table, the store edge; only a write is made to fail where the test says.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the delete reopened, the answer is not the late row's (line 55).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/62, tree 5782bd2e: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects.py) red at line 55, green 3/3 (0.88, 0.90, 0.87 s).
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
