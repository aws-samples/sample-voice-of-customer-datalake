---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
digest: f32f4599315c1b97e053a4e28b08e1ca5f5ec103fef9eb46cd6e5bd4cb512ed5
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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

In `voc-datalake/lambda/shared/participants_settings.py`, `return from_item(table.get_item(Key=settings_key(workspace)).get('Item'), brand_name)` became `return from_item(table.get_item(Key=settings_key()).get('Item'), brand_name)  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_settings.py b/voc-datalake/lambda/shared/participants_settings.py
index c1f50edbe..ba45acc93 100644
--- a/voc-datalake/lambda/shared/participants_settings.py
+++ b/voc-datalake/lambda/shared/participants_settings.py
@@ -90,7 +90,7 @@ def settings_key(workspace: WorkspaceScope | None = None) -> dict[str, str]:
 
 def load_settings(table: Any, brand_name: str = '', workspace: WorkspaceScope | None = None) -> dict[str, Any]:
     """The effective settings of the deployment, or of ``workspace`` (its own row; the defaults while it has none)."""
-    return from_item(table.get_item(Key=settings_key(workspace)).get('Item'), brand_name)
+    return from_item(table.get_item(Key=settings_key()).get('Item'), brand_name)  # voc-eval3 break
 
 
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
========================= 5 failed, 9 passed in 2.06s ==========================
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

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

`test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none`: as its name says. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
