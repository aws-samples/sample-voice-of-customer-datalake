---
item: 7.276.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_to_a_known_unsubscribed_address_answers_as_one_to_a_new_address
digest: 3c7c5111e3ec9d10b8ed1b9febf4c933f8b60ac36120ab766965069ec1620faa
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

For anyone but a deployment administrator, a participants write never tells whether an email is already one of the deployment's people: a person's add answers 201 with what was sent (never the 409); a list's members and a project's link answer how many went ahead and what was refused; the address, its fields and the external rule are checked before the lookup; an ask naming lists answers no counts and is capped on the people named. An administrator's answers are unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_to_a_known_unsubscribed_address_answers_as_one_to_a_new_address
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

A non-administrator's ask is capped on the active recipients only (an unsubscribed one tells).

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -297,7 +297,7 @@
     # (the email probes) Who is unsubscribed is the deployment's people to know: anyone else is refused and capped on
     # the recipients they named, active or not, so a list holding one known, unsubscribed address answers as one
     # holding a new address (the send still skips the unsubscribed); an administrator, on the active ones.
-    _check_capacity(table, active if admin else len(recipients), capped_sender)
+    _check_capacity(table, active, capped_sender)
     stored = {**fields, **({CAP_SENDER_FIELD: capped_sender} if capped_sender else {})}
     if dry_run:
         logger.info('Ask dry run', extra={'recipients': len(recipients), 'active': active})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_ask_to_a_known_unsubscribed_address_answers_as_one_to_a_new_address __
voc-datalake/lambda/api/test/test_participants_email_probes.py:149: in test_an_ask_to_a_known_unsubscribed_address_answers_as_one_to_a_new_address
    assert [status for status, _ in answers] == [202, 202]
E   assert [400, 202] == [202, 202]
E     
E     At index 0 diff: 400 != 202
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:285","message":"Participant created","timestamp":"2026-12-05 12:00:00,592+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='262738703777280'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","person_id":"per_71dc9c9d713c86a5","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,594+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":61.4,"wall_ms":61.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000594,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,596+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":2.5,"wall_ms":2.5,"cpu_pct_of_allocation":690.6,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,599+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":2.6,"wall_ms":2.6,"cpu_pct_of_allocation":690.6,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,604+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":1.3,"wall_ms":1.3,"cpu_pct_of_allocation":690.6,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,615+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='262738703777280'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","list_id":"lst_0db6cf5622f204ce","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,615+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":10.8,"wall_ms":10.8,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:442","message":"Validation error: no_recipients","timestamp":"2026-12-05 12:00:00,623+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='262738703777280'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,623+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":7.3,"wall_ms":7.3,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,624+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":1.3,"wall_ms":1.3,"cpu_pct_of_allocation":690.4,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,634+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='262738703777280'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","list_id":"lst_574b4e654149e85c","added":1,"people_created":1,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,634+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":9.9,"wall_ms":9.9,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:301","message":"Ask created","timestamp":"2026-12-05 12:00:00,646+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='262738703777280'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","ask_id":"ask_1db26665ea6d9593","recipients":1,"active":1,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,646+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262738703776944'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262738703827024'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262738703827360'>","cpu_ms":11.5,"wall_ms":11.5,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:285 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_ask_routes.post_ask' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 294, in post_ask
    _check_capacity(table, active, capped_sender)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 239, in _check_capacity
    raise ValidationError('no_recipients')
shared.exceptions.ValidationError: no_recipients
INFO     test-voc-api:api.py:442 Validation error: no_recipients
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:301 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_to_a_known_unsubscribed_address_answers_as_one_to_a_new_address
============================== 1 failed in 0.74s ===============================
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

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

- **Tests the item.** An ask to a known unsubscribed address answers as one to a new address.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`), the intake, the store and the send's charge through the API handler, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (a non-administrator's ask is capped on the active recipients only (an unsubscribed one tells)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree 02093e81, at 1f718b081): its file and the rules it holds moved (the follow-ups moved the checks before the lookup into the intake). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree a27be7a5, at 1f718b081): its file and the rules it holds moved (the follow-ups moved the checks before the lookup into the intake). The Break, Red and Green above are this run's. Recorded again on a27be7a5 after the landing lint fixes in its file (the same breaks).
- **Re-recorded** by voc-eval/205 on voc-lead's carry of voc-mp-e's person-id refusal as 7.285.00 (tree c4cf51c0, at 5a0546dd9): its file changed (a person id refused to anyone but an administrator), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/206 on 7.285.00's landing tree a42ed61b (at 5a0546dd9): its file changed (the landing review's new test beside it), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
