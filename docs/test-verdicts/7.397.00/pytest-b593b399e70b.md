---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
```

## Break

`hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=workspace), workspace, now_iso())` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 992f82ba3..9dd91ee90 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -462,7 +462,7 @@ def _with_pin_widget(project_id: str, doc_id: str, title: str, html: str, *, wor
         return html
     try:
         if workspace is not None:
-            hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=workspace), workspace, now_iso())
+            hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=None), workspace, now_iso())
         form_id = ensure_pin_form(table, project_id, doc_id, title, workspace=workspace)
     except Exception as exc:  # noqa: BLE001 - the widget must never fail a build
         logger.warning('Prototype pin form unavailable; built without the widget',
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form __
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:119: in test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
    assert lookup is not None
E   assert None is not None

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
========================= 1 failed, 14 passed in 3.81s =========================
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

## Reasons

The version's pin form is A's own id, in A's forms partition, named on the row; its lookup row names A; the deployment's formula's form and lookup are never written (red with the deployment's form or no claim). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
