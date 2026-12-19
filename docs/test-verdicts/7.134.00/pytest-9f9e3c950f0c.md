---
item: 7.134.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py::test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
digest: 26d1ad50f4360dfadd1dac8bf6ad3a63fb53a1c95219f5bf1a081444315129fe
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix: the daily cost rollup no longer fails a day because a log group was created after that day. Insights refuses a
query whose end is before a named group's creation, and the rollup named every Lambda group, so the day before a new
Lambda's first log line was never written. Each day's query now leaves out the groups created after its end
(`groups_of_day`), and the run's outcome counts them per day (`groups_left_out`).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py::test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the
author's staged tree 7f1fd725 (on b702d5c02, the merge of 73c55ea39; its working tree equals its index), on Python
3.15.2. Recorded at 73c55ea39 as the author asked. The author's tree was not edited.

An earlier version of this test, judged on tree fba09917, failed on the same break with the product's
`RollupIncomplete` raised from the `handle_event` call, before any assertion. That judgement was not recorded: the
author wrapped the call so the failure is the test's own check (below), and this is the version judged.

## Break

`groups_of_day` keeps every group again, whatever its creation time, as before this fix. (Refitted at train 47's (A), 688a5a0a4: A day with a log group created after its end is counted as left out but never rolled up: the day is not written (the bug's outcome, with no refused query and no RollupIncomplete).)

```diff
--- a/voc-datalake/lambda/jobs/cost_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/cost_rollup/handler.py
@@ -373,2 +373,3 @@
-            if skipped := len(groups) - len(groups_of_day(groups, (_epoch(day) + SECONDS_PER_DAY) * 1000)):
-                left_out[day.isoformat()] = skipped
+            if skipped := len(groups) - len(groups_of_day(groups, (_epoch(day) + SECONDS_PER_DAY) * 1000)):
+                left_out[day.isoformat()] = skipped
+                continue
```

## Red

```
_ test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written _
<scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py:170: in test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
    assert sorted(outcome['written']) == [BEFORE, YESTERDAY]
E   AssertionError: assert [] == ['2026-11-12', '2026-11-13']
E     
E     Right contains 2 more items, first extra item: '2026-11-12'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py::test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
============================== 1 failed in 1.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py::test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

## Reasons

- **Tests the item.** The deployment's own case: about 70 Lambda groups, one created at 00:05 on the run's day, after
  the end of both days the scheduled run reads. The test asserts that both days are written, none failed, and the run
  counts the one group left out of each day's query (`groups_left_out == {BEFORE: 1, YESTERDAY: 1}`). With the bug,
  the run cannot write either day, and the test says so at its own line.
- **Real path.** The rollup's `handle_event` runs with its store and a fake Insights client (the AWS edge) that
  refuses, as Insights does, a query naming a group created after its end, and records every start asked for.
- **Not a tautology.** The days, counts and creation times are literals of the test.
- **Fails on the break.** Line 167, the test's `pytest.fail` with the run's own "days not written" message.
- **Stable.** Green 3/3 (and its file with the discovery's, 83 passed, before the break); the times are fixed in the
  test, no wall clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Renumbered.** The item was renumbered 7.129.00 to 7.132.00 (tree 78f5a61b): this test's digest and every product file of the break are byte-identical to the tree judged (7f1fd725).
- **Re-recorded.** Recorded under 7.132.00 by voc-eval/24.
- **Re-recorded** by voc-eval/241 on voc-lead's train 12 (at c59e10e5c) as 7.134.00: M3s-6 edited this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.134.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
