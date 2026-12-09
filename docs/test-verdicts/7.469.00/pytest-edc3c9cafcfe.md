---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
digest: 19ed3d73f2e5e21bc75b46ad3f82c7a923953c366e4541734c1c4c442fc8feb3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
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

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage ____
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:56: in test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
    assert engineering_lineage.has_work(flipped)   # it deletes the deployment's reviews, which engineering runs cite
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert False
E    +  where False = <function has_work at 0xfd29ed8fbc10>({'mode': 'erase', 'job_workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'as_deployment_of': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +    where <function has_work at 0xfd29ed8fbc10> = engineering_lineage.has_work
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
============================== 1 failed in 0.14s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]

============================== 1 passed in 0.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]

============================== 1 passed in 0.10s ===============================
```

## Reasons

- **Tests the item.** A defaults job run as the deployments owes the engineering lineage.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (has_work treats a default's job run as the deployment's scope as a workspace's own job, so it owes no engineering lineage), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's. The Break's line is the one the carry renumbered (its comment names 7.469.00, was 7.502.00); the change to the code is the same.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
