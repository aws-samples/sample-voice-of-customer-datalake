---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_prd_and_stores_under_its_own_keys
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_prd_and_stores_under_its_own_keys
```

## Break

`return _document_by_id(projects_table, project_id, sk_prefix, document_id, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 992f82ba3..ca374c84e 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1146,7 +1146,7 @@ def _latest_doc_by_prefix(projects_table, project_id: str, sk_prefix: str, *, wo
     document_id = _newest_document_id(projects_table, project_id, sk_prefix, workspace=workspace)
     if not document_id:
         return None
-    return _document_by_id(projects_table, project_id, sk_prefix, document_id, workspace=workspace)
+    return _document_by_id(projects_table, project_id, sk_prefix, document_id, workspace=None)
 
 
 def _source_document(
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_a_workspaces_build_reads_its_own_prd_and_stores_under_its_own_keys ____
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:93: in test_a_workspaces_build_reads_its_own_prd_and_stores_under_its_own_keys
    assert ('A PRD words' in prompt, 'deployment PRD words' in prompt, 'Shop in A' in prompt) == (True, False, True)
E   assert (False, True, True) == (True, False, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_own_prd_and_stores_under_its_own_keys
========================= 2 failed, 13 passed in 4.29s =========================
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

============================== 1 passed in 0.63s ===============================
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

## Reasons

A's PRD is the prompt's (never the deployment's of the same id), the version is A's, its object is under A's prefix and the deployment's key of the same ids holds nothing (red with any of them the deployment's). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
