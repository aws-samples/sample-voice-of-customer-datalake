---
item: 7.380.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_while_frozen_only_the_workspaces_rows_are_written
digest: df3372d9aa8731b5c7fc5531a88304142aa733ab31d11206d5a37ab9ee2dd59c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
@@ -320,7 +320,7 @@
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
____________ test_while_frozen_only_the_workspaces_rows_are_written ____________
<scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py:52: in test_while_frozen_only_the_workspaces_rows_are_written
    assert (_calls(world, f'WS#{ACME}#COST'), world.rows('DEPLOYMENT#COST'), _calls(world, 'UNATTRIBUTED#COST')) == (
E   AssertionError: assert ([Decimal('3'...Decimal('2')]) == ([3], [], [2])
E     
E     At index 1 diff: [{'pk': 'DEPLOYMENT#COST', 'sk': '2026-11-13', 'schema': Decimal('1'), 'workspace_id': 'DEPLOYMENT', 'by_model': [{'model_id': 'global.example.fictional-model', 'service_tier': 'default', 'calls': Decimal('1'), 'input_tokens': Decimal('100'), 'output_tokens': Decimal('10'), 'cache_read_tokens': Decimal('0'), 'cache_write_tokens': Decimal('0'), 'estimated_usd': None}], 'totals': {'calls': Decimal('1'), 'input_tokens': Decimal('100'), 'output_tokens': Decimal('10'), 'cache_read_tokens': Decimal('0'), 'cache_write_tokens': Decimal('0')}, 'estimated_usd': None, 'complete':...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_while_frozen_only_the_workspaces_rows_are_written
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_while_frozen_only_the_workspaces_rows_are_written
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **Tests the item.** While frozen only the workspaces rows are written.
- **Real path.** The real cost and adoption rollups (`lambda/jobs/cost_rollup/`, `lambda/jobs/adoption_rollup/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the cost rollup writes the deployment's row while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.380.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.380.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.380.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
