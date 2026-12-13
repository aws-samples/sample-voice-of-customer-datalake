---
item: 7.580.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_actors_of_a_run_m2_copied_are_erased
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_actors_of_a_run_m2_copied_are_erased
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

The actors walk ends after len(ERASURE_SCOPES) scopes, never starting the migration default's.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -175,7 +175,7 @@
                 'listed': following is None}
     if part['month'] < max(FIRST_MONTH, clock().strftime('%Y-%m')):
         return {**part, 'month': next_month(part['month']), 'from': None, 'listed': False}
-    return _scope_start(part['scope'] + 1) if part['scope'] + 1 < len(engineering_lineage.walked_scopes()) else None
+    return _scope_start(part['scope'] + 1) if part['scope'] + 1 < len(engineering_lineage.ERASURE_SCOPES) else None  # voc-eval break
 
 
 def _run_step(run: dict[str, Any], view: Any, walked: str, part: dict[str, Any], people: Collection[str],
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:94: in test_the_actors_of_a_run_m2_copied_are_erased
E   AssertionError: assert '84c346b4-1211-49da-a8ef-104ccf489c45' != '84c346b4-1211-49da-a8ef-104ccf489c45'
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_actors_of_a_run_m2_copied_are_erased
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The actors of a run m2 copied are erased.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the actors walk ends after len(ERASURE_SCOPES) scopes, never starting the migration default's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 57 at 8df117e84, staged tree 94f71b76 (voc-mp-e's helper split: `migrate_scripts.py` back as it was, the engineering steps' additions in `migrate_scripts_retention.py`), after the first record above, on the same break. The Break, Red and Green above are this run's.
