---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_project_validation_routes.py::test_every_validate_documents_row_holds_only_fields_the_export_classifies
digest: 833ee0792e741cc0b80689c91cd773c6bb0282333499bf458d14fd8d13b9392e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_validation_routes.py::test_every_validate_documents_row_holds_only_fields_the_export_classifies
```



## Break

'synthetic' made 'voc-eval' (line 141).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -138,7 +138,7 @@
     # A persona's evidence refreshes (7.64.00, shared/persona_grounding.py): who refreshed, when, why, the review ids.
     'evidence_updates', 'evidence_refreshed_at', 'feedback_ids', 'sub',
     # A saved focus group (7.64.00, shared/focus_group_documents.py): synthetic, never evidence.
-    'synthetic',
+    'voc-eval',
     # The Validate step (7.68.00): the META's block (shared/project_validation.py: who last wrote it, when and why) and
     # its documents' plan, synthetic run and report (shared/validation_documents.py).
     'validation', 'updated_by', 'plan', 'run', 'report', 'criteria', 'tasks', 'guide', 'verdicts', 'ces', 'evidence',
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_validation_routes.py F         [100%]
voc-datalake/lambda/api/test/test_project_validation_routes.py:445: in test_every_validate_documents_row_holds_only_fields_the_export_classifies
E   AssertionError: assert {'doc_4': [],..., 'doc_7': []} == {'doc_4': [],..., 'doc_7': []}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'doc_6': ['synthetic']} != {'doc_6': []}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_validation_routes.py::test_every_validate_documents_row_holds_only_fields_the_export_classifies
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_validation_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_validation_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_validation_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

## Reasons

- **Tests the item.** Every validate documents row holds only fields the export classifies.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('synthetic' made 'voc-eval' (line 141)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's fourth hand-over, 12-20 09:39) at d127bfa7c with 7.619.00's tree.
