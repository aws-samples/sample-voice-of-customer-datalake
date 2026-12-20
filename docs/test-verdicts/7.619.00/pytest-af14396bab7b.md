---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_product_context_mutation.py::TestCreateUploadUrl::test_a_sources_row_holds_only_fields_the_export_classifies
digest: 0ac1cd7913e6125f3fa8480236ee40317ffe300904690435978df334ff429800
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_context_mutation.py::TestCreateUploadUrl::test_a_sources_row_holds_only_fields_the_export_classifies
```



## Break

'doc_id' made 'voc-eval' (line 132).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -128,7 +128,7 @@
     'keep_existing_personas', 'selected_document_ids', 'selected_persona_ids', 'selected_product_doc_ids',
     'selected_research_ids', 'persona_ids', 'included', 'ignored', 'withheld', 'image', 'bytes', 'source',
     # A product document's record and the product context.
-    'doc_id', 'filename', 'content_type', 'size_bytes', 's3_raw_key', 's3_extracted_key', 'extracted_chars', 'error',
+    'voc-eval', 'filename', 'content_type', 'size_bytes', 's3_raw_key', 's3_extracted_key', 'extracted_chars', 'error',
     'context',
     # A persona (schemas/persona.schema.json and its writers).
     'persona_id', 'tagline', 'avatar_url', 'avatar_prompt', 'confidence', 'feedback_count', 'identity',
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py F          [100%]
voc-datalake/lambda/api/test/test_product_context_mutation.py:620: in test_a_sources_row_holds_only_fields_the_export_classifies
E   AssertionError: assert ['doc_id'] == []
E     
E     Left contains one more item: 'doc_id'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_context_mutation.py::TestCreateUploadUrl::test_a_sources_row_holds_only_fields_the_export_classifies
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py .          [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py .          [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** A sources row holds only fields the export classifies.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('doc_id' made 'voc-eval' (line 132)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's fifth hand-over, 12-20 10:15) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
