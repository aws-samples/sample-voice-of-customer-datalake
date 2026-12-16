---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_without_its_kind_reads_its_jobs_field[email-request]
digest: dfdff8b49912479d0755c88c5daf2186c4e0adf94d2d7ff870bce05900da09ba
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_without_its_kind_reads_its_jobs_field[email-request]'
```



## Break

Tombstone_kind reads a field other than source as a whole-source erase, and source as a request.

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -52,7 +52,7 @@
     source), else a person's or an item's erasure request."""
     if mode == MODE_RETENTION:
         return KIND_RETENTION
-    return KIND_SOURCE if field == SOURCE_FIELD else KIND_REQUEST
+    return KIND_SOURCE if field != SOURCE_FIELD else KIND_REQUEST  # voc-eval break
 
 
 def queued_at(ingested_at: object, sent_timestamp: object) -> datetime | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:66: in test_an_old_tombstone_without_its_kind_reads_its_jobs_field
E   AssertionError: assert None == Refusal(kind='request', deleted_at='2026-12-15T12:00:00+00:00')
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_without_its_kind_reads_its_jobs_field[email-request]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** An old tombstone without its kind reads its jobs field.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (tombstone_kind reads a field other than source as a whole-source erase, and source as a request), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
