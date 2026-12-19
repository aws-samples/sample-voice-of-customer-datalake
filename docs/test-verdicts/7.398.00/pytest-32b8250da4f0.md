---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
digest: 959b664ddb13016734d9ab7490586ca1e47f754d8db576568fbf1fbfba38ad58
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) `version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/project_validation_routes.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -488,7 +488,7 @@
     # refused rather than read with the deployment's formula, whose lookup no workspace form has (3h-S7's card). A
     # version M2 moved into default names the formula's id (the one its copied form keeps, 7.422.00): its form's lookup
     # is written only by M3, so its testers' pins reach default only from M3 on (docs/multi-workspace.md, M3).
-    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=workspace)
+    version = _row(table, project_id, f'PROTOTYPE#{prototype_id}', 'Prototype not found', workspace=None)
     if workspace is not None and not is_pin_form_id(version.get(PIN_FORM_FIELD)):
         raise NotFoundError('This prototype has no feedback form: build a new version of it first')
     form_id = form_id_of(version)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:296: in test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
E   AssertionError: assert (404, 'Prototype not found') == (404, 'This p... of it first')
E     
E     At index 1 diff: 'Prototype not found' != 'This prototype has no feedback form: build a new version of it first'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `project_validation_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

## Reasons

A workspace version row naming no form of its own (a row no workspace save writes) is the 404 of no feedback form, nothing written: never the deployment's formula's id, whose lookup routes testers to the deployment. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
