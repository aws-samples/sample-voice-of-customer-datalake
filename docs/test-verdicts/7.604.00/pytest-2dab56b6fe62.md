---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_refusal_at_the_put_is_never_stored
digest: ebb676c74cb82e9ea5cb0853491978c5e583c2dbef0fdef340d249ae351eecf2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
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

The owner's (d) (12-15 18:05 "yes to (d)"; 18:21 "(2) yes: refuse messages queued before the erasure; after it, refuse only for a person's or item's erasure request, not a whole-source erase or reten…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_refusal_at_the_put_is_never_stored
```



## Break

_write_processed returns the refusal instead of raising _ErasedMeanwhile, so inside the idempotent wrapper the refusal is stored as the record's outcome.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1495,7 +1495,7 @@
         return {"status": "skipped", "reason": "duplicate"}
     refused = _erased_check(raw_record, processed_item, scope).refused
     if refused is not None:
-        raise _ErasedMeanwhile(refused)
+        return refused  # voc-eval break
     if not write_to_dynamodb(processed_item, scope):
         return _after_lost_put(raw_record, processed_item, scope)
     count_metric("FeedbackProcessed")
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:277: in test_a_refusal_at_the_put_is_never_stored
E   assert [{'id': 'test... "skipped"}'}] == []
E     
E     Left contains one more item: {'id': 'test-func.processor.handler._process_feedback_idempotent.<locals>._inner#141cff218a8f748e2a6933c093d8ff0a', 'expiration': Decimal('1797426000'), 'status': 'COMPLETED', 'data': '{"reason": "erased", "status": "skipped"}'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_refusal_at_the_put_is_never_stored
======================== 1 failed, 2 warnings in 0.75s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
======================== 1 passed, 2 warnings in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
======================== 1 passed, 2 warnings in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
======================== 1 passed, 2 warnings in 0.67s =========================
```

## Reasons

- **Tests the item.** A refusal at the put is never stored.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_write_processed returns the refusal instead of raising _ErasedMeanwhile, so inside the idempotent wrapper the refusal is stored as the record's outcome), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
