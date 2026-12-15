---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
digest: 0ddcfb5cc24b0e6d1fbc032c624d7bf3f73c37b84c2ae42eb7227ce757aa3ccc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The aggregator failed every record of a re-imported CSV (from a user's report and patch; the owner's yes, 12-15): the Dashboard stayed empty while enrichment succeeded.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

the idempotent function stores its result with Powertools' default encoder

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1442,7 +1442,6 @@
         data_keyword_argument="idempotency_key",
         persistence_store=persistence_store,
         config=config,
-        output_serializer=_RESULT_SERIALIZER,
     )
     # The decorator reads `idempotency_key` from the call's keyword arguments as the
     # payload to hash and passes it through; the body has no use for it.
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py F       [100%]
voc-datalake/lambda/processor/test/test_replayed_result_types.py:95: in test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
E   AssertionError: assert {'feedback_id...RCE#csv', ...} == {'pk': 'SOURC...': 'csv', ...}
E     
E     Omitting 8 identical items, use -vv to show
E     Differing items:
E     {'ttl': '1797163200'} != {'ttl': Decimal('1797163200')}
E     {'sentiment_score': '0.6'} != {'sentiment_score': Decimal('0.6')}
E     {'llm_metadata': {'cost': '0.000125', 'input_tokens': '512', 'model': 'nova-pro'}} != {'llm_metadata': {'input_tokens': Decimal('512'), 'cost': Decimal('0.000125'), 'model': 'nova-pro'}}
E     {'scores': ['-0.25', '1']} != {'scores': [Decimal('-0.25'), Decimal('1')]}
FAILED voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
======================== 1 passed, 2 warnings in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
======================== 1 passed, 2 warnings in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
======================== 1 passed, 2 warnings in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A replayed result is the first runs item with every number a decimal.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotent function stores its result with Powertools' default encoder), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
