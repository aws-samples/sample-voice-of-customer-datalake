---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_the_stored_result_holds_no_text_and_a_redelivery_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_the_stored_result_holds_no_text_and_a_redelivery_writes_nothing
```



## Break

The idempotent function stores the processed item again, not the outcome.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1599,7 +1599,7 @@
     def _inner(raw_record: dict, **_idempotency_kwargs) -> dict:
         if ran is not None:
             ran.append(True)
-        return _process_and_write(raw_record, scope)
+        return process_feedback(raw_record, scope)  # voc-eval break
 
     return _inner(raw_record=raw_record, idempotency_key=idempotency_key)
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py F         [100%]
voc-datalake/lambda/processor/test/test_idempotency_outcome.py:60: in test_the_stored_result_holds_no_text_and_a_redelivery_writes_nothing
E   AssertionError: assert {'feedback_id...scraper', ...} == {'status': 's...ack_id': 'f1'}
E     
E     Omitting 1 identical items, use -vv to show
E     Left contains 5 more items:
E     {'llm_metadata': {},
E      'original_text': 'This product is amazing! Great quality and fast shipping.',
E      'pk': 'SOURCE#webscraper',
E      'problem_summary': 'shipping praise',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_the_stored_result_holds_no_text_and_a_redelivery_writes_nothing
======================== 1 failed, 2 warnings in 0.69s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.69s =========================
```

## Reasons

- **Tests the item.** The stored result holds no text and a redelivery writes nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotent function stores the processed item again, not the outcome), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
