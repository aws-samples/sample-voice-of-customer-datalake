---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_a_record_off_its_shape_is_refused_by_its_own_check[no-status]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_a_record_off_its_shape_is_refused_by_its_own_check[no-status]'
```



## Break

`or` made `and` (line 284).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -281,7 +281,7 @@
     except (ValueError, RecursionError) as error:
         raise ValueError(f'{MODEL_PRICE_READ_ENV} is not JSON') from error
     texts = ('status', 'why', 'region', 'published')
-    if (not isinstance(given, dict) or not all(isinstance(given.get(name), str) for name in texts)
+    if (not isinstance(given, dict) and not all(isinstance(given.get(name), str) for name in texts)
             or not isinstance(given.get('prices'), dict) or not isinstance(given.get('lasting', False), bool)):
         raise ValueError(f'{MODEL_PRICE_READ_ENV} names status, why, region, published and prices (and lasting, a '
                          'boolean)')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:101: in test_a_record_off_its_shape_is_refused_by_its_own_check
E   assert ('KeyError', "'status'") == ('ValueError'..., a boolean)')
E     
E     At index 0 diff: 'KeyError' != 'ValueError'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_a_record_off_its_shape_is_refused_by_its_own_check[no-status]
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
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** A record off its shape is refused by its own check.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 284)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
