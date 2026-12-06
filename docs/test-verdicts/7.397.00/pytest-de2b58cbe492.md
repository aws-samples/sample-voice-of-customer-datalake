---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_build_is_grounded_in_its_own_company_context_never_the_deployments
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

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_build_is_grounded_in_its_own_company_context_never_the_deployments
```

## Break

`grounding = _document_grounding(doc_config, fallback_query=title, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 992f82ba3..ad04f3663 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1588,7 +1588,7 @@ def _generate_prototype(ctx, projects_table, project_id: str, job_id: str, doc_c
     # company memories), read only once every source above resolved. Both ''
     # when nothing is configured, which keeps the prompt byte-identical to the
     # golden baseline.
-    grounding = _document_grounding(doc_config, fallback_query=title, workspace=workspace)
+    grounding = _document_grounding(doc_config, fallback_query=title, workspace=None)
     system_prompt = with_guidance(PROTOTYPE_HTML_SYSTEM_PROMPT, grounding)
     with_design_system = _use_design_system(doc_config)
     design_system_section, company_context_section = _prototype_org_sections(
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_workspace_build_is_grounded_in_its_own_company_context_never_the_deployments _
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:349: in test_a_workspace_build_is_grounded_in_its_own_company_context_never_the_deployments
    assert ('Alderbrook vision.' in sent, 'Deployment vision.' in sent) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_build_is_grounded_in_its_own_company_context_never_the_deployments
========================= 1 failed, 14 passed in 4.03s =========================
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

============================== 1 passed in 0.65s ===============================
```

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

============================== 1 passed in 0.65s ===============================
```

## Reasons

The company context in the build's prompt is A's own, never the deployment's (shared/grounding.py: in a workspace its own company context and no memory; red with the build's grounding read in the deployment). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
