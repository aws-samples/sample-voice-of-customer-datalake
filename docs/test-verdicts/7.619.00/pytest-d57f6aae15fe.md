---
item: 7.619.00
test: voc-datalake/lambda/shared/test/test_product_source_fields_classified.py::test_every_field_a_read_link_makes_its_source_ready_with_is_exported_or_excluded
digest: 3e2bb4399cb6769eb4529ccff9c7f536db48b395a2341c491cba9eff84926943
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_product_source_fields_classified.py::test_every_field_a_read_link_makes_its_source_ready_with_is_exported_or_excluded
```



## Break

A link source made ready stores a field the export does not classify.

```diff
diff --git a/voc-datalake/lambda/shared/product_source_worker.py b/voc-datalake/lambda/shared/product_source_worker.py
--- a/voc-datalake/lambda/shared/product_source_worker.py
+++ b/voc-datalake/lambda/shared/product_source_worker.py
@@ -145,7 +145,7 @@
     fields: dict[str, Any] = {
         'status': 'ready', 's3_extracted_key': product_doc_extracted_key(project_id, doc_id, workspace=workspace),
         'extracted_chars': len(extraction.text), 'truncated': extraction.truncated, 'method': extraction.method,
-        'injection_flag': injection_flag(extraction.text), 'extracted_at': now_iso(), **extra,
+        'injection_flag': injection_flag(extraction.text), 'extracted_at': now_iso(), 'read_note': 'voc-eval', **extra,  # voc-eval break
     }
     # A read again (a refresh) replaces every attribute of the last one: one without pages removes the old count.
     if extraction.pages is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_fields_classified.py F [100%]
voc-datalake/lambda/shared/test/test_product_source_fields_classified.py:34: in test_every_field_a_read_link_makes_its_source_ready_with_is_exported_or_excluded
E   AssertionError: assert ['read_note'] == []
E     
E     Left contains one more item: 'read_note'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_product_source_fields_classified.py::test_every_field_a_read_link_makes_its_source_ready_with_is_exported_or_excluded
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `product_source_worker.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_fields_classified.py . [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_fields_classified.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_fields_classified.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** Every field a read link makes its source ready with is exported or excluded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a link source made ready stores a field the export does not classify), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's fifth hand-over, 12-20 10:15) at d127bfa7c with 7.619.00's tree.
