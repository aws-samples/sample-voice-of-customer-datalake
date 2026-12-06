---
item: 7.134.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py::test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
digest: 1305be8f93ee1c78f231a0fe85d7e75562dd8663aeaa974179bef39ec7dfb0ce
verdict: ACCEPT
evaluator: voc-eval/241
author: voc-mp-c/author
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

`groups_of_day` keeps every group again, whatever its creation time, as before this fix.

```diff
diff --git a/voc-datalake/lambda/jobs/cost_rollup/handler.py b/voc-datalake/lambda/jobs/cost_rollup/handler.py
--- a/voc-datalake/lambda/jobs/cost_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/cost_rollup/handler.py
@@ -172,7 +172,7 @@
     time is kept). Insights refuses a query whose end is before a named group's creation; a group created at the end or
     later holds no line of the window but one logged in the moments before the group existed (the stacks create every
     group at deploy, before its function runs)."""
-    return [group.name for group in groups if group.created_ms is None or group.created_ms < end_ms]
+    return [group.name for group in groups]
 
 
 # ── Reading a day ─────────────────────────────────────────────────────────────────────────────────────────────
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py F          [100%]
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py:164: in test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
voc-datalake/lambda/jobs/cost_rollup/handler.py:379: in handle_event
E   jobs.cost_rollup.handler.RollupIncomplete: days not written: 2026-11-12, 2026-11-13
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py:167: in test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
E   Failed: a day was not written: days not written: 2026-11-12, 2026-11-13
FAILED voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py::test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
