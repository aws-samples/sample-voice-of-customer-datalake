---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_the_override_row_beats_a_higher_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_the_override_row_beats_a_higher_read
```



## Break

The read raises a price after the operator's row.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -359,7 +359,7 @@
                                  'cacheRead and cacheWrite')
         prices[model] = TokenPrice(*(_price_part(model, part, parts[part]) if part in parts else Decimal(0)
                                      for part in TOKEN_PRICE_PARTS))
-    return TokenPrices(prices)
+    return TokenPrices({m: raised_by(p, found.prices.get(m, {})) if found is not None else p for m, p in prices.items()})  # voc-eval break
 
 
 #: (7.58.00) What one Kiro credit costs by default, in USD: Kiro's price for a credit past a plan's own (its add-on
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:57: in test_the_override_row_beats_a_higher_read
E   AssertionError: assert TokenPrice(in...=Decimal('0')) == TokenPrice(in...=Decimal('0'))
E     
E     Omitting 2 identical items, use -vv to show
E     Differing attributes:
E     ['input', 'output']
E     
E     Drill down into differing attribute input:
E       input: Decimal('9') != Decimal('7')...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_the_override_row_beats_a_higher_read
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `caps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** The override row beats a higher read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the read raises a price after the operator's row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
