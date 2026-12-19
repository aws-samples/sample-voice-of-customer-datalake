---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_row_set_after_a_lasting_shape_failure_still_asks_for_the_report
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_row_set_after_a_lasting_shape_failure_still_asks_for_the_report
```



## Break

The row's pass drops the report.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1082,7 +1082,7 @@
 def _report_said(read: PriceRead) -> str:
     """(7.617.00) ``PRICE_REPORT`` as a sentence to append, or nothing: for a failed read only (the callers'
     branches)."""
-    return f' {PRICE_REPORT}' if _asks_report(read) else ''
+    return ''  # voc-eval break
 
 
 #: (7.617.00) A denied call: a re-read clears one made while the role's policy propagates, not one denied for good.
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:193: in test_a_row_set_after_a_lasting_shape_failure_still_asks_for_the_report
E   AssertionError: assert '-c engineeri...the row with.' == '-c engineeri... read failed.'
E     
E     Skipping 324 identical leading characters in diff, use -v to show
E     - e row with. A lasting failure like this one means the Price List answered what this release cannot read, so one thing is asked: report it in the repository's issues (if one is already open for it, add to it) with VocProcessingStack's FablePriceRead output, which says why the read failed.
E     + e row with.
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_row_set_after_a_lasting_shape_failure_still_asks_for_the_report
========================= 1 failed, 1 warning in 0.32s =========================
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
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

## Reasons

- **Tests the item.** A row set after a lasting shape failure still asks for the report.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the row's pass drops the report), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's price-read follow-up, 12-19 21:24) at 243444ff4 with 7.617.00's tree.
