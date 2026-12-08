---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_an_erasure_by_email_carried_as_the_deployment_fails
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_an_erasure_by_email_carried_as_the_deployment_fails
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

An erasure by email carried as the deployment drops the flag and runs as default's own walk instead of failing.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -408,7 +408,7 @@
         raise ValueError("The run's carried scope names another workspace than its job")
     if reaches_workspaces(str(run.get('field'))) or workspaces is None:
         if carried is not None:
-            raise ValueError('The run was carried as the deployment for a field that never runs so')
+            run.pop(AS_DEPLOYMENT_OF, None)  # voc-eval break
         return False   # an erasure by email keeps its own walk: run as the deployment it would reach every workspace
     as_deployment = marked_workspace(workspaces) == scope.ws   # read at each invocation: a carried flag alone
     # selects nothing
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py:34: in test_an_erasure_by_email_carried_as_the_deployment_fails
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_an_erasure_by_email_carried_as_the_deployment_fails
========================= 1 failed, 1 warning in 1.51s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure by email carried as the deployment fails.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an erasure by email carried as the deployment drops the flag and runs as default's own walk instead of failing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
