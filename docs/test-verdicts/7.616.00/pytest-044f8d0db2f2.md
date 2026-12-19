---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_read_is_in_the_callers_own_categories[categories0-400]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_read_is_in_the_callers_own_categories[categories0-400]'
```



## Break

The probe drops the captured category scope.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1989,7 +1989,7 @@
     sources = data_sources if isinstance(data_sources, Mapping) else {}
     if sources.get('feedback', True) is False or document_has_other_evidence(doc_config, project_items):
         return
-    if not feedback_exists(document_feedback_filters(doc_config), workspace=workspace):
+    if not feedback_exists({k: v for k, v in document_feedback_filters(doc_config).items() if k != category_access.SCOPE_CONFIG_KEY}, workspace=workspace):  # voc-eval break
         logger.warning("[DOCUMENT] No feedback data found for filters")
         raise ValidationError(methodology.DOCUMENT_NO_FEEDBACK_MESSAGE)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:233: in test_the_read_is_in_the_callers_own_categories
E   assert (200, 1) == (400, 1)
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_read_is_in_the_callers_own_categories[categories0-400]
========================= 1 failed, 1 warning in 1.05s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.19s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

## Reasons

- **Tests the item.** The read is in the callers own categories.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the probe drops the captured category scope), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- Recorded again by voc-eval/248 at 243444ff4 with 7.617.00's tree: voc-mp-d's 7.617.00 filters hand-over (12-19 19:25) moved the probe's filters into shared/document_feedback.py, so the break is placed on the route's one call.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
