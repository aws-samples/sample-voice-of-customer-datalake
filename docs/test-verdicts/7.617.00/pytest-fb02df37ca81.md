---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_leaves_the_in_region_rows_and_the_1h_cache_write_out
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_leaves_the_in_region_rows_and_the_1h_cache_write_out
```



## Break

9 made 10 (line 81).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -78,7 +78,7 @@
 #: 10% more: Fable runs only through its global profile) nor the 1-hour cache write (its usage type says "_1h": the
 #: runtime keeps one cache write price, the 5-minute one) match.
 USAGE_TYPE: Final = re.compile(
-    r'(?P<code>[A-Z0-9]+)-MP:(?P=code)_(?P<part>input|output|cache_read|cache_write)_tokens_global_standard-Units\Z')
+    r'(?P<code>[A-Z0-10]+)-MP:(?P=code)_(?P<part>input|output|cache_read|cache_write)_tokens_global_standard-Units\Z')
 #: Each part by the name ``-c engineeringModelPrices`` (and the runtime's record, caps.py ``TOKEN_PRICE_PARTS``) uses.
 PART_NAMES: Final = {'input': 'input', 'output': 'output', 'cache_read': 'cacheRead', 'cache_write': 'cacheWrite'}
 #: The parts a read must have: the runtime prices input and output tokens (caps.py ``token_usd``).
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:181: in test_leaves_the_in_region_rows_and_the_1h_cache_write_out
E   AssertionError: assert [] == ['USW2-MP:USW...andard-Units']
E     
E     Right contains 4 more items, first extra item: 'USW2-MP:USW2_cache_read_tokens_global_standard-Units'
E     Use -v to get more diff
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_leaves_the_in_region_rows_and_the_1h_cache_write_out
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** Leaves the in region rows and the 1h cache write out.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (9 made 10 (line 81)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
