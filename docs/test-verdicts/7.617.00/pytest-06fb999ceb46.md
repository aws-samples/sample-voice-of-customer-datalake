---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_dearest_rises_with_a_raised_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_dearest_rises_with_a_raised_read
```



## Break

The runtime ignores the deploy's read.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -339,7 +339,7 @@
     (the operator's price wins). A read off its shape is left out with a warning, never refused: a price read never
     stops a run."""
     prices = dict(DEFAULT_TOKEN_PRICES)
-    found = _read_once(read)
+    found = None  # voc-eval break
     for model, parts in (found.prices if found is not None else {}).items():
         if model in prices:
             prices[model] = raised_by(prices[model], parts)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:105: in test_dearest_rises_with_a_raised_read
E   assert Decimal('40.00') == Decimal('45')
E    +  where Decimal('40.00') = TokenPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00')).output
E    +    where TokenPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00')) = of('a-model-nobody-prices')
E    +      where of = TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac... TokenPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00'))}).of
E    +        where TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac... TokenPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00'))}) = model_prices(None, '{"status": "read", "why": "", "region": "us-west-2", "published": "2026-12-18T21:30:14Z", "prices": {"global.anthropi
E    +          where '{"status": "read", "why": "", "region": "us-west-2", "published": "2026-12-18T21:30:14Z", "prices": {"global.anthropic.claude-fable-5-2": {"input": "9", "output": "45"}}}' = _read()
E    +  and   Decimal('45') = Decimal('45')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_dearest_rises_with_a_raised_read
========================= 1 failed, 1 warning in 0.17s =========================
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
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** Dearest rises with a raised read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the runtime ignores the deploy's read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
