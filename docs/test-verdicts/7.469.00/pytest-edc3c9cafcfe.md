---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
digest: 28a378a44ae578bd9d8a86e84cc9303980798c282e58badfcb46cf5d6a97757d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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

(Refitted to the code as it is now, the same rule: a default's job run as the deployment's scope is taken as a workspace's own job (no engineering lineage).) has_work treats a default's job run as the deployment's scope as a workspace's own job, so it owes no engineering lineage.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
index 341de5483..c22b491a6 100644
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -312,7 +312,7 @@
     deleted an item of the deployment's own feedback, or, once the scope is default's id, one that deleted in default
     (named in its ``LINEAGE_WORKSPACES``) or in every workspace at once (``LINEAGE_ALL``, which then counts as reaching
     default too: the reviews an engineering run cites). Never another workspace's job."""
-    if not engineering_job(run):
+    if not engineering_job(run) or run.get('job_workspace_id'):  # voc-eval3 break
         return False
     if run.get('mode') == MODE_ERASE:
         return True
```

## Red

```
___ test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage ____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:56: in test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
    assert engineering_lineage.has_work(flipped)   # it deletes the deployment's reviews, which engineering runs cite
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert False
E    +  where False = <function has_work at 0xef5ef52cfab0>({'mode': 'erase', 'job_workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'as_deployment_of': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +    where <function has_work at 0xef5ef52cfab0> = engineering_lineage.has_work
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
============================== 1 failed in 0.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage
============================== 1 passed in 0.10s ===============================
```

```
============================== 1 passed in 0.10s ===============================
```

```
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
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
