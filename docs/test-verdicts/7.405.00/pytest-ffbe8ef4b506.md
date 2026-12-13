---
item: 7.405.00
test: voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_the_row_is_written_before_the_freeze_is_read
digest: efec5a49390017467b39270f79cd412e7c6177c8c90c6ada2f39a2de1ad521ee
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -150,4 +150,5 @@
     # lands. Without ``AGGREGATES_TABLE`` the tick fails before it dispatches.
     aggregates = os.environ.get('AGGREGATES_TABLE', '')
     with recorded_run(_table(aggregates) if aggregates else None, 'briefing_dispatch', context, now):
-        return run_dispatch(now)
+        pass
+    return run_dispatch(now)
```

## Red

```
______________ test_the_row_is_written_before_the_freeze_is_read _______________
<scratch>/voc-datalake/lambda/briefing/test/test_dispatch_recorded.py:61: in test_the_row_is_written_before_the_freeze_is_read
    assert read.seen == [[(ROW, False)]]
E   AssertionError: assert [[('briefing_...ed-1', True)]] == [[('briefing_...d-1', False)]]
E     
E     At index 0 diff: [('briefing_dispatch#req-scheduled-1', True)] != [('briefing_dispatch#req-scheduled-1', False)]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_the_row_is_written_before_the_freeze_is_read
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_the_row_is_written_before_the_freeze_is_read
============================== 1 passed in 0.22s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.22s ===============================
```

## Reasons

- **Tests the item.** The row is written before the freeze is read.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the brief dispatch's tick records and ends its row before it reads the freeze and dispatches), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.405.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
