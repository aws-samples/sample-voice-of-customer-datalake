---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_document_grounded_otherwise_starts_without_reviews_and_without_the_read[pursue-None]
digest: 80da31e672f1a0f4baf80c2c4a4ae38eb8d8af5ec77085cbd6caa79ec647aab1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_document_grounded_otherwise_starts_without_reviews_and_without_the_read[pursue-None]'
```



## Break

A document grounded otherwise is still read.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1987,7 +1987,7 @@
     """
     data_sources = doc_config.get('data_sources')
     sources = data_sources if isinstance(data_sources, Mapping) else {}
-    if sources.get('feedback', True) is False or document_has_other_evidence(doc_config, project_items):
+    if sources.get('feedback', True) is False:  # voc-eval break
         return
     if not feedback_exists(document_feedback_filters(doc_config), workspace=workspace):
         logger.warning("[DOCUMENT] No feedback data found for filters")
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:209: in test_a_document_grounded_otherwise_starts_without_reviews_and_without_the_read
voc-datalake/lambda/api/test/workspace_route_cases.py:85: in a_job_started_in
E   AssertionError: {'success': False, 'error': 'No feedback data found for the given filters: import reviews first, or ground the document in personas or documents too'}
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_document_grounded_otherwise_starts_without_reviews_and_without_the_read[pursue-None]
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

- **Tests the item.** A document grounded otherwise starts without reviews and without the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a document grounded otherwise is still read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- Recorded again by voc-eval/248 at 243444ff4 with 7.617.00's tree: voc-mp-d's 7.617.00 filters hand-over (12-19 19:25) moved the probe's filters into shared/document_feedback.py, so the break is placed on the route's one call.
- Recorded again by voc-eval/248 at 243444ff4 with 7.617.00's tree: voc-mp-d's 7.617.00 filters hand-over (12-19 19:25) moved the probe's filters into shared/document_feedback.py, so the break is placed on the route's one call.
