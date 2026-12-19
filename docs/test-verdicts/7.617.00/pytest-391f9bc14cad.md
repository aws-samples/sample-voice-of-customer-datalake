---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_lasting_failure_of_a_partition_asks_for_no_report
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_lasting_failure_of_a_partition_asks_for_no_report
```



## Break

A lasting failure of a partition asks for a report.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1076,7 +1076,7 @@
     """(7.617.00) Whether a failed read (each caller's precondition) asks the operator to report it
     (``PRICE_REPORT``): a lasting failure but no rows in the region and a partition the read does not know (voc-lead,
     ruling 3), wherever that failure is said."""
-    return read.lasting and not read.why.startswith(PRICE_NO_ROWS_WHY) and not read.why.endswith(PRICE_PARTITION_WHY)
+    return read.lasting and not read.why.startswith(PRICE_NO_ROWS_WHY)  # voc-eval break
 
 
 def _report_said(read: PriceRead) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:212: in test_a_lasting_failure_of_a_partition_asks_for_no_report
E   AssertionError: assert 'Nothing is r...e read works.' == 'Nothing is r...e read works.'
E     
E     - Nothing is refused for it. Nothing has to be done: a new read gives the same answer until the Price List or this release changes, and each new release reads it again. Meanwhile the runtime keeps that price; where this region lists a price (Amazon Bedrock's pricing page shows it: the global cross-region standard price, not the in-region one), it may be above it, so to count the region's lis
E     + Nothing is refused for it. A lasting failure like this one m...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_lasting_failure_of_a_partition_asks_for_no_report
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** A lasting failure of a partition asks for no report.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a lasting failure of a partition asks for a report), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's price-read follow-up, 12-19 21:24) at 243444ff4 with 7.617.00's tree.
