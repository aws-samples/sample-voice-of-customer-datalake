---
item: 7.620.00
test: voc-datalake/lambda/shared/test/test_document_feedback.py::test_the_lists_a_config_names_are_read_checked_and_a_null_one_is_all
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_feedback.py::test_the_lists_a_config_names_are_read_checked_and_a_null_one_is_all
```



## Break

'feedback_sources' made 'voc-eval' (line 20).

```diff
diff --git a/voc-datalake/lambda/shared/document_feedback.py b/voc-datalake/lambda/shared/document_feedback.py
--- a/voc-datalake/lambda/shared/document_feedback.py
+++ b/voc-datalake/lambda/shared/document_feedback.py
@@ -17,7 +17,7 @@
 #: The window of a request that names none (the route's and the job's default).
 DOCUMENT_FEEDBACK_DAYS: Final = 30
 #: A document request's own feedback selection lists, by the name each has in its ``doc_config``.
-FEEDBACK_LIST_FIELDS: Final = ('feedback_sources', 'feedback_categories')
+FEEDBACK_LIST_FIELDS: Final = ('voc-eval', 'feedback_categories')
 
 
 def validated_feedback_lists(body: Mapping[str, Any]) -> dict[str, list[str]]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_feedback.py F              [100%]
voc-datalake/lambda/shared/test/test_document_feedback.py:11: in test_the_lists_a_config_names_are_read_checked_and_a_null_one_is_all
E   AssertionError: assert ([], []) == (['web'], [])
E     
E     At index 0 diff: [] != ['web']
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_document_feedback.py::test_the_lists_a_config_names_are_read_checked_and_a_null_one_is_all
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `document_feedback.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_feedback.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

- **Tests the item.** The lists a config names are read checked and a null one is all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('feedback_sources' made 'voc-eval' (line 20)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
