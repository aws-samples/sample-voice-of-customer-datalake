---
item: 7.202.00
test: voc-datalake/lambda/shared/test/test_project_delete_record.py::test_a_row_under_its_own_key_counts_whatever_the_window
digest: bf653c34dca23d788a958f0b8c21ac5379c3c421587dd2cebcf4ee519f9473cc
verdict: ACCEPT
evaluator: voc-eval/105
author: voc-mp-d/author
sha: b77f0f3fa
tree: b92f7446ab756d98fc3594dc8d40c9a92cda6a9f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_delete_record.py::test_a_row_under_its_own_key_counts_whatever_the_window
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

The deterministic key `project#{id}` is no longer read: only the window of timestamped keys is.

```diff
diff --git a/voc-datalake/lambda/shared/project_delete_record.py b/voc-datalake/lambda/shared/project_delete_record.py
--- a/voc-datalake/lambda/shared/project_delete_record.py
+++ b/voc-datalake/lambda/shared/project_delete_record.py
@@ -61,8 +61,6 @@
     partition bounded around the delete's finish (timestamped keys only, never the deterministic ones, which sort
     after every time), filtered to the project's own kind and id in the deployment. A META with no usable time
     (never written so) is looked up in every timestamped key, logged."""
-    if table.get_item(Key={'pk': AUDIT_PK, 'sk': f'project#{project_id}'}, ConsistentRead=True).get('Item'):
-        return True
     finished = finish_time(meta)
     if finished is None:
         logger.warning('A finished project delete has no deleted_at time: every older audit row is read',
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py F          [100%]
voc-datalake/lambda/shared/test/test_project_delete_record.py:47: in test_a_row_under_its_own_key_counts_whatever_the_window
E   AssertionError: assert False is True
E    +  where False = project_delete_recorded(dynamodb.Table(name='projects'), 'p1', {'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'status': 'deleted', ...})
FAILED voc-datalake/lambda/shared/test/test_project_delete_record.py::test_a_row_under_its_own_key_counts_whatever_the_window
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `project_delete_record.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py .          [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py .          [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py .          [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A row under the deterministic key `project#{id}` counts, whatever the window around the finish.
- **Real path.** The real `shared.project_delete_record` functions over the suite's moto projects table, the store edge.
- **Not a tautology.** The expected rows, ids, reasons and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the key read dropped, only the window is searched, and a row under its own key is not found.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa), the first record of this test: the Break, Red and Green above are this run's.
