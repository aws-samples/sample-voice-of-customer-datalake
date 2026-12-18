---
item: 7.509.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
digest: 811f4017fe218246d3afbb82aedd1cbc5b0ef71cc02efae12bfe350c10d40187
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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

engineering_job loses its AS_DEPLOYMENT_OF clause: a run carried as the deployment's scope that still names another workspace is judged by that workspace and gets no engineering work. (Refitted at train 59, on bfc3132ef, where the code under the old break moved: engineering_job loses its AS_DEPLOYMENT_OF clause, so a run carried as the deployment's scope that still names another workspace is judged by that workspace (walks_engineering_runs) and gets no engineering work.)

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -228,1 +228,1 @@
-    if not named or run.get(AS_DEPLOYMENT_OF):
+    if not named:  # voc-eval2 break
```

## Red

```
_ TestDefaultsOwnErasure.test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:639: in test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
    assert engineering_lineage.has_work(run)
E   AssertionError: assert False
E    +  where False = <function has_work at 0xf477d9698eb0>({'mode': 'erase', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'as_deployment_of': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +    where <function has_work at 0xf477d9698eb0> = engineering_lineage.has_work
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **Tests the item.** A run carried as the deployments scope has work whatever workspace it still names.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineering_job loses its AS_DEPLOYMENT_OF clause: a run carried as the deployment's scope that still names another workspace is judged by that workspace and gets no engineering work), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.509.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.509.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.509.00, taken for voc-eval/248 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval2/1 at bfc3132ef as 7.509.00, taken for voc-eval/248 (voc-lead's 01:23 (12-14), which gave voc-eval2 the moved verdicts in the files 7.593.00 touches): a later carry or train 59's 7.593.00 edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
