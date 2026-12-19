---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_record_off_its_shape_with_the_operators_row_says_that_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_record_off_its_shape_with_the_operators_row_says_that_row
```



## Break

Readiness ignores the -c row.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1176,7 +1176,7 @@
     except RuntimeRefused as error:
         return Check('fable_price', 'warn', f'-c engineeringModelPrices is off its shape ({error}), so the runtime '
                      'cannot price runs by it.', 'Correct -c engineeringModelPrices and deploy again.', MODELS_DOCS)
-    set_here = model in json.loads(settings.model_prices) if settings.model_prices.strip() else False
+    set_here = False  # voc-eval break
     if read is None:
         # (the runtime reads its own copy of the record, ENGINEERING_MODEL_PRICE_READ, taken at its last deploy)
         counted = (f'at that row ({_price_said(given.of(model))})' if set_here
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:355: in test_a_record_off_its_shape_with_the_operators_row_says_that_row
E   assert False
E    +  where False = <built-in method endswith of str object at 0xe4787c8f3280>('; the runtime prices Fable 5.2 at that row (input 7, output 35, cache read 0, cache write 0 USD per million tokens).')
E    +    where <built-in method endswith of str object at 0xe4787c8f3280> = "The Fable 5.2 price record readiness reads is off its shape (ENGINEERING_MODEL_PRICE_READ names status, why, region, ...rom its own copy of the record, taken at its last deploy (at the release's default if that copy is off its shape too).".endswith
E    +      where "The Fable 5.2 price record readiness reads is off its shape (ENGINEERING_MODEL_PRICE_READ names status, why, region, ...rom its own copy of the record, taken at its last deploy (at the release's default if that copy is off its shape too)." = Check(id='fable_price', status='warn', detail="The Fable 5.2 price record readiness reads is off its shape (ENGINEERIN...e: report it in th
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_record_off_its_shape_with_the_operators_row_says_that_row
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
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A record off its shape with the operators row says that row.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (readiness ignores the -c row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
