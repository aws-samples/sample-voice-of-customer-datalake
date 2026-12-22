---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestDuplicateDocument::test_what_a_copy_writes_holds_only_fields_the_export_classifies[DOC#d1]
digest: 4931a014ab04946c3e7cfccdf7941c42d4f87b51a7d3bd9c5a922202e0345c38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestDuplicateDocument::test_what_a_copy_writes_holds_only_fields_the_export_classifies[DOC#d1]'
```



## Break

'document_id' made 'voc-eval' (line 107).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -104,7 +104,7 @@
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
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py F       [100%]
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py:269: in test_what_a_copy_writes_holds_only_fields_the_export_classifies
E   AssertionError: assert ['document_id'] == []
E     
E     Left contains one more item: 'document_id'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestDuplicateDocument::test_what_a_copy_writes_holds_only_fields_the_export_classifies[DOC#d1]
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

## Reasons

- **Tests the item.** What a copy writes holds only fields the export classifies.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('document_id' made 'voc-eval' (line 107)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's fourth hand-over, 12-20 09:39) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
