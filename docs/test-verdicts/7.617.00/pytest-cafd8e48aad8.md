---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_record_that_is_not_an_object_is_logged_with_its_why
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_record_that_is_not_an_object_is_logged_with_its_why
```



## Break

'the last read is not an object' made 'voc-eval' (line 355).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -352,7 +352,7 @@
     object, prices that are not an object, the model's entry not an object of known parts with the required ones, a
     part not a price: ``_figure``; ``published`` not ``PUBLISHED``)."""
     if not isinstance(record, Mapping):
-        raise ReadFailed('the last read is not an object')
+        raise ReadFailed('voc-eval')
     prices = record.get('prices', {})
     if not isinstance(prices, Mapping):
         raise ReadFailed('the last read holds prices that are not an object')
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:843: in test_a_record_that_is_not_an_object_is_logged_with_its_why
E   AssertionError: assert 'No last Fable price read kept from /voc/engineering-fable/price-read (the last read is not an object)' in 'WARNING  root:fable_price.py:383 No last Fable price read kept from /voc/engineering-fable/price-read (voc-eval)\n'
E    +  where 'WARNING  root:fable_price.py:383 No last Fable price read kept from /voc/engineering-fable/price-read (voc-eval)\n' = <_pytest.logging.LogCaptureFixture object at 0xed64eecdeba0>.text
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_record_that_is_not_an_object_is_logged_with_its_why
========================= 1 failed, 1 warning in 0.30s =========================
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
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** A record that is not an object is logged with its why.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('the last read is not an object' made 'voc-eval' (line 355)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
