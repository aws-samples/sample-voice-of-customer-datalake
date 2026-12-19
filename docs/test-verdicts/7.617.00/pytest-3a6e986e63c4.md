---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_parts_are_said_as_readiness_says_them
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_parts_are_said_as_readiness_says_them
```



## Break

'input' made 'voc-eval' (line 1092).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1127,7 +1127,7 @@
 PRICE_RECORD_TEMPLATE: Final = '/[<prefix>-]voc/engineering-fable/price-read'
 #: How a price's parts read (the price resource's ``PART_SAID``, by caps.py's ``TokenPrice`` fields: a test holds the
 #: two equal).
-_PART_SAID: Final = (('input', 'input'), ('output', 'output'), ('cache_read', 'cache read'),
+_PART_SAID: Final = (('voc-eval', 'input'), ('output', 'output'), ('cache_read', 'cache read'),
                      ('cache_write', 'cache write'))
 #: The parts the cost caps count (caps.py ``token_usd``).
 _COUNTED_PARTS: Final = ('input', 'output')
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:1042: in test_the_parts_are_said_as_readiness_says_them
E   AssertionError: assert [('input', 'i...cache write')] == [('voc-eval',...cache write')]
E     
E     At index 0 diff: ('input', 'input') != ('voc-eval', 'input')
E     Use -v to get more diff
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_parts_are_said_as_readiness_says_them
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** The parts are said as readiness says them.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('input' made 'voc-eval' (line 1092)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
