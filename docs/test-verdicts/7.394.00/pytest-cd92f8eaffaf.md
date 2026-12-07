---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_stepped_in_one_table_still_waits_in_another
digest: ef884608b330605e1bc7ea64f2337ab2d107ba0658df0d21a4aa0742c8f817be
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: c9289346d
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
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
@@ -305,7 +305,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2209: in test_a_family_stepped_in_one_table_still_waits_in_another
E   AssertionError: assert False
E    +  where False = <function awaiting_step at 0xe309dcd796f0>('projects', 'moves', ['voc-projects', 'voc-agents'])
E    +    where <function awaiting_step at 0xe309dcd796f0> = <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'>.awaiting_step
E    +      where <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.families
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_stepped_in_one_table_still_waits_in_another
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
