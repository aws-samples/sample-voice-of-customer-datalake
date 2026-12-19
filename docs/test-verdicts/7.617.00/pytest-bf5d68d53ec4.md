---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_whys_readiness_asks_no_report_for_are_the_handlers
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_whys_readiness_asks_no_report_for_are_the_handlers
```



## Break

Readiness's no-rows why is not the handler's.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1068,7 +1068,7 @@
 #: (7.617.00) How the handler's why opens for a region with no Fable rows (fable_price.py ``parse_rows``), and how it
 #: ends for a partition the read does not know (``_read``): the two lasting failures that ask for no report. A test in
 #: test_fable_price.py holds both to the handler's own words.
-PRICE_NO_ROWS_WHY: Final = 'no Price List rows for '
+PRICE_NO_ROWS_WHY: Final = 'no rows for '  # voc-eval break
 PRICE_PARTITION_WHY: Final = ' partition, where the read is not known'
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:1025: in test_the_whys_readiness_asks_no_report_for_are_the_handlers
E   AssertionError: assert False
E    +  where False = <built-in method startswith of str object at 0xfb0805d173f0>('no rows for ')
E    +    where <built-in method startswith of str object at 0xfb0805d173f0> = 'no Price List rows for Claude Fable 5.2 in us-west-2'.startswith
E    +    and   'no rows for ' = <module 'engineering.readiness' from 'voc-datalake/lambda/engineering/readiness.py'>.PRICE_NO_ROWS_WHY
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_whys_readiness_asks_no_report_for_are_the_handlers
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** The whys readiness asks no report for are the handlers.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (readiness's no-rows why is not the handler's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's price-read follow-up, 12-19 21:24) at 243444ff4 with 7.617.00's tree.
