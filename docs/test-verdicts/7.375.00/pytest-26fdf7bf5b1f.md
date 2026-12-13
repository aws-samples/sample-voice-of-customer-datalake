---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_handler_reads_the_freeze_from_its_workspaces_table
digest: ffe63a005010d6eda8a8afead4839b7ffaaca3523c650dd82b29e32b658a899d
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

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_handler_reads_the_freeze_from_its_workspaces_table
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The handler hands the sweep the freeze read the wrong way round, so a set freeze sweeps the deployment's memories.

```diff
diff --git a/voc-datalake/lambda/memory/retention/handler.py b/voc-datalake/lambda/memory/retention/handler.py
--- a/voc-datalake/lambda/memory/retention/handler.py
+++ b/voc-datalake/lambda/memory/retention/handler.py
@@ -173,7 +173,7 @@
     # ``AGGREGATES_TABLE`` the sweep fails before it reads a memory.
     with recorded_run(_table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None, 'memory_retention', context, now):
         result = sweep(table, now, context.get_remaining_time_in_millis, workspaces=workspaces,
-                       frozen=lambda: _deployment_frozen(workspaces_name))
+                       frozen=lambda: not _deployment_frozen(workspaces_name))
     total = result['expired'] + result['decayed']
     if total:
         metrics.add_metric(name='MemoriesArchived', unit=MetricUnit.Count, value=total)
```

## Red

```
_________ test_the_handler_reads_the_freeze_from_its_workspaces_table __________
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:236: in test_the_handler_reads_the_freeze_from_its_workspaces_table
    assert retention.lambda_handler({}, worker_context)['expired'] == 1
E   assert 2 == 1
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_handler_reads_the_freeze_from_its_workspaces_table
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_handler_reads_the_freeze_from_its_workspaces_table
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** The handler reads the freeze from its workspaces table.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the handler hands the sweep the freeze read the wrong way round, so a set freeze sweeps the deployment's memories), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.375.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.375.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
