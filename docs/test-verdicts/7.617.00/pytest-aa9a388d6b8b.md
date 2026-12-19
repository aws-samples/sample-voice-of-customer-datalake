---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_runtime_and_the_resource_refuse_the_same_records[no-output]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_runtime_and_the_resource_refuse_the_same_records[no-output]'
```



## Break

'{MODEL_PRICE_READ_ENV}[{model!' made 'voc-eval' (line 297).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -294,7 +294,7 @@
             raise ValueError(f'{MODEL_PRICE_READ_ENV} maps a model id to an object of its prices')
         named: dict[str, Any] = parts
         if not {'input', 'output'} <= set(named) <= set(TOKEN_PRICE_PARTS):
-            raise ValueError(f'{MODEL_PRICE_READ_ENV}[{model!r}] names input and output, and only '
+            raise ValueError(f'voc-eval'
                              f'{", ".join(TOKEN_PRICE_PARTS)}')
         try:
             read = {part: _price_part(model, part, named[part], MODEL_PRICE_READ_ENV) for part in named}
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:828: in test_the_runtime_and_the_resource_refuse_the_same_records
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'ENGINEERING_MODEL_PRICE_READ'
E     Actual message: 'voc-evalinput, output, cacheRead, cacheWrite'
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_runtime_and_the_resource_refuse_the_same_records[no-output]
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `caps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** The runtime and the resource refuse the same records.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{MODEL_PRICE_READ_ENV}[{model!' made 'voc-eval' (line 297)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
