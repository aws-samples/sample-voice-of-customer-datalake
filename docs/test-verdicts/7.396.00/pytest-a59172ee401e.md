---
item: 7.396.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
digest: a6a2e2ccc1a5e398134139b014195c9286231d64635525d3278d4d20f98cd658
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, part 2 (E1): M2's engineering step copies the engineering agents' rows into default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

Two walls taken down together: the engineering table's audit rows are placed in the copied family, and a row without the scope is copied instead of refused.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -94,7 +94,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None, names_sort_key: bool = False) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)
+    return tuple(Form(table, key, 'engineering' if table == 'voc-engineering' else family, kind, personal, sk, owner, names_sort_key) for key in keys)
 
 
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -181,8 +181,7 @@
                     raise ItemRefused(family, INDEX_NOT_PLACED)
                 copied[name] = _head_rescoped(value, heads, family, ws)
             elif scope is not None:
-                if not value.startswith(scope):
-                    raise ItemRefused(family, SCOPE_MISSING)
+
                 copied[name] = prefix + value[len(scope):]
             elif value.startswith('WS#'):
                 raise ItemNamesWorkspace(family)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:141: in test_the_audit_and_another_workspaces_rows_are_never_copied
E   assert not True
E    +  where True = any(<generator object test_the_audit_and_another_workspaces_rows_are_never_copied.<locals>.<genexpr> at 0xf58d7b8c3010>)
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `migration_families.py` and `migration_copy.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The audit and another workspaces rows are never copied.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py engineering`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (two walls taken down together: the engineering table's audit rows are placed in the copied family, and a row without the scope is copied instead of refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.396.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.396.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.396.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.396.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.396.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 57 (at 8df117e84, staged tree 94f71b76): 7.580.00 (3g3-c slice 2b) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
