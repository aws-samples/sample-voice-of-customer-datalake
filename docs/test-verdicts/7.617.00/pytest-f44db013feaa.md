---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_twelve_digits_and_the_cap_itself_are_read
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_twelve_digits_and_the_cap_itself_are_read
```



## Break

`<=` made `<` (line 272).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -269,7 +269,7 @@
     if not isinstance(raw, str) or not FIGURE.match(raw):
         raise ReadFailed(f'{what} is priced at {_quoted(raw)}, not a number')
     price = Decimal(raw)
-    if not Decimal(0) < price <= MAX_USD_PER_MILLION_TOKENS or _places(price) > PRICE_DIGITS:
+    if not Decimal(0) < price < MAX_USD_PER_MILLION_TOKENS or _places(price) > PRICE_DIGITS:
         raise ReadFailed(f'{what} is priced at {_quoted(raw)}, not 0 to {MAX_USD_PER_MILLION_TOKENS} with at most '
                          f'{PRICE_DIGITS} digits after the point')
     return price
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:332: in test_twelve_digits_and_the_cap_itself_are_read
E   assert "USW2-MP:USW2_output_tokens_global_standard-Units is priced at '1000', not 0 to 1000 with at most 12 digits after the point" == {'input': '8.000000000001', 'output': '1000', 'cacheRead': '0.2', 'cacheWrite': '10'}
E    +  where "USW2-MP:USW2_output_tokens_global_standard-Units is priced at '1000', not 0 to 1000 with at most 12 digits after the point" = _parsed([{'product': {'productFamily': 'Amazon Bedrock', 'attributes': {'regionCode': 'us-west-2', 'inferenceType': 'Prompt ca...'effectiveDate': '2026-11-01T00:00:00Z', 'offerTermCode': '4799GE89SK', ...}}}, 'version': '20261218213014', ...}, ...])
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_twelve_digits_and_the_cap_itself_are_read
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** Twelve digits and the cap itself are read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`<=` made `<` (line 272)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
