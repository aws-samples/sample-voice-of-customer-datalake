---
item: 7.396.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
digest: 5feb00cfd68cfd064f264f0320fc30bb42366b9be8de8db6d0642849ae1d793d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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
@@ -91,7 +91,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys)
+    return tuple(Form(table, key, 'engineering' if table == 'voc-engineering' else family, kind, personal, sk, owner) for key in keys)
 
 
 _AGG, _PRJ = 'voc-aggregates', 'voc-projects'
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -175,8 +175,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:138: in test_the_audit_and_another_workspaces_rows_are_never_copied
E   assert not True
E    +  where True = any(<generator object test_the_audit_and_another_workspaces_rows_are_never_copied.<locals>.<genexpr> at 0xf8e4c21158a0>)
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_audit_and_another_workspaces_rows_are_never_copied
========================= 1 failed, 1 warning in 1.12s =========================
```

## Green

After `migration_families.py` and `migration_copy.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 2.21s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 1.23s =========================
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
