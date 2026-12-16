---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) With no mark at all, a workspace's job is still run as the deployment's scope, so default's job before the mark reaches the deployment's rows.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 54594d549..4a412a694 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -500,7 +500,7 @@
             raise FaultyGuard('the slug guard names no workspace while the cut-over mark names this one')
         as_deployment = False
     else:
-        as_deployment = guard == scope.ws and marks_the_default(workspaces, scope.ws)
+        as_deployment = guard == scope.ws and (marks_the_default(workspaces, scope.ws) or __import__('shared.migration_mark', fromlist=['_']).marked_workspace(workspaces) is None)  # voc-eval3 break
     if carried and not as_deployment:
         raise ValueError('The run was carried as the deployment of a workspace no mark names')
     if as_deployment and not carried and run['generation'] > 0:
```

## Red

```
_____________ test_before_the_mark_defaults_job_walks_default_only _____________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:73: in test_before_the_mark_defaults_job_walks_default_only
    assert (_left(aws), _left(aws, default)) == ({'deployments'}, {'john'})   # the deployment's untouched
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert (set(), {'john'}) == ({'deployments'}, {'john'})
E     
E     At index 0 diff: set() != {'deployments'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_before_the_mark_defaults_job_walks_default_only
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.22s ===============================
```

## Reasons

- **Tests the item.** Before the mark defaults job walks default only.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (with no mark at all, a workspace's job is still run as the deployment's scope, so default's job before the mark reaches the deployment's rows), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
