---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_record_too_deep_to_parse_is_off_its_shape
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_record_too_deep_to_parse_is_off_its_shape
```



## Break

`and` made `or` (line 1133).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1169,7 +1169,7 @@
         read, off = price_read(record), None
     except ValueError as error:
         read, off = None, error
-    if read is None and off is None:
+    if read is None or off is None:
         return Check('fable_price', 'pass', NO_FABLE_PRICE, '', MODELS_DOCS)
     try:
         given = model_prices(settings.model_prices)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:388: in test_a_record_too_deep_to_parse_is_off_its_shape
E   AssertionError: assert 'pass' == 'warn'
E     
E     - warn
E     + pass
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_record_too_deep_to_parse_is_off_its_shape
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **Tests the item.** A record too deep to parse is off its shape.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`and` made `or` (line 1133)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
