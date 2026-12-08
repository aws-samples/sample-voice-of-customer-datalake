---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
digest: 8e01f6cf60eda9337ab086188457c96f2e52be15d68e0087a56ba3c5d798e45a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

has_work treats a default's job run as the deployment's scope as a workspace's own job, so it owes no engineering lineage.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -147,7 +147,7 @@
     """A run that names no workspace and is the deployment's erasure (always: a rerun reaches what an earlier one
     left), or a retention window that deleted an item of the deployment's own feedback (the only reviews an
     engineering run cites)."""
-    if walk_scope(run) is not None:   # a default's job run as the deployment's scope (7.469.00) deletes its reviews too
+    if walk_scope(run) is not None or run.get('job_workspace_id'):  # voc-eval break
         return False
     if run.get('mode') == MODE_ERASE:
         return True
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:56: in test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
E   AssertionError: assert False
E    +  where False = <function has_work at 0xf089a44a7b60>({'mode': 'erase', 'job_workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'as_deployment_of': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +    where <function has_work at 0xf089a44a7b60> = engineering_lineage.has_work
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `engineering_lineage.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A defaults job run as the deployments owes the engineering lineage.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (has_work treats a default's job run as the deployment's scope as a workspace's own job, so it owes no engineering lineage), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's. The Break's line is the one the carry renumbered (its comment names 7.469.00, was 7.502.00); the change to the code is the same.
