---
item: 7.289.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
digest: 16c5e0a37cfedebada5d8eb2772ea5da5259a22267069fb09703dc0cb69db63e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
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

The follow-ups of 7.281.00, 7.282.00, 7.285.00 and 7.287.00: the last two participants routes that took a person id from anyone are an administrator's, a non-administrator's skip is charged on the de…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
```

## Break

In `voc-datalake/lambda/shared/participants_send.py`, `if sender:; claim_send(table, int(settings['daily_send_cap']), sender)` became `if sender:  # voc-eval3 break: charged before the settle; claim_send(table, int(settings['daily_send_cap']), sender)`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
index 93163c2e0..80dfca95a 100644
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -147,10 +147,10 @@ def _send_one(table: Any, ask: Mapping[str, Any], row: Mapping[str, Any], person
         # here, so an invocation that runs again over the same recipient never charges it twice. At most once, not
         # exactly once: a charge that raises after the settle leaves that skip uncharged (the engagement Lambda does
         # not retry; a rerun finds it settled).
+        if sender:  # voc-eval3 break: charged before the settle
+            claim_send(table, int(settings['daily_send_cap']), sender)
         if settle_recipient(table, ask_id, person_id, RCPT_SKIPPED, workspace=None):
             bump_count(table, ask_id, 'skipped', workspace=None)
-            if sender:
-                claim_send(table, int(settings['daily_send_cap']), sender)
     elif (refusal := claim_send(table, int(settings['daily_send_cap']), sender)) is not None:
         _settle(table, ask_id, person_id, RCPT_FAILED, 'failed', error=refusal)
     else:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it ____
voc-datalake/lambda/api/test/test_participants_email_probes.py:243: in test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
    assert _send_counts(world) == {'COUNT': 1, f'SENDER#{USER["sub"]}': 1}
E   AssertionError: assert {'COUNT': 2, ...#user-sub': 2} == {'COUNT': 1, ...#user-sub': 1}
E     
E     Differing items:
E     {'SENDER#user-sub': 2} != {'SENDER#user-sub': 1}
E     {'COUNT': 2} != {'COUNT': 1}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:288","message":"Participant created","timestamp":"2026-12-11 12:00:00,596+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272065522688288'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","person_id":"per_ede162372c8c6354","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,598+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":58.2,"wall_ms":58.2,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400598,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,600+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":2.5,"wall_ms":2.5,"cpu_pct_of_allocation":690.6,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,603+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":2.7,"wall_ms":2.7,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,608+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":1.3,"wall_ms":1.3,"cpu_pct_of_allocation":690.5,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_members:213","message":"List members added","timestamp":"2026-12-11 12:00:00,619+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272065522688288'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","list_id":"lst_b9d8196b0da9729d","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,620+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":11.1,"wall_ms":11.1,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:302","message":"Ask created","timestamp":"2026-12-11 12:00:00,632+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272065522688288'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","ask_id":"ask_e7a6b1f16b61a4f4","recipients":1,"active":0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,633+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":12.7,"wall_ms":12.7,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,635+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272065522687952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272065522688624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272065522688960'>","cpu_ms":2.3,"wall_ms":2.3,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:288 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:213 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:302 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
============================== 1 failed in 0.75s ===============================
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

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.73s ===============================
```

## Reasons

`test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it`: as its name says. Real path: the participants' send job (shared/participants_send.py) through the engagement routes over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
