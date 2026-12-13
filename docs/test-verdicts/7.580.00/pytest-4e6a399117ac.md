---
item: 7.580.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheMigrationDefault::test_a_value_that_is_no_workspace_id_is_read_as_none_never_raising[default]
digest: 00af5b3b682dbb695facd49f171749bc9d9579a000846d5cd5f7e92bc4f12c64
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheMigrationDefault::test_a_value_that_is_no_workspace_id_is_read_as_none_never_raising[default]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

migration_default accepts the literal 'default' as if it were a workspace id.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -125,7 +125,7 @@
     value = (os.environ if environ is None else environ).get(MIGRATION_DEFAULT_ENV, '')
     if not value:
         return None
-    if not is_workspace_id(value):
+    if not is_workspace_id(value) and value != DEFAULT_ENGINEERING_SCOPE:  # voc-eval break
         logger.warning(f'{MIGRATION_DEFAULT_ENV} names no workspace id: read as unset')
         return None
     return value
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:117: in test_a_value_that_is_no_workspace_id_is_read_as_none_never_raising
E   AssertionError: assert 'default' is None
E    +  where 'default' = <function migration_default at 0xf573b421a6c0>({'MIGRATION_DEFAULT_WORKSPACE': 'default'})
E    +    where <function migration_default at 0xf573b421a6c0> = engineering_lineage.migration_default
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheMigrationDefault::test_a_value_that_is_no_workspace_id_is_read_as_none_never_raising[default]
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `engineering_lineage.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A value that is no workspace id is read as none never raising.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (migration_default accepts the literal 'default' as if it were a workspace id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 57 at 8df117e84, staged tree 94f71b76 (voc-mp-e's helper split: `migrate_scripts.py` back as it was, the engineering steps' additions in `migrate_scripts_retention.py`), after the first record above, on the same break. The Break, Red and Green above are this run's.
