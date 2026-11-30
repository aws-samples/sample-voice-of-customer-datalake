---
item: 7.202.00
test: voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_apply_without_a_valid_operator_writes_nothing[email]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_apply_without_a_valid_operator_writes_nothing[email]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

An operator's id may hold an `@`, so an email passes.

```diff
diff --git a/voc-datalake/scripts/projects/one_off_cli.py b/voc-datalake/scripts/projects/one_off_cli.py
--- a/voc-datalake/scripts/projects/one_off_cli.py
+++ b/voc-datalake/scripts/projects/one_off_cli.py
@@ -19,7 +19,7 @@
 sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))
 
 #: An operator's id: a user sub (a UUID) or a role's name, no spaces and no ``@`` (never a person's name or address).
-OPERATOR_ID_RE: Final = re.compile(r'[A-Za-z0-9._:/-]{1,128}')
+OPERATOR_ID_RE: Final = re.compile(r'[A-Za-z0-9._:/@-]{1,128}')
 
 
 def operator_actor(operator: object) -> dict[str, str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py F [100%]
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py:117: in test_apply_without_a_valid_operator_writes_nothing
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py::test_apply_without_a_valid_operator_writes_nothing[email]
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `one_off_cli.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_backfill_project_delete_audit_script.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** `--apply` with an email as the operator is refused before anything is written.
- **Real path.** The real backfill script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, ids, reasons and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With an `@` allowed in an operator's id, the email passes and no ValueError is raised.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa), the first record of this test: the Break, Red and Green above are this run's.
