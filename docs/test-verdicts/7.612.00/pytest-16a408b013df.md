---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_m1s_quiet_check_is_ready_while_a_window_waits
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_m1s_quiet_check_is_ready_while_a_window_waits
```



## Break

A window's sleep never marks its row waiting.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1528,8 +1528,7 @@
 
     def sleep(self, seconds: float) -> None:
         if self.row is not None and not self.marked:
-            self.row.waiting(datetime.now(UTC))
-            self.marked = True
+            self.marked = True  # voc-eval break
         time.sleep(seconds)
 
     def done(self) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py:220: in test_m1s_quiet_check_is_ready_while_a_window_waits
E   assert (True, {1}) == (True, {0})
E     
E     At index 1 diff: {1} != {0}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py::test_m1s_quiet_check_is_ready_while_a_window_waits
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_recorded.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

## Reasons

- **Tests the item.** M1s quiet check is ready while a window waits.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a window's sleep never marks its row waiting), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 111ed8779 and 8f1c4cb8d at 3be05141f. The break is the one this test was pre-judged on (GO).
