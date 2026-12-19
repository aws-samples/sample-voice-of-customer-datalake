---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
digest: 151a72a2eca3e497df33e434034fef1a804946f084fe096d9616d5454300eb84
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
@@ -1592,7 +1592,6 @@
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
__ test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal ___
<scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py:99: in test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
    assert replayed == first == FIRST_RUN
E   AssertionError: assert {'feedback_id...RCE#csv', ...} == {'pk': 'SOURC...': 'csv', ...}
E     
E     Omitting 8 identical items, use -vv to show
E     Differing items:
E     {'rating': '4'} != {'rating': Decimal('4')}
E     {'sentiment_score': '0.6'} != {'sentiment_score': Decimal('0.6')}
E     {'scores': ['-0.25', '1']} != {'scores': [Decimal('-0.25'), Decimal('1')]}
E     {'llm_metadata': {'cost': '0.000125', 'input_tokens': '512', 'model': 'nova-pro'}} != {'llm_metadata': {'input_tokens': Decimal('512'), 'cost': Decimal('0.000125'), 'model': 'nova-pro'}}
E     {'ttl': '1797163200'} != {'ttl': Decimal('1797163200')}
E     Use -v to get more diff
=============================== warnings summary ===============================
lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
  <venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/idempotency/base.py:158: UserWarning: Couldn't determine the remaining time left. Did you call register_lambda_context on IdempotencyConfig?
    self.persistence_store.save_inprogress(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
FAILED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
========================= 1 failed, 1 warning in 2.04s =========================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal
========================= 1 passed, 1 warning in 2.00s =========================
```

```
========================= 1 passed, 1 warning in 1.88s =========================
```

```
========================= 1 passed, 1 warning in 1.88s =========================
```

## Reasons

- **Tests the item.** A replayed result is the first runs item with every number a decimal.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotent function stores its result with Powertools' default encoder), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
