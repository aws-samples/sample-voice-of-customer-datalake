---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

the idempotent function answers an empty item where processing made none

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1447,7 +1447,7 @@
     # The decorator reads `idempotency_key` from the call's keyword arguments as the
     # payload to hash and passes it through; the body has no use for it.
     def _inner(raw_record: dict, **_idempotency_kwargs) -> dict | None:
-        return process_feedback(raw_record, scope)
+        return process_feedback(raw_record, scope) or {}  # voc-eval break
 
     return _inner(raw_record=raw_record, idempotency_key=idempotency_key)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py F       [100%]
voc-datalake/lambda/processor/test/test_replayed_result_types.py:125: in test_no_result_is_stored_as_none_and_replays_as_none
E   assert {} is None
E    +  where {} = _run(<aws_lambda_powertools.utilities.idempotency.persistence.dynamodb.DynamoDBPersistenceLayer object at 0xfd09cd212120>, <aws_lambda_powertools.utilities.idempotency.config.IdempotencyConfig object at 0xfd09cc384910>)
FAILED voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
======================== 1 failed, 2 warnings in 0.81s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
======================== 1 passed, 2 warnings in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
======================== 1 passed, 2 warnings in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_replayed_result_types.py .       [100%]
======================== 1 passed, 2 warnings in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** No result is stored as none and replays as none.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotent function answers an empty item where processing made none), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
