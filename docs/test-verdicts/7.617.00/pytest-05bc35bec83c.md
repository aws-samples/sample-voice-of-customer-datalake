---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_settings_take_the_record_its_parameter_and_the_operators_prices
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_settings_take_the_record_its_parameter_and_the_operators_prices
```



## Break

'ENGINEERING_MODEL_PRICE_READ' made 'voc-eval' (line 250).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -247,7 +247,7 @@
 
 #: (7.617.00) What the deploy's Price List read found (lib/stacks/engineering-fable-price.ts, its resource's
 #: ``record``): the runtime's environment, and the record the Agents API's readiness reads (by its parameter's name).
-MODEL_PRICE_READ_ENV: Final = 'ENGINEERING_MODEL_PRICE_READ'
+MODEL_PRICE_READ_ENV: Final = 'voc-eval'
 #: The record's status when this run read the price, and the one other status it has (the read failed, its last
 #: good prices kept): custom_resources/fable_price's READ and FAILED.
 PRICE_READ_OK: Final = 'read'
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:400: in test_the_settings_take_the_record_its_parameter_and_the_operators_prices
E   assert ('', '/voc/en...e-read', '{}') == ('{"status": ...e-read', '{}')
E     
E     At index 0 diff: '' != '{"status": "read", "why": "", "lasting": false, "region": "us-west-2", "published": "2026-12-18T21:30:14Z", "prices": {"global.anthropic.claude-fable-5-2": {"input": "8", "output": "40", "cacheRead": "0.2", "cacheWrite": "10"}}}'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_settings_take_the_record_its_parameter_and_the_operators_prices
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `caps.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** The settings take the record its parameter and the operators prices.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('ENGINEERING_MODEL_PRICE_READ' made 'voc-eval' (line 250)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
