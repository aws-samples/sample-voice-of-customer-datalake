---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

a Decimal is saved as bare text, not tagged

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1395,7 +1395,7 @@
     """Powertools' JSON encoder, but a Decimal becomes ``{_DECIMAL_TAG: its text}`` rather than bare text."""
 
     def default(self, obj: Any) -> Any:
-        return {_DECIMAL_TAG: str(obj)} if isinstance(obj, Decimal) else super().default(obj)
+        return super().default(obj)  # voc-eval break
 
 
 def _tagged_numbers(value: dict) -> dict:
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py F       [100%]
voc-datalake/lambda/processor/test/test_replayed_result_types.py:137: in test_the_serializer_round_trips_any_result
E   AssertionError: assert {'a': '1.5', ...e': None, ...} == {'a': Decimal...e': None, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'a': '1.5'} != {'a': Decimal('1.5')}
E     {'b': ['-2', {'c': '0.000'}]} != {'b': [Decimal('-2'), {'c': Decimal('0.000')}]}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_the_serializer_round_trips_any_result[value0]
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The serializer round trips any result.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a Decimal is saved as bare text, not tagged), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
