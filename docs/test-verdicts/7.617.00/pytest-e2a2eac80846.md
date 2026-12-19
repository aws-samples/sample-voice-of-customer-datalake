---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_row_set_after_a_lasting_no_rows_or_partition_failure_asks_for_no_report[no-rows]
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_row_set_after_a_lasting_no_rows_or_partition_failure_asks_for_no_report[no-rows]'
```



## Break

A lasting no-rows failure asks for a report.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1076,7 +1076,7 @@
     """(7.617.00) Whether a failed read (each caller's precondition) asks the operator to report it
     (``PRICE_REPORT``): a lasting failure but no rows in the region and a partition the read does not know (voc-lead,
     ruling 3), wherever that failure is said."""
-    return read.lasting and not read.why.startswith(PRICE_NO_ROWS_WHY) and not read.why.endswith(PRICE_PARTITION_WHY)
+    return read.lasting and not read.why.endswith(PRICE_PARTITION_WHY)  # voc-eval break
 
 
 def _report_said(read: PriceRead) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:205: in test_a_row_set_after_a_lasting_no_rows_or_partition_failure_asks_for_no_report
E   assert ('pass', '-c ...read failed.') == ('pass', '-c ...he row with.')
E     
E     At index 1 diff: "-c engineeringModelPrices sets Fable 5.2's price here: the runtime prices it at that (input 9, output 45, cache read 0, cache write 0 USD per million tokens), not at the Price List's. The last Price List read failed (no Price List rows for Claude Fable 5.2 in us-west-2); no good read is kept to compare the row with. A lasting failure like this one means the Price List answe
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_row_set_after_a_lasting_no_rows_or_partition_failure_asks_for_no_report[no-rows]
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A row set after a lasting no rows or partition failure asks for no report.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a lasting no-rows failure asks for a report), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's price-read follow-up, 12-19 21:24) at 243444ff4 with 7.617.00's tree.
