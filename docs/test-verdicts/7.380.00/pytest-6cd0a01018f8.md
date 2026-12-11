---
item: 7.380.00
test: voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_the_deployments_last_figures_stay
digest: 7d139cf3ca158791368642d047771e2c443a7a3e82005461bb92434354422d48
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_the_deployments_last_figures_stay
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

While frozen the deployment's scope is rolled up again, without its agents' runs, so its last figures change.

```diff
diff --git a/voc-datalake/lambda/jobs/adoption_rollup/handler.py b/voc-datalake/lambda/jobs/adoption_rollup/handler.py
--- a/voc-datalake/lambda/jobs/adoption_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/adoption_rollup/handler.py
@@ -253,7 +253,7 @@
             logger.info("The deployment's adoption figures are left: the migration's freeze is set")
             metrics.add_metric(name='AdoptionRollupDeploymentFrozen', unit='Count', value=1)
     workspaces: list[WorkspaceScope | None] = [*_active_workspaces(rollup.workspaces)]
-    scopes = workspaces if left else [None, *workspaces]
+    scopes = [None, *workspaces]
     # The autonomous agents are the deployment's: their runs are read only for its scope.
     agent_starts = [] if left else _agent_run_starts(rollup.agents)
     written = partial = kept = 0
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py F [100%]
voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py:42: in test_while_frozen_the_deployments_last_figures_stay
E   AssertionError: assert {'pk': 'ADOPT...3+00:00', ...} == {'pk': 'ADOPT...5+00:00', ...}
E     
E     Omitting 9 identical items, use -vv to show
E     Differing items:
E     {'months': {'2024-12': {}, '2025-01': {}, '2025-02': {}, '2025-03': {}, ...}} != {'months': {'2024-12': {}, '2025-01': {}, '2025-02': {}, '2025-03': {}, ...}}
E     {'rolled_up_at': '2026-12-11T12:00:00.507393+00:00'} != {'rolled_up_at': '2026-12-11T12:00:00.418485+00:00'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_while_frozen_the_deployments_last_figures_stay
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While frozen the deployments last figures stay.
- **Real path.** The real cost and adoption rollups (`lambda/jobs/cost_rollup/`, `lambda/jobs/adoption_rollup/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (while frozen the deployment's scope is rolled up again, without its agents' runs, so its last figures change), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.380.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.380.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
