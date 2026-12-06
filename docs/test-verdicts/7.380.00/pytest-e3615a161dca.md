---
item: 7.380.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_a_freeze_that_cannot_be_read_leaves_the_deployments_writes_the_workspaces_then_fails[throttled]
digest: 9daa63c136c3b8cd65025f98cdf16edd8a4385f7ec66b4123c35865edf27da0a
verdict: ACCEPT
evaluator: voc-eval/241
author: voc-mp-d/author
sha: c59e10e5c
tree: d00f9abe59a032774df1eddacfbb27f478d0f89d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_a_freeze_that_cannot_be_read_leaves_the_deployments_writes_the_workspaces_then_fails[throttled]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

An unread freeze does not fail the cost run.

```diff
diff --git a/voc-datalake/lambda/jobs/cost_rollup/handler.py b/voc-datalake/lambda/jobs/cost_rollup/handler.py
--- a/voc-datalake/lambda/jobs/cost_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/cost_rollup/handler.py
@@ -371,7 +371,7 @@
                 failed[day.isoformat()] = str(error)
             except (ClientError, BotoCoreError) as error:
                 failed[day.isoformat()] = f'AWS refused a call ({aws_error_code(error)})'
-        if unread is not None:
+        if False:
             failed['freeze'] = f"the migration's freeze could not be read ({aws_error_code(unread)})"
     finally:
         logger.info('cost_rollup', extra=outcome)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py F   [100%]
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py:59: in test_a_freeze_that_cannot_be_read_leaves_the_deployments_writes_the_workspaces_then_fails
E   Failed: DID NOT RAISE RollupIncomplete
FAILED voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_a_freeze_that_cannot_be_read_leaves_the_deployments_writes_the_workspaces_then_fails[throttled]
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py .   [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py .   [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py .   [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A freeze that cannot be read leaves the deployments writes the workspaces then fails.
- **Real path.** The real cost and adoption rollups (`lambda/jobs/cost_rollup/`, `lambda/jobs/adoption_rollup/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an unread freeze does not fail the cost run), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.380.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
