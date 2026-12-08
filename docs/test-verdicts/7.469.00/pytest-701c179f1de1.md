---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_deployments_job_carried_as_a_defaults_fails_and_deletes_nothing
digest: 8bffc5955068901f093d6d991900a6d5491f23ad08c8d756cbe1da16366f092f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_deployments_job_carried_as_a_defaults_fails_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

A deployment's own job carrying as_deployment_of is no longer refused at setup, so it runs and deletes.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -449,7 +449,7 @@
     scope = _named_workspace(job)
     if (scope.ws if scope else None) != (partition.ws if partition else None):
         raise ValueError('The job row names another workspace than its partition')
-    if scope is None and run.get(AS_DEPLOYMENT_OF):
+    if False and scope is None and run.get(AS_DEPLOYMENT_OF):  # voc-eval break
         raise ValueError("The deployment's own job was carried as a default's")   # only a default's job flips
     if scope is not None and _as_the_deployment(run, scope, workspaces):
         if run['generation'] == 0:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py:26: in test_a_deployments_job_carried_as_a_defaults_fails_and_deletes_nothing
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_deployments_job_carried_as_a_defaults_fails_and_deletes_nothing
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployments job carried as a defaults fails and deletes nothing.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a deployment's own job carrying as_deployment_of is no longer refused at setup, so it runs and deletes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
