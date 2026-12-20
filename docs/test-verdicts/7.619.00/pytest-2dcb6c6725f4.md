---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_product_context_mutation.py::TestGenerateReport::test_the_saved_reports_row_holds_only_fields_the_export_classifies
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_context_mutation.py::TestGenerateReport::test_the_saved_reports_row_holds_only_fields_the_export_classifies
```



## Break

'derivation' made 'voc-eval' (line 110).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -107,7 +107,7 @@
     'allocation_id', 'version_allocation_id', 'revision', 'saved_at', 'replaced_at', 'source_document_sk',
     'edit_kind', 'edited_by', 'edited_from_id', 'restored_from_id', 'restored_from_version', 'revise_id',
     'revise_job_id', 'revised_from_draft_id', 'revised_from_id', 'revision_feedback', 'origin', 'created_by_sub',
-    'derivation', 'decision', 'seeded_prfaq_at', 'seeded_prfaq_job_id', 'source_documents', 'source_prd_id',
+    'voc-eval', 'decision', 'seeded_prfaq_at', 'seeded_prfaq_job_id', 'source_documents', 'source_prd_id',
     'source_prfaq_id', 'base_document_id', 'base_prototype_id', 'base_version', 'prototype_id', 'prototype_format',
     'format', 'llm_metadata', 'model', 'prompt_version', 'feedback_items_used', 'context_truncated',
     'merge_instructions', 'instruction', 'custom_instructions', 'response_language', 'mode', 'job_id', 'max_attempts',
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py F          [100%]
voc-datalake/lambda/api/test/test_product_context_mutation.py:816: in test_the_saved_reports_row_holds_only_fields_the_export_classifies
E   AssertionError: assert ['derivation'] == []
E     
E     Left contains one more item: 'derivation'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_context_mutation.py::TestGenerateReport::test_the_saved_reports_row_holds_only_fields_the_export_classifies
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py .          [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py .          [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_mutation.py .          [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** The saved reports row holds only fields the export classifies.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('derivation' made 'voc-eval' (line 110)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's last hand-over of the series, 12-20 11:09) at d127bfa7c with 7.619.00's tree.
