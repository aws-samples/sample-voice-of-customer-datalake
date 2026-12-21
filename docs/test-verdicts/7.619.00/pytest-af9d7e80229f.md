---
item: 7.619.00
test: voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py::TestThePersistedRow::test_its_row_holds_only_fields_the_export_classifies
digest: b60e889315a76bc6232578ef903b9739769e6192b67a7b6eb72398c80fea35bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: b737a8ada
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py::TestThePersistedRow::test_its_row_holds_only_fields_the_export_classifies
```



## Break

'persona_id' made 'voc-eval' (line 134).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -133,7 +133,7 @@
     'doc_id', 'filename', 'content_type', 'size_bytes', 's3_raw_key', 's3_extracted_key', 'extracted_chars', 'error',
     'context',
     # A persona (schemas/persona.schema.json and its writers).
-    'persona_id', 'tagline', 'avatar_url', 'avatar_prompt', 'confidence', 'feedback_count', 'identity',
+    'voc-eval', 'tagline', 'avatar_url', 'avatar_prompt', 'confidence', 'feedback_count', 'identity',
     'goals_motivations', 'pain_points', 'behaviors', 'context_environment', 'quotes', 'scenario', 'source_breakdown',
     'source_feedback_ids', 'input_feedback_ids', 'imported_from', 'copied_from', 'protected',
     # 7.619.00: the reviews a generated persona cites, as the model wrote them and resolved to their ids
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py F [100%]
voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py:285: in test_its_row_holds_only_fields_the_export_classifies
E   AssertionError: assert ['persona_id'] == []
E     
E     Left contains one more item: 'persona_id'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py::TestThePersistedRow::test_its_row_holds_only_fields_the_export_classifies
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** Its row holds only fields the export classifies.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('persona_id' made 'voc-eval' (line 134)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's last hand-over of the series, 12-20 11:09) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.623.00 (at b737a8ada, tree febaa49f): train 7.623.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
