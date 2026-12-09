---
item: 7.509.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
digest: 1ff20ede4f91ae9360525b09c6f2db99a9cffeac8984f0af585be9f6319c8ac4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ec9a1890a
tree: cb4199ab3404c268806ffe626a5d501fda623411
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

engineering_job loses its AS_DEPLOYMENT_OF clause: a run carried as the deployment's scope that still names another workspace is judged by that workspace and gets no engineering work.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -124,7 +124,7 @@
     or the engineering scope's own workspace's (default's, once ``ENGINEERING_WORKSPACE`` names it: its feedback is
     what the agents read from then on). Never any other workspace's (D8)."""
     named = run.get(WORKSPACE_FIELD)
-    if not named or run.get(AS_DEPLOYMENT_OF):
+    if not named:  # voc-eval break
         return True   # (runs.py ``walk_scope`` None, read without building a scope: the deployment's scope)
     own = scope_workspace()
     # The id compared as it is carried, no scope built from it: a job naming any other value is never the scope's.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:397: in test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
E   AssertionError: assert False
E    +  where False = <function has_work at 0xf00fef058670>({'mode': 'erase', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'as_deployment_of': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +    where <function has_work at 0xf00fef058670> = engineering_lineage.has_work
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `engineering_lineage.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run carried as the deployments scope has work whatever workspace it still names.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineering_job loses its AS_DEPLOYMENT_OF clause: a run carried as the deployment's scope that still names another workspace is judged by that workspace and gets no engineering work), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
