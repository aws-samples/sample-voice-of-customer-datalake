---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_own_price_says_it_is_for_a_price_the_account_pays
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_own_price_says_it_is_for_a_price_the_account_pays
```



## Break

`or` made `and` (line 1068).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1099,7 +1099,7 @@
                            'output.')
 #: (7.617.00) Where the deploy says what it read, and how to set a price of one's own.
 PRICE_NOTICE_SAID: Final = "VocProcessingStack's FablePriceNotice output from the last deploy says what it read."
-OWN_PRICE: Final = ('If the account pays a price of its own (a private or discounted one), deploy with '
+OWN_PRICE: Final = ('If the account pays a price of its own (a private and discounted one), deploy with '
                     '-c engineeringModelPrices: the cost caps then count that row as given, even below the list price.')
 #: (7.617.00) What a pass says when the operator's row is below the Price List's read (ruling 1: the row wins; ruling
 #: 5 warns only of a failed read or a raised price, so this is said in a pass, never a warning a private price could
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:316: in test_own_price_says_it_is_for_a_price_the_account_pays
E   AssertionError: assert 'If the accou...e list price.' == 'If the accou...e list price.'
E     
E     Skipping 40 identical leading characters in diff, use -v to show
E     - a private or discounted one), deploy with -c engineeringModelPrices: the cost caps then count that row as given, even below the list price.
E     ?           ^^
E     + a private and discounted one), deploy with -c engineeringModelPrices: the cost caps then count that row as given, even below the list price.
E     ?           ^^^
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_own_price_says_it_is_for_a_price_the_account_pays
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** Own price says it is for a price the account pays.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 1068)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
