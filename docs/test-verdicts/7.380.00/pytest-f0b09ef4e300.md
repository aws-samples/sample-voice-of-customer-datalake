---
item: 7.380.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
digest: 4e1ab25ab0dba06fdd56a99f341d9da2777d12ac8243230894a08102423d44cf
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

The cost rollup's wiring reads the freeze from voc-aggregates, not voc-workspaces.

```diff
diff --git a/voc-datalake/lambda/jobs/cost_rollup/handler.py b/voc-datalake/lambda/jobs/cost_rollup/handler.py
--- a/voc-datalake/lambda/jobs/cost_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/cost_rollup/handler.py
@@ -395,7 +395,7 @@
     workspaces = resource.Table(WORKSPACES_TABLE)
     return Rollup(logs=_logs_client(), aggregates=resource.Table(AGGREGATES_TABLE),
                   is_active=WorkspaceStatusCheck(workspaces), now=lambda: datetime.now(UTC),
-                  frozen=lambda: deployment_frozen(workspaces), remaining=remaining)
+                  frozen=lambda: deployment_frozen(resource.Table(AGGREGATES_TABLE)), remaining=remaining)
 
 
 # Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py F   [100%]
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py:78: in test_the_handler_reads_the_freeze_from_voc_workspaces
E   AssertionError: assert False is True
E    +  where False = <function _rollup.<locals>.<lambda> at 0xf5bb4225c0f0>()
E    +    where <function _rollup.<locals>.<lambda> at 0xf5bb4225c0f0> = Rollup(logs=<MagicMock name='_logs_client()' id='270184618714048'>, aggregates=dynamodb.Table(name='test-aggregates'),...=240.0, remaining=<function test_the_handler_reads_the_freeze_from_voc_workspaces.<locals>.<lambda> at 0xf5bb42204670>).frozen
FAILED voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py .   [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py .   [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py .   [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The handler reads the freeze from voc workspaces.
- **Real path.** The real cost and adoption rollups (`lambda/jobs/cost_rollup/`, `lambda/jobs/adoption_rollup/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the cost rollup's wiring reads the freeze from voc-aggregates, not voc-workspaces), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.380.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.380.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
