---
item: 7.580.00
test: voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_m2s_engineering_steps_wait_for_the_flag
digest: 18bc5002bd1344e30b75a581150ec7c9c284bbf21c2b63f739886f648058c789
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_m2s_engineering_steps_wait_for_the_flag
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

ERASURE_GATED_STEPS loses 'engineering': M2's engineering row step copies before the erasure walks default's id.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2547,7 +2547,7 @@
 #: carries -c migrationDefault naming default's id (lib/utils/migration-default.ts), since until then an erasure by
 #: email walks only the originals and would miss the copies. Deploy with the flag, then run the step again.
 ERASURE_NOT_READY: Final = 'erasure_not_ready'
-ERASURE_GATED_STEPS: Final = frozenset({'engineering', 'engineering-agents'})
+ERASURE_GATED_STEPS: Final = frozenset({'engineering-agents'})  # voc-eval break
 #: voc-retention's variables that name the id its erasure walks besides ``default`` (LOCKSTEP with
 #: lib/utils/migration-default.ts ``MIGRATION_DEFAULT_ENV`` and lambda/shared/engineering_scope.py's variable) and its
 #: function's base name (lib/utils/function-names.ts ``RETENTION_FUNCTION_BASE_NAME``).
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py:68: in test_m2s_engineering_steps_wait_for_the_flag
E   AssertionError: assert {'engineering...ering-agents'} == frozenset({'e...ring-agents'})
E     
E     Extra items in the left set:
E     'engineering'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_m2s_engineering_steps_wait_for_the_flag
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M2s engineering steps wait for the flag.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (eRASURE_GATED_STEPS loses 'engineering': M2's engineering row step copies before the erasure walks default's id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 57 at 8df117e84, staged tree 94f71b76 (voc-mp-e's helper split: `migrate_scripts.py` back as it was, the engineering steps' additions in `migrate_scripts_retention.py`), after the first record above, on the same break. The Break, Red and Green above are this run's.
