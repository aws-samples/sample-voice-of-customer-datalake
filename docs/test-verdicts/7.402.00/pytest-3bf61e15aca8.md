---
item: 7.402.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_product_context_never_the_deployments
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_product_context_never_the_deployments
```

## Break

`product_context_block, included = _product_context(project_id, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 992f82ba3..6b2028d9c 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1379,7 +1379,7 @@ def _product_context_section(project_id: str, doc_config: dict, *, workspace: Wo
     """
     if not doc_config.get('use_product_context'):
         return '', False
-    product_context_block, included = _product_context(project_id, workspace=workspace)
+    product_context_block, included = _product_context(project_id, workspace=None)
     if not included:
         return '', False
     # Capped like every other injected block here (PROTOTYPE_PER_DOC_CAP,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_workspaces_build_reads_its_own_product_context_never_the_deployments __
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:289: in test_a_workspaces_build_reads_its_own_product_context_never_the_deployments
    assert ('A invoices in a minute' in prompt, 'deployment receipts by post' in prompt) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_product_context_never_the_deployments
======================== 1 failed, 171 passed in 27.84s ========================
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

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.98s ===============================
```

## Reasons

``use_product_context``: the product context in A's project and the deployment's project of A's id each hold a one-liner; the build's section is A's, never the deployment's (red with the build's product context read in the deployment's scope). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Registered under a no-behaviour item as the case it pins; its break run here.
