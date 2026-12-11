---
item: 7.356.01
test: voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py::TestAPrototypePinIsStoredNotQueued::test_a_pin_is_saved_counted_and_logged_by_id
digest: 66ec3f71e1a06fbd32b8367b83fc5e36b3905a5d9454f5d85d3d045adaa58349
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

Two mutation tests brought to 7.314.00 and 7.315.00 (tests only; no behaviour change).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py::TestAPrototypePinIsStoredNotQueued::test_a_pin_is_saved_counted_and_logged_by_id
```

## Break

The stored pin is logged without its form's id: `extra={'form_id': form.get('form_id'), …}` made `'form_id': None` in `api/feedback_form_handler.py`'s pin path. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/feedback_form_handler.py b/voc-datalake/lambda/api/feedback_form_handler.py
index cb73602b5..cae2b94c2 100644
--- a/voc-datalake/lambda/api/feedback_form_handler.py
+++ b/voc-datalake/lambda/api/feedback_form_handler.py
@@ -1611,7 +1611,7 @@ def _submit_prototype_pin(form: dict, body: dict, scope: WorkspaceScope | None)
         logger.exception(f"Error storing pin for form {form.get('form_id')}: {type(e).__name__}")
         raise ServiceError('Failed to save the pin. Please try again.') from e
     metrics.add_metric(name='PrototypePinSubmitted', unit='Count', value=1)
-    logger.info('Stored prototype pin', extra={'form_id': form.get('form_id'), 'pin_id': item['pin_id'],
+    logger.info('Stored prototype pin', extra={'form_id': None, 'pin_id': item['pin_id'],
                                                  'flagged': item['flagged']})
     message = form.get('success_message') if isinstance(form.get('success_message'), str) else ''
     return {'success': True, 'pin_id': item['pin_id'],
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAPrototypePinIsStoredNotQueued.test_a_pin_is_saved_counted_and_logged_by_id _
voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py:893: in test_a_pin_is_saved_counted_and_logged_by_id
    logger.info.assert_called_once_with('Stored prototype pin',
E   AssertionError: expected call not found.
E   Expected: info('Stored prototype pin', extra={'form_id': 'pf_00000000000000a1', 'pin_id': 'pin_202612111200004736592eedb5', 'flagged': False})
E     Actual: info('Stored prototype pin', extra={'form_id': None, 'pin_id': 'pin_202612111200004736592eedb5', 'flagged': False})
E   
E   pytest introspection follows:
E   
E   Kwargs:
E   assert {'extra': {'f...gged': False}} == {'extra': {'f...gged': False}}
E     
E     Differing items:
E     {'extra': {'form_id': None, 'pin_id': 'pin_202612111200004736592eedb5', 'flagged': False}} != {'extra': {'form_id': 'pf_00000000000000a1', 'pin_id': 'pin_202612111200004736592eedb5', 'flagged': False}}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,474+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262204066874096'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262204066874768'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262204066875104'>","cpu_ms":1.9,"wall_ms":2.1,"cpu_pct_of_allocation":636.4,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400475,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262204066874096'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py::TestAPrototypePinIsStoredNotQueued::test_a_pin_is_saved_counted_and_logged_by_id
============================== 1 failed in 0.59s ===============================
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

voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py .    [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py .    [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py .    [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

What it asserts: test a pin is saved counted and logged by id. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the stored pin is logged without its form's id: `extra={'form_id': form.get('form_id'), …}` made `'form_id': None` in `api/feedback_form_handler.py`'s pin path. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
