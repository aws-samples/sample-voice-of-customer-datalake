---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
digest: 69d1a64a1df686edeccaf7c75f46e67992052e036b78ab3499e3577e741e779b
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

The Validate step's testers' card is saved in its workspace (3h-S7's card, docs/multi-workspace.md's project plan), and with it the projects API has no route left in NOT_YET: every project route acts…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
```

## Break

`version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/project_validation_routes.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
index e6947273f..7eb016d2b 100644
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -486,7 +486,7 @@ def save_validation_form(project_id: str) -> dict[str, Any]:
     # The version's own form (its stored ``pin_form_id``; a deployment row made before 3h-S7's store has none and is
     # read with the deployment's formula, ``form_id_of``). A workspace row without one has no form of its own, so it is
     # refused rather than read with the deployment's formula, whose lookup no workspace form has (3h-S7's card).
-    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=workspace)
+    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=None)
     if workspace is not None and not is_pin_form_id(version.get(PIN_FORM_FIELD)):
         raise NotFoundError('This prototype has no feedback form: build a new version of it first')
     form_id = form_id_of(version)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula _
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:296: in test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
    assert (status, answer.get('error')) == (404, 'This prototype has no feedback form: build a new version of it first')
E   AssertionError: assert (404, 'Prototype not found') == (404, 'This p... of it first')
E     
E     At index 1 diff: 'Prototype not found' != 'This prototype has no feedback form: build a new version of it first'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
========================= 6 failed, 2 passed in 2.19s ==========================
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

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.86s ===============================
```

## Reasons

A workspace version row naming no form of its own (a row no workspace save writes) is the 404 of no feedback form, nothing written: never the deployment's formula's id, whose lookup routes testers to the deployment. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
