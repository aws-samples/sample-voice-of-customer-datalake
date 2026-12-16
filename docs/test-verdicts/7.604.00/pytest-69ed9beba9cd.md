---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_manual_imports_message_is_stamped_over_a_time_its_row_carries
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_manual_imports_message_is_stamped_over_a_time_its_row_carries
```



## Break

A manual import keeps the row's own ingested_at over the stamp.

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -163,7 +163,7 @@
     an item's stamped with its queued time (7.604.00, shared/queued_stamp.py), a ``csv_links`` batch not (``stamp``:
     no item, and its schema forbids the field)."""
     body = {**message, **payload_fields()}
-    return json.dumps(workspace_payload(stamped(body) if stamp else body, context))
+    return json.dumps(workspace_payload({**stamped(body), **message} if stamp else body, context))  # voc-eval break
 
 
 def _record_run(method: str, source: str, started_at: datetime, counts: ImportCounts,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py F               [100%]
voc-datalake/lambda/shared/test/test_queued_producers.py:36: in test_a_manual_imports_message_is_stamped_over_a_time_its_row_carries
E   AssertionError: assert '2026-12-01T08:00:00+00:00' == '2026-12-15T12:00:00+00:00'
E     
E     - 2026-12-15T12:00:00+00:00
E     ?          - ^^
E     + 2026-12-01T08:00:00+00:00
E     ?         +  ^^
FAILED voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_manual_imports_message_is_stamped_over_a_time_its_row_carries
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `manual_import_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **Tests the item.** A manual imports message is stamped over a time its row carries.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a manual import keeps the row's own ingested_at over the stamp), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
