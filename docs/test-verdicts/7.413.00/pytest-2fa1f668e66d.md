---
item: 7.413.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_the_row_is_live_when_the_window_takes_the_migration_lock
digest: 944dee472579cc7650326643627ef25a5fda4bf1592004a8af55534f2947aab1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M1 item 6 (scheduled_job_runs), the retention window and the Radar scan, on 7.405.00's run rows (lambda/shared/scheduled_runs.py).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_the_row_is_live_when_the_window_takes_the_migration_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The window's invocation runs after its run row is ended, so it works unseen.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1413,7 +1413,7 @@
                                                   str(context.aws_request_id), now=now, ends_by=now + RUN_DEADLINE))
         except _AWS_ERRORS as error:
             return _not_recorded(tables, event, mode, error)
-        return _invocation(tables, event, context, mode)
+    return _invocation(tables, event, context, mode)
 
 
 def _not_recorded(tables: dict[str, Any], event: dict[str, Any], mode: str, error: Exception) -> dict:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py:87: in test_the_row_is_live_when_the_window_takes_the_migration_lock
E   assert False
E    +  where False = all(<generator object test_the_row_is_live_when_the_window_takes_the_migration_lock.<locals>.<genexpr> at 0xfd65ccfa0820>)
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_the_row_is_live_when_the_window_takes_the_migration_lock
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The row is live when the window takes the migration lock.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the window's invocation runs after its run row is ended, so it works unseen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.413.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
