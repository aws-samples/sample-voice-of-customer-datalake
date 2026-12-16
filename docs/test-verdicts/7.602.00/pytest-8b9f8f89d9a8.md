---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
digest: a0370f88506f583341f16a045e07f20498088cc408b96e4bea13dec90dd120f5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1602,3 +1602,3 @@
-        return _process_and_write(raw_record, scope)
-
-    return _inner(raw_record=raw_record, idempotency_key=idempotency_key)
+        return _process_and_write(raw_record, scope) or {}  # voc-eval2 break
+
+    return _inner(raw_record=raw_record, idempotency_key=idempotency_key)
```

## Red

```
_____________ test_no_result_is_stored_as_none_and_replays_as_none _____________
<scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py:129: in test_no_result_is_stored_as_none_and_replays_as_none
    assert _run(layer, config) is None
E   assert {} is None
E    +  where {} = _run(<aws_lambda_powertools.utilities.idempotency.persistence.dynamodb.DynamoDBPersistenceLayer object at 0xfd385e7fe510>, <aws_lambda_powertools.utilities.idempotency.config.IdempotencyConfig object at 0xfd385e7196d0>)
=============================== warnings summary ===============================
lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
  <venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/idempotency/base.py:158: UserWarning: Couldn't determine the remaining time left. Did you call register_lambda_context on IdempotencyConfig?
    self.persistence_store.save_inprogress(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
FAILED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_no_result_is_stored_as_none_and_replays_as_none
========================= 1 passed, 1 warning in 0.68s =========================
```

```
========================= 1 passed, 1 warning in 0.68s =========================
```

```
========================= 1 passed, 1 warning in 0.66s =========================
```

## Reasons

- **Tests the item.** No result is stored as none and replays as none.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotent function answers an empty item where processing made none), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (The idempotent body now returns _process_and_write (not process_feedback), which the test patches to None; the body answers {} for that None, as the old break did); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
