---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_a_crash_after_the_write_skips_on_retry
digest: fa38dc416680f2ed5e2801ea98b3e209960ebe5c1acbdd8170f5b7e572ef4d40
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_a_crash_after_the_write_skips_on_retry
```



## Break

A put refused because the item is there is answered as a success.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1496,8 +1496,8 @@
     refused = _erased_check(raw_record, processed_item, scope).refused
     if refused is not None:
         raise _ErasedMeanwhile(refused)
-    if not write_to_dynamodb(processed_item, scope):
-        return _after_lost_put(raw_record, processed_item, scope)
+    if not write_to_dynamodb(processed_item, scope):  # voc-eval break
+        return {"status": "success", "feedback_id": processed_item['feedback_id']}
     count_metric("FeedbackProcessed")
     # Check if LLM enrichment succeeded
     if processed_item.get('llm_metadata', {}).get('error'):
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py F         [100%]
voc-datalake/lambda/processor/test/test_idempotency_outcome.py:97: in test_a_crash_after_the_write_skips_on_retry
E   AssertionError: assert {'status': 's...ack_id': 'f1'} == {'status': 's...: 'duplicate'}
E     
E     Differing items:
E     {'status': 'success'} != {'status': 'skipped'}
E     Left contains 1 more item:
E     {'feedback_id': 'f1'}
E     Right contains 1 more item:
E     {'reason': 'duplicate'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_a_crash_after_the_write_skips_on_retry
======================== 1 failed, 2 warnings in 0.72s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.67s =========================
```

## Reasons

- **Tests the item.** A crash after the write skips on retry.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a put refused because the item is there is answered as a success), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
