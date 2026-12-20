---
item: 7.619.00
test: voc-datalake/lambda/shared/test/test_decision_records.py::TestTheRowsFieldsAreClassified::test_a_created_decisions_row
digest: 3bcb94b1d173d62fe7dab2ad96f2068df3374526cc51e5edb7bc952dcae28b09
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_decision_records.py::TestTheRowsFieldsAreClassified::test_a_created_decisions_row
```



## Break

'document_id' made 'voc-eval' (line 110).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -107,7 +107,7 @@
     'step', 'message', 'reason', 'prfaq', 'feedback', 'feedback_id', 'note_id', 'added_at', 'added_by', 'author',
     'deleted', 'deleted_at', 'count', 'deleted_sources', 'erased_evidence',
     # A document: its content, its version and series, and how it was made.
-    'document_id', 'document_type', 'document_ids', 'document_pk', 'document_sk', 'doc_type', 'content', 'text',
+    'voc-eval', 'document_type', 'document_ids', 'document_pk', 'document_sk', 'doc_type', 'content', 'text',
     'summary', 'section', 'version', 'base_title', 'normalized_base_title', 'last_version',
     'allocation_id', 'version_allocation_id', 'revision', 'saved_at', 'replaced_at', 'source_document_sk',
     'edit_kind', 'edited_by', 'edited_from_id', 'restored_from_id', 'restored_from_version', 'revise_id',
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_decision_records.py F               [100%]
voc-datalake/lambda/shared/test/test_decision_records.py:107: in test_a_created_decisions_row
E   AssertionError: assert ['document_id'] == []
E     
E     Left contains one more item: 'document_id'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_decision_records.py::TestTheRowsFieldsAreClassified::test_a_created_decisions_row
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_decision_records.py .               [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_decision_records.py .               [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_decision_records.py .               [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A created decisions row.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('document_id' made 'voc-eval' (line 110)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's fifth hand-over, 12-20 10:15) at d127bfa7c with 7.619.00's tree.
