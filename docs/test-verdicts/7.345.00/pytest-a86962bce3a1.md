---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
digest: 45b78880e5cafc16957fea26c0e0825d68f97c7a5af761cec93ec67a0562401d
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A failed read of the default slug's guard is read as no default.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -205,7 +205,10 @@
     a whole source) reaches them too: M2's window, built in 7.345.00 (addition 1 asks it until the cleanup ends; M3,
     which first writes default ``active``, extends it to the time after the mark). Two strongly consistent GetItems;
     a failed read raises (never read as no default)."""
-    guard = consistent_item(table, DEFAULT_GUARD_KEY, DEFAULT_GUARD_ATTRIBUTES)
+    try:
+        guard = consistent_item(table, DEFAULT_GUARD_KEY, DEFAULT_GUARD_ATTRIBUTES)
+    except ClientError:
+        return None
     ws = (guard or {}).get('workspace_id')
     if not isinstance(ws, str) or not is_workspace_id(ws):
         return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py F            [100%]
voc-datalake/lambda/shared/test/test_platform_workspaces.py:347: in test_a_failed_read_raises_never_read_as_no_default
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A failed read raises never read as no default.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a failed read of the default slug's guard is read as no default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
