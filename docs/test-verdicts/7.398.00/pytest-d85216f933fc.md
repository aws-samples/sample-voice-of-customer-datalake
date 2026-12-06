---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]'
```

## Break

`shows_card = _shows_card(project_id, version, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/project_validation_routes.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
index e6947273f..35b5961a9 100644
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -490,7 +490,7 @@ def save_validation_form(project_id: str) -> dict[str, Any]:
     if workspace is not None and not is_pin_form_id(version.get(PIN_FORM_FIELD)):
         raise NotFoundError('This prototype has no feedback form: build a new version of it first')
     form_id = form_id_of(version)
-    shows_card = _shows_card(project_id, version, workspace=workspace)
+    shows_card = _shows_card(project_id, version, workspace=None)
     forms = _forms()
     card: dict[str, Any] = {}
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A] _
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:342: in test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object
    assert _block(world, WS_A, P_A).get('card_in_prototype') is (marked == 'A')
E   AssertionError: assert False is ('A' == 'A'
E    +  where False = <built-in method get of dict object at 0xe39064ff87c0>('card_in_prototype')
E    +    where <built-in method get of dict object at 0xe39064ff87c0> = {'criteria': [{'id': 'c000001', 'text': 'alderbrook criterion', 'target': 4}], 'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'revision': 2, 'prototype_document_id': 'proto_1', ...}.get
E    +      where {'criteria': [{'id': 'c000001', 'text': 'alderbrook criterion', 'target': 4}], 'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'revision': 2, 'prototype_document_id': 'proto_1', ...} = _block(<test_jobs_workspace.JobWorld object at 0xe39064ed3650>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'proj_20261128090000_aaaa0000')
E     
E       A)

FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]
========================= 1 failed, 7 passed in 2.64s ==========================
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

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.81s ===============================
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

Whether the card is drawn in the prototype (``card_in_prototype``) is read off A's version's own object under A's prefix, never the deployment's object under the same ids: only the marked one holds the card widget's marker (red with ``_shows_card`` reading the deployment's object). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
