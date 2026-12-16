---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_refusal_is_never_stored_so_a_reimport_within_the_hour_is_written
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_refusal_is_never_stored_so_a_reimport_within_the_hour_is_written
```



## Break

_erased_check falls back to SQS's SentTimestamp as the queued time when the body has no ingested_at.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1548,7 +1548,7 @@
         lambda key, attributes: consistent_item(aggregates_table, key, attributes),
         erased_items.item_source(processed_item), str(processed_item['feedback_id']),
         None if scope is None else scope.ws,
-        erased_items.queued_at(raw_record.get('ingested_at'), _SQS_SENT.get()))
+        erased_items.queued_at(raw_record.get('ingested_at') or datetime.fromtimestamp(int(_SQS_SENT.get() or 0) / 1000, UTC).isoformat(), _SQS_SENT.get()))  # voc-eval break
     if not found.tombstone:
         return NO_TOMBSTONE
     if found.refused is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:258: in test_a_refusal_is_never_stored_so_a_reimport_within_the_hour_is_written
E   AssertionError: assert {'status': 's...e3607cdeeadb'} == {'status': 's...on': 'erased'}
E     
E     Differing items:
E     {'status': 'success'} != {'status': 'skipped'}
E     Left contains 1 more item:
E     {'feedback_id': '67271e70944d7062cbf8e3607cdeeadb'}
E     Right contains 1 more item:
E     {'reason': 'erased'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_refusal_is_never_stored_so_a_reimport_within_the_hour_is_written
======================== 1 failed, 2 warnings in 0.73s =========================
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
======================== 1 passed, 2 warnings in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
======================== 1 passed, 2 warnings in 0.67s =========================
```

## Reasons

- **Tests the item.** A refusal is never stored so a reimport within the hour is written.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_erased_check falls back to SQS's SentTimestamp as the queued time when the body has no ingested_at), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
