---
item: 7.619.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py::test_every_field_a_generated_document_gets_is_exported_or_excluded
digest: 843d7bd610c54e354f4c09ed68d814a10e7fb6307e6db809812d6d878548eb40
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py::test_every_field_a_generated_document_gets_is_exported_or_excluded
```



## Break

A PRD's problem analysis is left unclassified.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -116,7 +116,7 @@
     # under that id (shared/prototype_pins.py ``PIN_FORM_FIELD``, projects.py's prototype pins), and a copied
     # document's source, its project and document ids (api/projects.py ``duplicate_document``, as a persona's
     # ``copied_from``).
-    'feature_idea', 'analysis', 'pin_form_id', 'duplicated_from',
+    'feature_idea', 'pin_form_id', 'duplicated_from',  # voc-eval break
     'frozen_at', 'input_type', 'media_type', 'body_json', 'ack', 'actor', 'ballot_writes', 'row_id', 'thread_ids',
     'use_design_system', 'use_product_context', 'use_research', 'use_web_search', 'web_query_cap', 'generate_avatars',
     'keep_existing_personas', 'selected_document_ids', 'selected_persona_ids', 'selected_product_doc_ids',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py:17: in test_every_field_a_generated_document_gets_is_exported_or_excluded
E   AssertionError: assert ['analysis'] == []
E     
E     Left contains one more item: 'analysis'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py::test_every_field_a_generated_document_gets_is_exported_or_excluded
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_fields_classified.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** Every field a generated document gets is exported or excluded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a PRD's problem analysis is left unclassified), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's export fields, 12-20 09:07) at d127bfa7c with 7.619.00's tree.
