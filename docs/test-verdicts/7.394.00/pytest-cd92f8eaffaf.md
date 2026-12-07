---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_stepped_in_one_table_still_waits_in_another
digest: 3466e4edcbff2f2ece88095489c23878a77e000574bb6b962d1f5683024afe9b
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

M1's precondition 2 refuses a family M2 has no step for (voc-mp-e's finding 1, a trust gap, D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_stepped_in_one_table_still_waits_in_another
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A family stepped in one table is taken as stepped in every table.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -274,7 +274,7 @@
     """Whether a family placed ``moves`` holds rows in a table no M2 step copies it from yet (``STEPPED``;
     ``MOVED_IN_PLACE`` apart): precondition 2 refuses them as it does a blocker's, since ``blocker`` means no workspace
     form yet or no M2 step for it, and a copy run now would leave them behind."""
-    return kind == MOVES and family not in MOVED_IN_PLACE and any((table, family) not in STEPPED for table in tables)
+    return kind == MOVES and family not in MOVED_IN_PLACE and family not in {stepped for _table, stepped in STEPPED}
 
 
 #: A table whose every row not claimed above is this family (any key form).
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2102: in test_a_family_stepped_in_one_table_still_waits_in_another
E   AssertionError: assert False
E    +  where False = <function awaiting_step at 0xf44a2c6f6400>('settings', 'moves', ['voc-aggregates', 'voc-projects'])
E    +    where <function awaiting_step at 0xf44a2c6f6400> = <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'>.awaiting_step
E    +      where <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.families
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_stepped_in_one_table_still_waits_in_another
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A family stepped in one table still waits in another.
- **Real path.** The real dry run's checks (`scripts/workspaces/migrate_default.py`, `migration_families.py`, `migration_quiet.py`) and M2's step table, loaded by path; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a family stepped in one table is taken as stepped in every table), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.394.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
