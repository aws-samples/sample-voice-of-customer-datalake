---
item: 7.202.00
test: voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_apply_writes_each_missing_row_marked_as_backfilled_by_the_operator
digest: 28a7a9076c9c8808a18cff57285d664e38d096aad19ea77fafc52353104f7bab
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_apply_writes_each_missing_row_marked_as_backfilled_by_the_operator
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

The rows the backfill writes give another reason than its own.

```diff
diff --git a/voc-datalake/scripts/projects/backfill_project_delete_audit.py b/voc-datalake/scripts/projects/backfill_project_delete_audit.py
--- a/voc-datalake/scripts/projects/backfill_project_delete_audit.py
+++ b/voc-datalake/scripts/projects/backfill_project_delete_audit.py
@@ -81,7 +81,7 @@
     for project_id, meta in missing:
         # Looked up again before the write (put only if absent): a row written since the read, by an admin's retry of
         # the delete, is reported, never doubled.
-        wrote = record_missing_project_delete(table, project_id, meta, actor=actor, reason=BACKFILL_REASON)
+        wrote = record_missing_project_delete(table, project_id, meta, actor=actor, reason='late')
         written += int(wrote)
         report(f'{project_id}: {"recorded" if wrote else "already recorded meanwhile"}')
     return written
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py F [100%]
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py:70: in test_apply_writes_each_missing_row_marked_as_backfilled_by_the_operator
E   AssertionError: assert [('late', {'s...ator'}, True)] == [('backfilled...ator'}, True)]
E     
E     At index 0 diff: ('late', {'sub': 'operator-sub-1', 'kind': 'operator'}, True) != ('backfilled: the delete finished without its record (before 7.199.00); the actor is who ran the backfill, not who deleted (unknown), and recorded_at is the run (scripts/projects/backfill_project_delete_audit.py)', {'sub': 'operator-sub-1', 'kind': 'operator'}, True)
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_apply_writes_each_missing_row_marked_as_backfilled_by_the_operator
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `backfill_project_delete_audit.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** `--apply` writes each missing row once, with the backfill's reason, the operator as its actor and the delete's own time.
- **Real path.** The real backfill script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, ids, reasons and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With another reason, the rows do not say they were backfilled.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa), the first record of this test: the Break, Red and Green above are this run's.
