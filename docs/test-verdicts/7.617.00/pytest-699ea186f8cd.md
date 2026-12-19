---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_lasting_is_read_and_defaults_to_false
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_lasting_is_read_and_defaults_to_false
```



## Break

`False` made `True` (line 307).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -304,7 +304,7 @@
             raise ValueError(f'{MODEL_PRICE_READ_ENV}[{model!r}] prices each part above 0')
         prices[model] = MappingProxyType(read)
     return PriceRead(str(record['status']), str(record['why']), str(record['region']), str(record['published']),
-                     MappingProxyType(prices), bool(record.get('lasting', False)))
+                     MappingProxyType(prices), bool(record.get('lasting', True)))
 
 
 #: The ``TokenPrice`` field of each of ``TOKEN_PRICE_PARTS``.
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:138: in test_lasting_is_read_and_defaults_to_false
E   AssertionError: assert True is False
E    +  where True = PriceRead(status='read', why='', region='us-west-2', published='2026-12-18T21:30:14Z', prices=mappingproxy({'global.anthropic.claude-fable-5-2': mappingproxy({'input': Decimal('9'), 'output': Decimal('45')})}), lasting=True).lasting
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_lasting_is_read_and_defaults_to_false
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

- **Tests the item.** Lasting is read and defaults to false.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`False` made `True` (line 307)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
