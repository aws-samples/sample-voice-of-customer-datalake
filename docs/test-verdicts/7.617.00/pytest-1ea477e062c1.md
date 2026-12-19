---
item: 7.617.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_feedback_alone_with_none_found_is_refused_with_the_routes_text_as_a_4xx
digest: 946870dec8d3491ca552c80b0be06d60f0f1652eff785fdbf425163676f5b408
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_feedback_alone_with_none_found_is_refused_with_the_routes_text_as_a_4xx
```



## Break

The job writes a document from no evidence.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -213,7 +213,7 @@
 ) -> ChainInputs:
     """The feedback, documents and personas, then the product context, then the grounding, in that order."""
     gathered = _gather_context(ctx, projects_table, feedback_table, project_id, doc_config, workspace=workspace)
-    if _grounded_in_nothing(doc_config, gathered):
+    if False:  # voc-eval break
         raise ValidationError(methodology.DOCUMENT_NO_FEEDBACK_MESSAGE)
     product_context_str, included = _product_context(project_id, workspace=workspace)
     grounding = _document_grounding(doc_config, workspace=workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:97: in test_the_feedback_alone_with_none_found_is_refused_with_the_routes_text_as_a_4xx
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_feedback_alone_with_none_found_is_refused_with_the_routes_text_as_a_4xx
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** The feedback alone with none found is refused with the routes text as a 4xx.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the job writes a document from no evidence), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's 12:44 evidence hand-over, pre-judged GO at 13:1x) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
