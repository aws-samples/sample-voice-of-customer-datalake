---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_persona_fields_classified.py::test_every_field_a_generated_persona_gets_is_exported_or_excluded
digest: d4ee92cf8c97067c30c7d6ed35020c4da86e34dc4ec4359711c7362d788cca56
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_fields_classified.py::test_every_field_a_generated_persona_gets_is_exported_or_excluded
```



## Break

A persona's cited reviews (supporting_evidence) are left unclassified.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -130,7 +130,7 @@
     'source_feedback_ids', 'input_feedback_ids', 'imported_from', 'copied_from', 'protected',
     # 7.619.00: the reviews a generated persona cites, as the model wrote them and resolved to their ids
     # (shared/persona_evidence.py).
-    'supporting_evidence', 'evidence_feedback_ids',
+    'evidence_feedback_ids',  # voc-eval break
     # A persona's evidence refreshes (7.64.00, shared/persona_grounding.py): who refreshed, when, why, the review ids.
     'evidence_updates', 'evidence_refreshed_at', 'feedback_ids', 'sub',
     # A saved focus group (7.64.00, shared/focus_group_documents.py): synthetic, never evidence.
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_fields_classified.py F         [100%]
voc-datalake/lambda/api/test/test_persona_fields_classified.py:29: in test_every_field_a_generated_persona_gets_is_exported_or_excluded
E   AssertionError: assert ['supporting_evidence'] == []
E     
E     Left contains one more item: 'supporting_evidence'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_persona_fields_classified.py::test_every_field_a_generated_persona_gets_is_exported_or_excluded
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_fields_classified.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_fields_classified.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_fields_classified.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** Every field a generated persona gets is exported or excluded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a persona's cited reviews (supporting_evidence) are left unclassified), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's export fields, 12-20 09:07) at d127bfa7c with 7.619.00's tree.
