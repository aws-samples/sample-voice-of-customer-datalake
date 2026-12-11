---
item: 7.448.00
test: voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py::test_the_settings_save_is_refused_from_a_workspace_other_than_default
digest: 11998b31b9f1276c4483e96776ca93008b80c9ad47ccf00aff28e197bf800efe
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_the_settings_save_is_refused_from_a_workspace_other_than_default _____
voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py:35: in test_the_settings_save_is_refused_from_a_workspace_other_than_default
    assert _put(lambda_context, 'acme') == (400, {'success': False, 'error': SHARED_UNTIL_SWITCHED,
E   AssertionError: assert (200, {'setti...e Air', ...}}) == (400, {'succe...switched_on'})
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"put_settings:139","message":"Engagement settings saved","timestamp":"2026-12-11 12:00:00,597+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270277355705344'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='270277355705680'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270277355706016'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270277355706352'>","fields":["company_domains","daily_send_cap"],"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,600+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270277355705344'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270277355706016'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270277355706352'>","cpu_ms":57.0,"wall_ms":57.1,"cpu_pct_of_allocation":690.5,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400600,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270277355705344'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:139 Engagement settings saved
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py::test_the_settings_save_is_refused_from_a_workspace_other_than_default
============================== 1 failed in 0.70s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py . [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py . [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participant_settings_route_workspace.py . [100%]

============================== 1 passed in 0.65s ===============================
```

## Reasons

`test_the_settings_save_is_refused_from_a_workspace_other_than_default`: as its name says. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
