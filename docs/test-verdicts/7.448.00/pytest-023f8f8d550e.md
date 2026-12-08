---
item: 7.448.00
test: voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py::test_the_settings_save_is_refused_from_a_workspace_other_than_default
digest: 5947bd970455a574f2e4b585f2aeadd8782ae9d901ec8a2fd9f1dab89a6ad8a6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py::test_the_settings_save_is_refused_from_a_workspace_other_than_default
```

## Break

In `voc-datalake/lambda/shared/participants_routes.py`, `refuse_deployment_write_in_workspace(app.current_event.raw_event)` became `# voc-eval3 break: no refusal in a workspace`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
index ba5f36d81..262a6070a 100644
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -126,7 +126,7 @@ def put_settings():
     """Admin: company domains, external people, the daily send cap, the sender name. The deployment's row: a write in
     a workspace refuses, as the lists' and the people's do, until the switch routes it to the workspace's own form
     (shared/participants_settings.py ``settings_key``)."""
-    refuse_deployment_write_in_workspace(app.current_event.raw_event)
+    # voc-eval3 break: no refusal in a workspace
     require_admin(_event())
     try:
         changes = validate_changes(json_body_value(app))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_the_settings_save_is_refused_from_a_workspace_other_than_default _____
voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py:35: in test_the_settings_save_is_refused_from_a_workspace_other_than_default
    assert _put(lambda_context, 'acme') == (400, {'success': False, 'error': SHARED_UNTIL_SWITCHED,
E   AssertionError: assert (200, {'setti...e Air', ...}}) == (400, {'succe...switched_on'})
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py::test_the_settings_save_is_refused_from_a_workspace_other_than_default
========================= 1 failed, 1 passed in 0.99s ==========================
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

voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py . [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py . [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py . [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

`test_the_settings_save_is_refused_from_a_workspace_other_than_default`: as its name says. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
