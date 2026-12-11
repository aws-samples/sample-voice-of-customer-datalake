---
item: 7.405.00
test: voc-datalake/lambda/jobs/test/test_rollups_recorded.py::test_an_adoption_rollup_is_recorded_live_while_it_rolls_up_and_ended_after
digest: b5ea3199cb9793f741048926f405354023f0beba12abeb5aa36b00f87642d493
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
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

3h-M1 item 6, part 1: six scheduled jobs record their runs, so the migration can see one already under way when its freeze lands.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/test/test_rollups_recorded.py::test_an_adoption_rollup_is_recorded_live_while_it_rolls_up_and_ended_after
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

The adoption rollup records and ends its row before it rolls up.

```diff
diff --git a/voc-datalake/lambda/jobs/adoption_rollup/handler.py b/voc-datalake/lambda/jobs/adoption_rollup/handler.py
--- a/voc-datalake/lambda/jobs/adoption_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/adoption_rollup/handler.py
@@ -298,4 +298,5 @@
     # The run is recorded in voc-aggregates before ``handle_event`` reads the freeze, and ended after it, whatever
     # happened (shared/scheduled_runs.py): so the migration sees a rollup already under way when its freeze lands.
     with recorded_run(rollup.aggregates, 'adoption_rollup', context, datetime.now(UTC)):
-        return handle_event(event or {}, rollup)
+        pass
+    return handle_event(event or {}, rollup)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/test/test_rollups_recorded.py F                 [100%]
voc-datalake/lambda/jobs/test/test_rollups_recorded.py:78: in test_an_adoption_rollup_is_recorded_live_while_it_rolls_up_and_ended_after
E   AssertionError: assert ([[('adoption...ed-1', True)]) == ([[('adoption...ed-1', True)])
E     
E     At index 0 diff: [[('adoption_rollup#req-scheduled-1', True)]] != [[('adoption_rollup#req-scheduled-1', False)]]
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/test/test_rollups_recorded.py::test_an_adoption_rollup_is_recorded_live_while_it_rolls_up_and_ended_after
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/test/test_rollups_recorded.py .                 [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/test/test_rollups_recorded.py .                 [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/test/test_rollups_recorded.py .                 [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An adoption rollup is recorded live while it rolls up and ended after.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the adoption rollup records and ends its row before it rolls up), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
