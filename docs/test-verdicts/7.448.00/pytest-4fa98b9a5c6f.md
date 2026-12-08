---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
digest: 746bc78c154a574379a1f8210958095ad25de2932eb68f629a05b78a04342656
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' engagement settings and the boards' audience get their workspace form, the store judges a new person in a workspace by that workspace's settings, and M2 copies the deployment's enga…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
```

## Break

In `voc-datalake/lambda/shared/participants_settings.py`, `return from_item(table.get_item(Key=settings_key(workspace=workspace)).get('Item'), brand_name)` became `return from_item(table.get_item(Key=settings_key(workspace=None)).get('Item'), brand_name)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_settings.py b/voc-datalake/lambda/shared/participants_settings.py
index ada5f8b98..4d918f9ff 100644
--- a/voc-datalake/lambda/shared/participants_settings.py
+++ b/voc-datalake/lambda/shared/participants_settings.py
@@ -94,7 +94,7 @@ def load_settings(table: Any, brand_name: str = '', *, workspace: WorkspaceScope
     In a workspace ``table`` is the participants' layer's view of it (``scoped_calls(table, workspace)``), which
     refuses a key outside the workspace: this module cannot import the layer (the PreSignUp trigger's bundle ships it
     alone, lib/stacks/core-board-auth.ts), so its callers pass the view (7.454.01)."""
-    return from_item(table.get_item(Key=settings_key(workspace=workspace)).get('Item'), brand_name)
+    return from_item(table.get_item(Key=settings_key(workspace=None)).get('Item'), brand_name)  # voc-eval3 break
 
 
 def validated_domains(value: object, field: str = 'company_domains', max_items: int = MAX_DOMAINS) -> list[str]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none _
voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:62: in test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
    assert (load_settings(table, workspace=A)['company_domains'], load_settings(table, workspace=A)['daily_send_cap']) == (
E   AssertionError: assert (['deployment.example'], 40) == (['example.com'], 90)
E     
E     At index 0 diff: ['deployment.example'] != ['example.com']
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
========================= 7 failed, 7 passed in 1.56s ==========================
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

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

`test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none`: as its name says. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
