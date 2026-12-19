---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_an_unreadable_record_with_no_parameter_named_names_the_records_pattern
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_an_unreadable_record_with_no_parameter_named_names_the_records_pattern
```



## Break

'/[<prefix>-]voc/engineering-fa' made 'voc-eval' (line 1089).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1124,7 +1124,7 @@
                                '(VocApiStack), or, after a throttle, a timeout or a malformed answer, wait a minute: '
                                'it reads again within a minute.')
 #: (7.617.00) The price record's name where the Agents API is not told it.
-PRICE_RECORD_TEMPLATE: Final = '/[<prefix>-]voc/engineering-fable/price-read'
+PRICE_RECORD_TEMPLATE: Final = 'voc-eval'
 #: How a price's parts read (the price resource's ``PART_SAID``, by caps.py's ``TokenPrice`` fields: a test holds the
 #: two equal).
 _PART_SAID: Final = (('input', 'input'), ('output', 'output'), ('cache_read', 'cache read'),
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:169: in test_an_unreadable_record_with_no_parameter_named_names_the_records_pattern
E   AssertionError: assert 'Check that t...hin a minute.' == 'Check that t...hin a minute.'
E     
E     - Check that the parameter /[<prefix>-]voc/engineering-fable/price-read exists (VocProcessingStack writes it where a native role runs Fable 5.2), that the Agents API's role has FableRetentionRecordPolicy (VocApiStack), or, after a throttle, a timeout or a malformed answer, wait a minute: it reads again within a minute.
E     ?                          ^^^^^^^^ ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E     + Check that the parameter voc-eval exists (VocProcessingStack writes it where a native role runs Fable 5.2), that the Agents API's role has FableRetentionRecordPolicy (VocApiSta...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_an_unreadable_record_with_no_parameter_named_names_the_records_pattern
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
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** An unreadable record with no parameter named names the records pattern.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('/[<prefix>-]voc/engineering-fa' made 'voc-eval' (line 1089)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
