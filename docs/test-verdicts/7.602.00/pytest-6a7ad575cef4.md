---
item: 7.602.00
test: voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type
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
__ test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type __
<scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py:119: in test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type
    assert replayed_types == first_types
E   AssertionError: assert {'feedback_id...pk': 'S', ...} == {'pk': 'S', '...rm': 'S', ...}
E     
E     Omitting 8 identical items, use -vv to show
E     Differing items:
E     {'scores': ['S', 'S']} != {'scores': ['N', 'N']}
E     {'ttl': 'S'} != {'ttl': 'N'}
E     {'sentiment_score': 'S'} != {'sentiment_score': 'N'}
E     {'llm_metadata': {'cost': 'S', 'input_tokens': 'S', 'model': 'S'}} != {'llm_metadata': {'input_tokens': 'N', 'cost': 'N', 'model': 'S'}}
E     {'rating': 'S'} != {'rating': 'N'}
E     Use -v to get more diff
=============================== warnings summary ===============================
lambda/processor/test/test_replayed_result_types.py::test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type
  <venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/idempotency/base.py:158: UserWarning: Couldn't determine the remaining time left. Did you call register_lambda_context on IdempotencyConfig?
    self.persistence_store.save_inprogress(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
FAILED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_replayed_result_types.py::test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type
========================= 1 passed, 1 warning in 0.67s =========================
```

```
========================= 1 passed, 1 warning in 0.65s =========================
```

```
========================= 1 passed, 1 warning in 0.66s =========================
```

## Reasons

- **Tests the item.** A replay stored after the first copy is gone keeps every numbers type.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotent function stores its result with Powertools' default encoder), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
