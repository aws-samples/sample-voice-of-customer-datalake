---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_that_stops_waiting_is_counted_again
digest: 5009550bf4527d979cf81c22e467f0243500a331eda77047dc3ded330e8377c5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_that_stops_waiting_is_counted_again
```



## Break

Not_waiting writes the row with the mark still on it.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -84,7 +84,7 @@
 
     def not_waiting(self) -> None:
         """Clear the mark (counted again)."""
-        self._put(self.item)
+        self._put({**self.item, WAITING: 'x'})  # voc-eval break
 
     def _put(self, item: Mapping[str, Any]) -> None:
         try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:297: in test_a_run_that_stops_waiting_is_counted_again
E   AssertionError: assert {} == {'memory_scanner': 1}
E     
E     Right contains 1 more item:
E     {'memory_scanner': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_that_stops_waiting_is_counted_again
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A run that stops waiting is counted again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (not_waiting writes the row with the mark still on it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 111ed8779 and 8f1c4cb8d at 3be05141f. The break is the one this test was pre-judged on (GO).
