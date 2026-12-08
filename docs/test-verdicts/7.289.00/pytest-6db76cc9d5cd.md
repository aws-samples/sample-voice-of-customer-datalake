---
item: 7.289.00
test: voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_cancel_stands_when_the_job_runs_with_email_off
digest: 05221bb29a0d028c2f1917f00823a1ca13f5f27e720c19fd45b2704d8ec792d6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b3d007bca77a5eb8e10cae561cc1e0e0a8354ced
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The follow-ups of 7.281.00, 7.282.00, 7.285.00 and 7.287.00: a member's removal and a person's edit by id are an administrator's (anyone else a 403 that says why, nothing read or written); a non-administrator's skipped recipient is charged as a send is, on the deployment's daily count too, once however often the job meets it and nothing at a cap; a cancelled ask can be deleted at once, its job then writing nothing, the one email a delete lets go logged, and a RESPONSE token minted while it was deleted attributing nothing; a cancel between the job's read and its status write, email on or off, stands and settles what is queued `cancelled`; a queued or sending ask is still not deletable, and a finished one not cancellable.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_cancel_stands_when_the_job_runs_with_email_off
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3f02b10e, the carry's base.

## Break

(Refitted at train 28 to the code as it is now, the same rule: A cancel between the job's read and its status write leaves what is queued unsettled.) A cancel between the job's read and its status write leaves what is queued unsettled.

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
index 93163c2e0..001b9c076 100644
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -229,7 +229,7 @@ def run(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
     if not finish_ask(table, ask_id, ASK_SENDING if email_on else ASK_FAILED, workspace=None):
         # (cancelled between the read above and this write, email on or off: the cancel stands, and what is still
         # queued settles cancelled)
-        cancel_queued(table, ask_id, workspace=None)
+        pass  # voc-eval break
         return {'status': ASK_CANCELLED}
     if not email_on:
         return {'status': ASK_FAILED}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_cancel_stands_when_the_job_runs_with_email_off _____________
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:318: in test_a_cancel_stands_when_the_job_runs_with_email_off
    assert _statuses(lambda_context, ask_id) == ['cancelled'] * 3
E   AssertionError: assert ['queued', 'queued', 'queued'] == ['cancelled',..., 'cancelled']
E     
E     At index 0 diff: 'queued' != 'cancelled'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,539+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","cpu_ms":4.3,"wall_ms":4.3,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796731200594,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"post_members:213","message":"List members added","timestamp":"2026-12-08 12:00:00,623+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251018354706144'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","list_id":"lst_b104b4fdd3574ddc","added":3,"people_created":3,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,624+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","cpu_ms":29.7,"wall_ms":29.8,"cpu_pct_of_allocation":690.1,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:301","message":"Ask created","timestamp":"2026-12-08 12:00:00,639+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251018354706144'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","ask_id":"ask_d2b8de3ea5aceef3","recipients":3,"active":3,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,639+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","cpu_ms":15.3,"wall_ms":15.3,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,646+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","cpu_ms":6.8,"wall_ms":6.8,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,654+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","cpu_ms":7.4,"wall_ms":7.4,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,661+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251018354705808'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251018354706480'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251018354706816'>","cpu_ms":6.6,"wall_ms":6.6,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:213 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:301 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_cancel_stands_when_the_job_runs_with_email_off
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

- **Tests the item.** A cancel stands when the job runs with email off.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) and the real send job (`participants_send.run`, `_send_one`) over the moto world of the engagement fixtures, with the real participants routes, asks store and the form's attribution (`feedback_form_participants.resolve_participant`); SES is the fixture's stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusals, counts and stored rows are the test's literals and the code's own constants, not values computed.
- **Fails on the break.** With the break (a cancel between the job's read and its status write leaves what is queued unsettled), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's five landing fixes staged (tree b3d007bc), taken for voc-eval (the Mac's 13:50 split): a later carry moved the test's digest and the code its Break edits, so the Break is voc-eval's refit of the same rule (its t28_refit_spec.json), replayed here The Break above is the recorded one, replayed; the Red and Green above are this run's.
