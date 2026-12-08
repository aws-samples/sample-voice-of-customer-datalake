---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
digest: ce100f90b6d2fb48a3b87c4e400d582ec21c0b50ac45a3ea117b09385d328929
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

With no mark at all, a workspace's job is still run as the deployment's scope, so default's job before the mark reaches the deployment's rows.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -410,7 +410,7 @@
         if carried is not None:
             raise ValueError('The run was carried as the deployment for a field that never runs so')
         return False   # an erasure by email keeps its own walk: run as the deployment it would reach every workspace
-    as_deployment = marked_workspace(workspaces) == scope.ws   # read at each invocation: a carried flag alone
+    as_deployment = marked_workspace(workspaces) in (scope.ws, None)  # voc-eval break   # read at each invocation: a carried flag alone
     # selects nothing
     if carried and not as_deployment:
         raise ValueError('The run was carried as the deployment of a workspace no mark names')
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:73: in test_before_the_mark_defaults_job_walks_default_only
E   AssertionError: assert (set(), {'john'}) == ({'deployments'}, {'john'})
E     
E     At index 0 diff: set() != {'deployments'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 1.32s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 1.38s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 1.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Before the mark defaults job walks default only.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (with no mark at all, a workspace's job is still run as the deployment's scope, so default's job before the mark reaches the deployment's rows), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
