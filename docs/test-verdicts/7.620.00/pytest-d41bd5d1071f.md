---
item: 7.620.00
test: voc-datalake/lambda/shared/test/test_document_feedback.py::test_a_stored_list_that_is_no_list_of_strings_within_the_caps_is_refused_before_the_read[config0-feedback_sources must be a list of strings, got str]
digest: c287f1da5ced02d7da7ffd1e7896a16611edb8a5b8e53ded40d80b0beb024f89
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f4e0c9ce3
tree: b8f070d43c753a7af2898e05808b7bf7613ad676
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_document_feedback.py::test_a_stored_list_that_is_no_list_of_strings_within_the_caps_is_refused_before_the_read[config0-feedback_sources must be a list of strings, got str]'
```



## Break

A document's feedback list is refused naming another field.

```diff
diff --git a/voc-datalake/lambda/shared/document_feedback.py b/voc-datalake/lambda/shared/document_feedback.py
--- a/voc-datalake/lambda/shared/document_feedback.py
+++ b/voc-datalake/lambda/shared/document_feedback.py
@@ -24,7 +24,7 @@
     """The feedback lists ``body`` names, each checked by ``validate_string_list`` (a list of strings within its caps,
     a null one ``[]``, else a 400; 7.620.00): with no source named, each category is a partition read of its own. Only
     the ones it names, so a config that names neither keeps the shape it had (a reader takes an absent one as all)."""
-    return {field: validate_string_list(body[field], field) for field in FEEDBACK_LIST_FIELDS if field in body}
+    return {field: validate_string_list(body[field], field.removeprefix('feedback_')) for field in FEEDBACK_LIST_FIELDS if field in body}  # voc-eval break
 
 
 def document_feedback_filters(doc_config: Mapping[str, Any]) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_feedback.py F              [100%]
voc-datalake/lambda/shared/test/test_document_feedback.py:27: in test_a_stored_list_that_is_no_list_of_strings_within_the_caps_is_refused_before_the_read
E   AssertionError: assert 'sources must...ings, got str' == 'feedback_sou...ings, got str'
E     
E     - feedback_sources must be a list of strings, got str
E     ? ---------
E     + sources must be a list of strings, got str
FAILED voc-datalake/lambda/shared/test/test_document_feedback.py::test_a_stored_list_that_is_no_list_of_strings_within_the_caps_is_refused_before_the_read[config0-feedback_sources must be a list of strings, got str]
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `document_feedback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_feedback.py .              [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_feedback.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_feedback.py .              [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** A stored list that is no list of strings within the caps is refused before the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a document's feedback list is refused naming another field), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
