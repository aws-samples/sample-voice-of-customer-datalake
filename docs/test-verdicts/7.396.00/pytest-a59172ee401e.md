---
item: 7.396.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
digest: 08bdb6140a3064472ab6434e56d2854c97c1b2ad0f870a4628d439aaf86f3894
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
@@ -87,7 +87,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys)
+    return tuple(Form(table, key, 'engineering' if table == 'voc-engineering' else family, kind, personal, sk, owner) for key in keys)
 
 
 _AGG, _PRJ = 'voc-aggregates', 'voc-projects'
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -132,8 +132,6 @@
     for name, value in item.items():
         if name in rewritten and isinstance(value, str):
             if scope is not None:
-                if not value.startswith(scope):
-                    raise ItemRefused(family, SCOPE_MISSING)
                 copied[name] = prefix + value[len(scope):]
             elif value.startswith('WS#'):
                 raise ItemNamesWorkspace(family)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:137: in test_the_audit_and_another_workspaces_rows_are_never_copied
E   assert not True
E    +  where True = any(<generator object test_the_audit_and_another_workspaces_rows_are_never_copied.<locals>.<genexpr> at 0xf84e2116c220>)
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `migration_families.py` and `migration_copy.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.77s =========================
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
