---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_new_import_after_a_whole_source_erase_or_a_retention_removal_is_written[source]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_new_import_after_a_whole_source_erase_or_a_retention_removal_is_written[source]'
```



## Break

_processed refuses at its first read whenever the item has a tombstone, ignoring the rule's allowance (a re-import after a whole-source erase or retention is refused).

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1442,7 +1442,7 @@
     message queued before the removal, refused at its put, and this one the re-import the rule lets through."""
     check = _erased_check(raw_record, {'source_platform': raw_record.get('source_platform'),
                                        'feedback_id': feedback_id_of(raw_record)}, scope)
-    if check.refused is not None:
+    if check.tombstone:  # voc-eval break
         return check.refused
     try:
         if not (persistence_layer and idempotency_config):
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py F         [100%]
voc-datalake/lambda/processor/test/test_erased_item_refused.py:138: in test_a_new_import_after_a_whole_source_erase_or_a_retention_removal_is_written
E   AssertionError: assert None == {'status': 'success', 'feedback_id': '67271e70944d7062cbf8e3607cdeeadb'}
FAILED voc-datalake/lambda/processor/test/test_erased_item_refused.py::test_a_new_import_after_a_whole_source_erase_or_a_retention_removal_is_written[source]
========================= 1 failed, 1 warning in 0.48s =========================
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
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_erased_item_refused.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** A new import after a whole source erase or a retention removal is written.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_processed refuses at its first read whenever the item has a tombstone, ignoring the rule's allowance (a re-import after a whole-source erase or retention is refused)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
