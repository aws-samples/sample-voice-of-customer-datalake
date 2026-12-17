---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_a_window_that_takes_the_lock_after_waiting_is_a_live_run_again
digest: a255e9ba6fb6af062766d521cd7fe82965b083b22914d61f99d353ba9f56dea2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 3be05141f
tree: 18f39ddace977cf0a5db1600c734ace68f01ac34
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_a_window_that_takes_the_lock_after_waiting_is_a_live_run_again
```



## Break

The take's end never clears the mark (done() does nothing).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1533,7 +1533,7 @@
         time.sleep(seconds)
 
     def done(self) -> None:
-        if self.row is not None and self.marked:
+        if False:  # voc-eval break
             self.row.not_waiting()
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py:237: in test_a_window_that_takes_the_lock_after_waiting_is_a_live_run_again
E   AssertionError: assert [{}] == [{'retention_window': 1}]
E     
E     At index 0 diff: {} != {'retention_window': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_a_window_that_takes_the_lock_after_waiting_is_a_live_run_again
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** A window that takes the lock after waiting is a live run again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the take's end never clears the mark (done() does nothing)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 111ed8779 and 8f1c4cb8d at 3be05141f. The break is the one this test was pre-judged on (GO).
