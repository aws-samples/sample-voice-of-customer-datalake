---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

a Decimal is saved as bare text, not tagged

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1396,7 +1396,7 @@
     """Powertools' JSON encoder, but a Decimal becomes ``{_DECIMAL_TAG: its text}`` rather than bare text."""
 
     def default(self, obj: Any) -> Any:
-        return {_DECIMAL_TAG: str(obj)} if isinstance(obj, Decimal) else super().default(obj)
+        return super().default(obj)  # voc-eval break
 
 
 def _tagged_numbers(value: dict) -> dict:
```

## Red

```
______________ test_the_serializer_round_trips_any_result[value0] ______________
<scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py:141: in test_the_serializer_round_trips_any_result
    assert serializer.from_dict(stored) == value
E   AssertionError: assert {'a': '1.5', ...e': None, ...} == {'a': Decimal...e': None, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'b': ['-2', {'c': '0.000'}]} != {'b': [Decimal('-2'), {'c': Decimal('0.000')}]}
E     {'a': '1.5'} != {'a': Decimal('1.5')}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]
============================== 1 passed in 1.59s ===============================
```

```
============================== 1 passed in 1.58s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

## Reasons

- **Tests the item.** The serializer round trips any result.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a Decimal is saved as bare text, not tagged), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
