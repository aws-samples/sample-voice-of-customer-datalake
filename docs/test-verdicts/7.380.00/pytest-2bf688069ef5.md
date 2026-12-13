---
item: 7.380.00
test: voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_only_the_workspaces_are_rolled_up_and_the_agents_are_not_read
digest: 4f50f275b2d28faf05462892a1424bb2252c3405573d1fbfe12d786d8060ff70
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The cost and adoption rollups leave the deployment's rows while the migration's freeze is set (3h-M3s-6, "The scheduled jobs" in quiescence); each workspace's are still written.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_only_the_workspaces_are_rolled_up_and_the_agents_are_not_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

While frozen the deployment's scope is rolled up again, without its agents' runs, so its last figures change. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the line is the same; the context above it (deployment_branch_closed and the branch_closed_because log) changed.)

```diff
--- a/voc-datalake/lambda/jobs/adoption_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/adoption_rollup/handler.py
@@ -261,1 +261,1 @@
-    scopes = workspaces if left else [None, *workspaces]
+    scopes = [None, *workspaces]  # voc-eval2 break
```

## Red

```
_ test_while_frozen_only_the_workspaces_are_rolled_up_and_the_agents_are_not_read _
<scratch>/voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py:33: in test_while_frozen_only_the_workspaces_are_rolled_up_and_the_agents_are_not_read
    assert handle_event({}, _rollup(tables)) == {'scopes': 2, 'written': 2, 'partial': 0, 'kept': 0}
E   AssertionError: assert {'scopes': 3,... 0, 'kept': 0} == {'scopes': 2,... 0, 'kept': 0}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'written': 3} != {'written': 2}
E     {'scopes': 3} != {'scopes': 2}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_only_the_workspaces_are_rolled_up_and_the_agents_are_not_read
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_only_the_workspaces_are_rolled_up_and_the_agents_are_not_read
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **Tests the item.** While frozen only the workspaces are rolled up and the agents are not read.
- **Real path.** The real cost and adoption rollups (`lambda/jobs/cost_rollup/`, `lambda/jobs/adoption_rollup/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (while frozen the deployment's scope is rolled up again, without its agents' runs, so its last figures change), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.380.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.380.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.380.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
