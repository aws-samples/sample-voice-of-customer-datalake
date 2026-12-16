---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_in_progress_copy_with_no_removal_is_still_skipped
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_in_progress_copy_with_no_removal_is_still_skipped
```



## Break

With no tombstone, another copy's in-progress record is answered as a skipped duplicate inside _processed instead of re-raised.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1460,7 +1460,7 @@
         except IdempotencyAlreadyInProgressError:
             if check.tombstone:
                 raise ReimportBehindInProgressError(idempotency_key) from None
-            raise
+            return {"status": "skipped", "reason": "duplicate"}  # voc-eval break
         if not ran and check.tombstone:
             # a stored answer and a removed item this message may write again (a re-import after a whole-source erase
             # or a retention window): processed again, outside the wrapper
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:369: in test_an_in_progress_copy_with_no_removal_is_still_skipped
E   AssertionError: assert {'status': 's...: 'duplicate'} == {'status': 's..._in_progress'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'duplicate'} != {'reason': 'idempotency_in_progress'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_an_in_progress_copy_with_no_removal_is_still_skipped
========================= 1 failed, 1 warning in 0.48s =========================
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
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** An in progress copy with no removal is still skipped.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (with no tombstone, another copy's in-progress record is answered as a skipped duplicate inside _processed instead of re-raised), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
