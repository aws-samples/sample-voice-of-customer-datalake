---
item: 7.580.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_a_deployment_without_the_retention_function_is_refused_too
digest: ad70202f88a8514bfb8262e3ae1445a3f5b1003688e13cc8a5e0f2409bbc1c7f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_a_deployment_without_the_retention_function_is_refused_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

An empty erasure reach (no retention function, or no flag) reads as reaching default's id: the gate fails open.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2789,7 +2789,7 @@
             # Nothing walked and no checkpoint written: a deploy that adds the table later is copied by a rerun.
             return report(m1.READY, outcome=TABLE_NOT_DEPLOYED, workspace_id=found)
         if (step in ERASURE_GATED_STEPS and store.has_table(COPY_STEPS['engineering'][0])
-                and found not in store.erasure_reach()):
+                and found not in (store.erasure_reach() or {found})):  # voc-eval break
             return report(m1.REFUSED, reason=ERASURE_NOT_READY, workspace_id=found)
         if step in (FEEDBACK_STEP, RADAR_REVIEWS_STEP) and not _objects_walk_done(store, found):
             # The items' objects are the object copy's to copy: this step copies only those written since its walk, so
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:195: in test_a_deployment_without_the_retention_function_is_refused_too
E   AssertionError: assert None == 'erasure_not_ready'
E    +  where None = <built-in method get of dict object at 0xe318dfb34700>('reason')
E    +    where <built-in method get of dict object at 0xe318dfb34700> = {'status': 'ready', 'step': 'engineering', 'applied': True, 'checked_at': '2026-12-16T12:00:00.966191+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'engineering', 'applied': True, 'checked_at': '2026-12-16T12:00:00.966191+00:00', ...} = run_copy_step(<module 'migrate_copy' from 'voc-datalake/scripts/workspaces/migrate_copy.py'>, 'engineering', Store(default_holder=<function store_for.<locals>.<lambda> at 0xe318dfb140f0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xe31
E    +        where Store(default_holder=<function store_for.<locals>.<lambda> at 0xe318dfb140f0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xe318dfb17320>, object_records=<function store_for.<locals>.<lambda> at 0xe318dfb173d0>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe318dfb140f0>, meta=<function store_fo..., aggregates=dyn
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_a_deployment_without_the_retention_function_is_refused_too
========================= 1 failed, 1 warning in 1.07s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment without the retention function is refused too.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an empty erasure reach (no retention function, or no flag) reads as reaching default's id: the gate fails open), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 57 at 8df117e84, staged tree 94f71b76 (voc-mp-e's helper split: `migrate_scripts.py` back as it was, the engineering steps' additions in `migrate_scripts_retention.py`), after the first record above, on the same break. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
