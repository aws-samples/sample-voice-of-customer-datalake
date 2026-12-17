---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
digest: e7fb25415163f2a660bee2ba3a1e8eef1652e9902100bca201221d6b10a2e431
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
voc-datalake/lambda/processor/test/test_erased_item_refused.py:174: in test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
E   assert not True
E    +  where True = any(<generator object test_the_refusal_names_the_tombstones_kind_and_time_never_the_text.<locals>.<genexpr> at 0xfc39378ebbc0>)
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_the_refusal_names_the_tombstones_kind_and_time_never_the_text
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** The refusal names the tombstones kind and time never the text.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the refusal's log also carries the record's text), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
