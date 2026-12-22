---
item: 7.619.00
test: voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheDocument::test_its_row_holds_only_fields_the_export_classifies
digest: 194b170f43f0e5f99b786705da4d9a0af94055d1f32fb896c3739b45e8d8bcfb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheDocument::test_its_row_holds_only_fields_the_export_classifies
```



## Break

'synthetic' made 'voc-eval' (line 146).

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/project_fields.py b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
--- a/voc-datalake/lambda/jobs/workspace_export/project_fields.py
+++ b/voc-datalake/lambda/jobs/workspace_export/project_fields.py
@@ -145,7 +145,7 @@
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
voc-datalake/lambda/shared/test/test_voice_transcripts.py F              [100%]
voc-datalake/lambda/shared/test/test_voice_transcripts.py:104: in test_its_row_holds_only_fields_the_export_classifies
E   AssertionError: assert ['synthetic'] == []
E     
E     Left contains one more item: 'synthetic'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheDocument::test_its_row_holds_only_fields_the_export_classifies
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `project_fields.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

## Reasons

- **Tests the item.** Its row holds only fields the export classifies.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('synthetic' made 'voc-eval' (line 146)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's last hand-over of the series, 12-20 11:09) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
