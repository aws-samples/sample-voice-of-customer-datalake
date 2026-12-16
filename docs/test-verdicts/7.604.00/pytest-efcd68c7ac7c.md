---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
```



## Break

The refusal's log also carries the record's text.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1553,7 +1553,7 @@
         return NO_TOMBSTONE
     if found.refused is None:
         return ErasedCheck(tombstone=True, refused=None)
-    logger.info('An erased item was not written', extra={'feedback_id': processed_item['feedback_id'],
+    logger.info('An erased item was not written', extra={'text': raw_record.get('text'), 'feedback_id': processed_item['feedback_id'],  # voc-eval break
                                                            'kind': found.refused.kind,
                                                            'deleted_at': found.refused.deleted_at})
     count_metric("ErasedItemRefused")
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:172: in test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
E   assert not True
E    +  where True = any(<generator object test_the_refusal_names_the_tombstones_kind_and_time_never_the_text.<locals>.<genexpr> at 0xf77b24a33920>)
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** The refusal names the tombstones kind and time never the text.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the refusal's log also carries the record's text), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
