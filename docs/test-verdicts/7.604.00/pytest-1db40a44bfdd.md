---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_item_with_no_tombstone_is_processed_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_item_with_no_tombstone_is_processed_as_before
```



## Break

_erased_check counts ErasedItemRefused also when the item has no tombstone.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1550,6 +1550,7 @@
         None if scope is None else scope.ws,
         erased_items.queued_at(raw_record.get('ingested_at'), _SQS_SENT.get()))
     if not found.tombstone:
+        count_metric("ErasedItemRefused")  # voc-eval break
         return NO_TOMBSTONE
     if found.refused is None:
         return ErasedCheck(tombstone=True, refused=None)
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:147: in test_an_item_with_no_tombstone_is_processed_as_before
E   AssertionError: assert 'ErasedItemRefused' not in ['ErasedItemRefused', 'ErasedItemRefused', 'FeedbackProcessed', 'FeedbackProcessedWithLLM']
E    +  where ['ErasedItemRefused', 'ErasedItemRefused', 'FeedbackProcessed', 'FeedbackProcessedWithLLM'] = _counted(<MagicMock name='count_metric' id='272894406415696'>)
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_item_with_no_tombstone_is_processed_as_before
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** An item with no tombstone is processed as before.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_erased_check counts ErasedItemRefused also when the item has no tombstone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
