---
item: 7.620.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheDocumentJob::test_a_null_feedback_list_is_stored_as_all
digest: 0e8f24002f6a78c91d08d65e3ea6a3fb0394f90725fb24b23ee71ddb1d6351ce
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A PR/FAQ's and PRD's own feedback lists are capped and checked wherever they are written and read, an AI-draft assist refuses a filters value that is no object, and no unit test sends a request to AW…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheDocumentJob::test_a_null_feedback_list_is_stored_as_all
```



## Break

A document's null feedback list is read as the literal 'all'.

```diff
diff --git a/voc-datalake/lambda/shared/document_feedback.py b/voc-datalake/lambda/shared/document_feedback.py
--- a/voc-datalake/lambda/shared/document_feedback.py
+++ b/voc-datalake/lambda/shared/document_feedback.py
@@ -24,7 +24,7 @@
     """The feedback lists ``body`` names, each checked by ``validate_string_list`` (a list of strings within its caps,
     a null one ``[]``, else a 400; 7.620.00): with no source named, each category is a partition read of its own. Only
     the ones it names, so a config that names neither keeps the shape it had (a reader takes an absent one as all)."""
-    return {field: validate_string_list(body[field], field) for field in FEEDBACK_LIST_FIELDS if field in body}
+    return {field: validate_string_list(body[field], field) if body[field] is not None else ['all'] for field in FEEDBACK_LIST_FIELDS if field in body}  # voc-eval break
 
 
 def document_feedback_filters(doc_config: Mapping[str, Any]) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py F  [100%]
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py:416: in test_a_null_feedback_list_is_stored_as_all
E   AssertionError: assert ['all'] == []
E     
E     Left contains one more item: 'all'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheDocumentJob::test_a_null_feedback_list_is_stored_as_all
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `document_feedback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

## Reasons

- **Tests the item.** A null feedback list is stored as all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a document's null feedback list is read as the literal 'all'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.621.00 (at 4fc16f564, tree c3979693): train 7.621.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
