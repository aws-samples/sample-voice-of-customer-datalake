---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be
digest: f50d5f7cab15ff9fbd4a09c0f42481ff21fba00d642d54bb5282c23ba6bb573e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

The exemption from DeploymentMoved for a default's job run as the deployment's scope is dropped, so it is refused past the move.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -402,7 +402,7 @@
     nothing more."""
     if run.get('mode') != MODE_ERASE or not migration_hold.holds(run) or reaches_workspaces(str(run.get('field'))):
         return
-    if run.get(AS_DEPLOYMENT_OF):   # default's own job, run as the deployment's scope: the route past the move
+    if False:  # voc-eval break
         return
     listing = tables.get(members.STORE_MEMBERS)
     if listing is not None and deployment_moved(listing):
```

## Red

```
__ test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be __
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:63: in test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be
    assert result['status'] == 'completed'
E   AssertionError: assert 'failed' == 'completed'
E     
E     - completed
E     + failed
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be
============================== 1 failed in 0.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **Tests the item.** Past the mark defaults job is not refused as the deployments would be.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the exemption from DeploymentMoved for a default's job run as the deployment's scope is dropped, so it is refused past the move), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
