---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_link_batch_carries_no_queued_time_and_still_validates
digest: af4047769da188f0e0ef6af5bf40e56efa00d994e4f6d206e12f3f5d1b336875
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_link_batch_carries_no_queued_time_and_still_validates
```



## Break

A csv_links batch is stamped with ingested_at.

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -1072,7 +1072,7 @@
         return len(plan.unchanged), []
     batches = link_messages(source_id, [str(item['id']) for item in plan.unchanged], s3_uri)
     failed: list[int] = []
-    _sent, errors = send_batches(sqs, PROCESSING_QUEUE_URL, [_queued(batch, context, stamp=False) for batch in batches],
+    _sent, errors = send_batches(sqs, PROCESSING_QUEUE_URL, [_queued(batch, context) for batch in batches],  # voc-eval break
                                  label='link batch', failed=failed)
     lost = sum(len(batches[index][CSV_LINKS]['ids']) for index in failed)
     return len(plan.unchanged) - lost, errors
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py F               [100%]
voc-datalake/lambda/shared/test/test_queued_producers.py:52: in test_a_link_batch_carries_no_queued_time_and_still_validates
E   AssertionError: assert 'ingested_at' not in {'csv_links': {'source_platform': 'src', 'ids': ['a', 'b'], 's3_raw_uri': 's3://bucket/raw/file.csv'}, 'ingested_at': '2026-12-16T12:00:00.433777+00:00'}
FAILED voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_link_batch_carries_no_queued_time_and_still_validates
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `manual_import_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

## Reasons

- **Tests the item.** A link batch carries no queued time and still validates.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a csv_links batch is stamped with ingested_at), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
