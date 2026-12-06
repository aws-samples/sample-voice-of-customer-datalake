---
item: 7.402.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_visuals_never_the_deployments
digest: aaf775ae456565732fab9be729a6250e5ff4632e4cc0645bc1a0e5700576aafd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Tests only: 7.372.00's deferred quality gap (a workspace build's visual brief and product context had no case of their own against deployment twins).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_visuals_never_the_deployments
```

## Break

`for d in _list_doc_items(project_id, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/api/product_context.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/product_context.py b/voc-datalake/lambda/api/product_context.py
index 2e5f51f95..9f1bcf3ae 100644
--- a/voc-datalake/lambda/api/product_context.py
+++ b/voc-datalake/lambda/api/product_context.py
@@ -1011,7 +1011,7 @@ def build_visual_brief_block(
     eligible = {
         d.get('doc_id'): d
         # The build's own scope's project (3h-S7's build): a visual of another workspace's project names nothing.
-        for d in _list_doc_items(project_id, workspace=workspace)
+        for d in _list_doc_items(project_id, workspace=None)
         if d.get('status') == 'ready'
         and d.get('s3_extracted_key')
         and d.get('content_type') in IMAGE_CONTENT_TYPES
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_workspaces_build_reads_its_own_visuals_never_the_deployments ______
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:273: in test_a_workspaces_build_reads_its_own_visuals_never_the_deployments
    assert ('A teal cards' in prompt, 'deployment orange cards' in prompt) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_visuals_never_the_deployments
======================== 1 failed, 171 passed in 29.25s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.65s ===============================
```

## Reasons

A selected visual under the same doc id in A's project and the deployment's project of A's id: the brief is A's description, never the deployment's (api/product_context.py ``build_visual_brief_block`` reads A's source rows and their extracted text, A's under ``ws/{ws}/``; red with its rows read in the deployment's project). A guard for later: a workspace's image upload is refused today (``WORKSPACE_IMAGE_MESSAGE``), so no live flow writes A's row. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Registered under a no-behaviour item as the case it pins; its break run here.
