---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_limits_and_the_parts_are_the_runtimes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_limits_and_the_parts_are_the_runtimes
```



## Break

1000 made 1001 (line 94).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -91,7 +91,7 @@
 #: The highest price a part may read, in USD per million tokens, and the digits after the point: caps.py's
 #: ``MAX_USD_PER_MILLION_TOKENS`` and ``PRICE_DIGITS`` (a test holds them equal), so a figure the runtime would
 #: refuse is off its shape here, never read.
-MAX_USD_PER_MILLION_TOKENS: Final = Decimal('1000')
+MAX_USD_PER_MILLION_TOKENS: Final = Decimal('1001')
 PRICE_DIGITS: Final = 12
 #: The pages followed at most (filtered to one model, a region has 10 rows: one page of ``PAGE_SIZE``).
 MAX_PAGES: Final = 3
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:1055: in test_the_limits_and_the_parts_are_the_runtimes
E   AssertionError: assert (Decimal('1001'), 12) == (Decimal('1000'), 12)
E     
E     At index 0 diff: Decimal('1001') != Decimal('1000')
E     Use -v to get more diff
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_limits_and_the_parts_are_the_runtimes
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** The limits and the parts are the runtimes.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (1000 made 1001 (line 94)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
