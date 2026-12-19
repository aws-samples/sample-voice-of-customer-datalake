---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_a_read_above_the_default_raises_it_part_by_part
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_a_read_above_the_default_raises_it_part_by_part
```



## Break

A read lowers a default below the release.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -313,7 +313,7 @@
 
 def raised_by(default: TokenPrice, parts: Mapping[str, Decimal]) -> TokenPrice:
     """(7.617.00) ``default`` with each part read (``parts``) that is above it: the default the floor, never lowered."""
-    return TokenPrice(*(max(getattr(default, name), parts.get(part, Decimal(0)))
+    return TokenPrice(*(parts.get(part, getattr(default, name))  # voc-eval break
                         for part, name in _PRICE_FIELDS.items()))
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:28: in test_a_read_above_the_default_raises_it_part_by_part
E   AssertionError: assert TokenPrice(in...Decimal('12')) == TokenPrice(in...Decimal('12'))
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['output']
E     
E     Drill down into differing attribute output:
E       output: Decimal('38') != Decimal('40.00')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_a_read_above_the_default_raises_it_part_by_part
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
========================= 1 passed, 1 warning in 0.15s =========================
```

## Reasons

- **Tests the item.** A read above the default raises it part by part.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a read lowers a default below the release), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
