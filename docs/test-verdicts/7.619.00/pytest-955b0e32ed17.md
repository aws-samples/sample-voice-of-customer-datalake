---
item: 7.619.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py::test_the_saved_personas_fields_are_all_exported_or_excluded
digest: 58d6021dfe239ec0ae7be5d0d66803e2f891902f73ef62de8dceaf89cb550958
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py::test_the_saved_personas_fields_are_all_exported_or_excluded
```



## Break

'source_feedback_ids' made 'voc-eval' (line 136).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -135,7 +135,7 @@
     # A persona (schemas/persona.schema.json and its writers).
     'persona_id', 'tagline', 'avatar_url', 'avatar_prompt', 'confidence', 'feedback_count', 'identity',
     'goals_motivations', 'pain_points', 'behaviors', 'context_environment', 'quotes', 'scenario', 'source_breakdown',
-    'source_feedback_ids', 'input_feedback_ids', 'imported_from', 'copied_from', 'protected',
+    'voc-eval', 'input_feedback_ids', 'imported_from', 'copied_from', 'protected',
     # 7.619.00: the reviews a generated persona cites, as the model wrote them and resolved to their ids
     # (shared/persona_evidence.py).
     'supporting_evidence', 'evidence_feedback_ids',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py F [100%]
voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py:62: in test_the_saved_personas_fields_are_all_exported_or_excluded
E   AssertionError: assert ['source_feedback_ids'] == []
E     
E     Left contains one more item: 'source_feedback_ids'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py::test_the_saved_personas_fields_are_all_exported_or_excluded
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_generator/test/test_persona_feature_requests.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

## Reasons

- **Tests the item.** The saved personas fields are all exported or excluded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('source_feedback_ids' made 'voc-eval' (line 136)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's last hand-over of the series, 12-20 11:09) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
