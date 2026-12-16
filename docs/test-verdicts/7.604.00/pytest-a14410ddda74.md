---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_sqs_time_before_the_bodys_and_the_removal_refuses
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_sqs_time_before_the_bodys_and_the_removal_refuses
```



## Break

Record_handler reads the attribute 'SentTimeStamp' (a typo), so SQS's queued time is never set.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1265,7 +1265,7 @@
     """
     raw_record = json.loads(record.body)
     # (7.604.00) SQS's own queued time, for the erased-item rule (``_erased_check``): this thread's record only
-    sent = _SQS_SENT.set(str((record.raw_event.get('attributes') or {}).get('SentTimestamp') or '') or None)
+    sent = _SQS_SENT.set(str((record.raw_event.get('attributes') or {}).get('SentTimeStamp') or '') or None)  # voc-eval break
     try:
         return _handled(raw_record)
     finally:
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:343: in test_an_sqs_time_before_the_bodys_and_the_removal_refuses
E   AssertionError: assert {'status': 's...e3607cdeeadb'} == {'status': 's...on': 'erased'}
E     
E     Differing items:
E     {'status': 'success'} != {'status': 'skipped'}
E     Left contains 1 more item:
E     {'feedback_id': '67271e70944d7062cbf8e3607cdeeadb'}
E     Right contains 1 more item:
E     {'reason': 'erased'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_sqs_time_before_the_bodys_and_the_removal_refuses
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** An sqs time before the bodys and the removal refuses.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (record_handler reads the attribute 'SentTimeStamp' (a typo), so SQS's queued time is never set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
