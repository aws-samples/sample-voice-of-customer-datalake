---
item: 7.405.00
test: voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_the_row_is_written_before_the_freeze_is_read
digest: 82de0c93cec0457d9a8a6edb52ea279ed6fcc80bd968e66a25a5d1ff56fb2ed1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_the_row_is_written_before_the_freeze_is_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

The brief dispatch's tick records and ends its row before it reads the freeze and dispatches.

```diff
diff --git a/voc-datalake/lambda/briefing/handler.py b/voc-datalake/lambda/briefing/handler.py
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -146,4 +146,5 @@
     # lands. Without ``AGGREGATES_TABLE`` the tick fails before it dispatches.
     aggregates = os.environ.get('AGGREGATES_TABLE', '')
     with recorded_run(_table(aggregates) if aggregates else None, 'briefing_dispatch', context, now):
-        return run_dispatch(now)
+        pass
+    return run_dispatch(now)
```

## Red

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py F            [100%]
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py:61: in test_the_row_is_written_before_the_freeze_is_read
E   AssertionError: assert [[('briefing_...ed-1', True)]] == [[('briefing_...d-1', False)]]
E     
E     At index 0 diff: [('briefing_dispatch#req-scheduled-1', True)] != [('briefing_dispatch#req-scheduled-1', False)]
E     Use -v to get more diff
FAILED voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_the_row_is_written_before_the_freeze_is_read
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py .            [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py .            [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py .            [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The row is written before the freeze is read.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the brief dispatch's tick records and ends its row before it reads the freeze and dispatches), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
