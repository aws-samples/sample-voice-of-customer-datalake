---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_an_unpriced_model_stays_unpriced
digest: ac6a44b291c09578cc02e955dd15924c794f15ab5f9a26a8afd88c975a8f0c8f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_an_unpriced_model_stays_unpriced
```



## Break

A read prices a model with no default.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -341,8 +341,7 @@
     prices = dict(DEFAULT_TOKEN_PRICES)
     found = _read_once(read)
     for model, parts in (found.prices if found is not None else {}).items():
-        if model in prices:
-            prices[model] = raised_by(prices[model], parts)
+        prices[model] = raised_by(prices.get(model, TokenPrice(Decimal(0), Decimal(0), Decimal(0), Decimal(0))), parts)  # voc-eval break
     if raw is None or raw.strip() == '':
         return TokenPrices(prices)
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:49: in test_an_unpriced_model_stays_unpriced
E   AssertionError: assert 'global.anthropic.claude-sonnet-5' not in {'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cache_read=Decimal('0....enPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00')), ...}
E    +  where {'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cache_read=Decimal('0....enPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00')), ...} = TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac...ude-sonnet-5': TokenPr
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_an_unpriced_model_stays_unpriced
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `caps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** An unpriced model stays unpriced.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a read prices a model with no default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
