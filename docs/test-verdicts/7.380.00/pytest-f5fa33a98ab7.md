---
item: 7.380.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_while_frozen_only_the_workspaces_rows_are_written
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_while_frozen_only_the_workspaces_rows_are_written
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

The cost rollup writes the deployment's row while the freeze is set.

```diff
diff --git a/voc-datalake/lambda/jobs/cost_rollup/handler.py b/voc-datalake/lambda/jobs/cost_rollup/handler.py
--- a/voc-datalake/lambda/jobs/cost_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/cost_rollup/handler.py
@@ -319,7 +319,7 @@
     for scope, usage in workspaces:
         ws_table(scope, rollup.aggregates).put_item(
             _item(cost_partition(scope), scope.ws, day, priced(usage, rollup.price_list), rollup, rolled_up_at))
-    if (deployment or deleted) and not deployment_left:
+    if deployment or deleted:
         part = priced(deployment, rollup.price_list)
         if deleted:
             gone = priced(deleted, rollup.price_list)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py F   [100%]
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py:40: in test_while_frozen_only_the_workspaces_rows_are_written
E   AssertionError: assert ([Decimal('3'...Decimal('2')]) == ([3], [], [2])
E     
E     At index 1 diff: [{'pk': 'DEPLOYMENT#COST', 'sk': '2026-11-13', 'schema': Decimal('1'), 'workspace_id': 'DEPLOYMENT', 'by_model': [{'model_id': 'global.example.fictional-model', 'service_tier': 'default', 'calls': Decimal('1'), 'input_tokens': Decimal('100'), 'output_tokens': Decimal('10'), 'cache_read_tokens': Decimal('0'), 'cache_write_tokens': Decimal('0'), 'estimated_usd': None}], 'total
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_while_frozen_only_the_workspaces_rows_are_written
========================= 1 failed, 1 warning in 0.47s =========================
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

- **Tests the item.** While frozen only the workspaces rows are written.
- **Real path.** The real cost and adoption rollups (`lambda/jobs/cost_rollup/`, `lambda/jobs/adoption_rollup/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the cost rollup writes the deployment's row while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.380.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
