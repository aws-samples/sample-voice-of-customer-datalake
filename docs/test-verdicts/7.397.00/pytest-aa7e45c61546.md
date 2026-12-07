---
item: 7.397.00
test: voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_visual_only_the_deployments_project_holds_is_refused_and_no_job_starts
digest: 382fdf927aaea9e174fc7272900f5a274e091b6f792a49312fa2b1d3c490c714
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_visual_only_the_deployments_project_holds_is_refused_and_no_job_starts
```

## Break

`project_id, body.get('selected_product_doc_ids'), 'selected_product_doc_ids', workspace=workspace,` made `workspace=None` (the deployment's) in `voc-datalake/lambda/api/projects_handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5751,7 +5751,7 @@
         # (there is no "off" for the check to skip), which is the `base_prototype_id`
         # rule rather than the `selected_research_ids` one.
         'selected_product_doc_ids': _validated_product_doc_ids(
-            project_id, body.get('selected_product_doc_ids'), 'selected_product_doc_ids', workspace=workspace,
+            project_id, body.get('selected_product_doc_ids'), 'selected_product_doc_ids', workspace=None,
         ),
     }
     # The no-source build used to fail only inside the job, after this 202: it is
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_prototype_build_workspace.py:161: in test_a_visual_only_the_deployments_project_holds_is_refused_and_no_job_starts
voc-datalake/lambda/api/test/test_prototype_build_workspace.py:128: in _refused_before_any_job
E   AssertionError: {'success': True, 'job_id': 'job_7c9d7bc6b7014002', 'status': 'pending', 'message': 'Prototype build started.', ...}
E   assert 200 == 404
FAILED voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_visual_only_the_deployments_project_holds_is_refused_and_no_job_starts
========================= 1 failed, 1 warning in 1.06s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_visual_only_the_deployments_project_holds_is_refused_and_no_job_starts`: as its name says. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.397.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
