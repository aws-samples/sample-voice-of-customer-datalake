---
item: 7.285.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_refused_person_id_writes_nothing_beside_it
digest: 3c7c5111e3ec9d10b8ed1b9febf4c933f8b60ac36120ab766965069ec1620faa
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-lead-3h/b4wland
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

A write's person ids are an administrator's: a list's members add, a project's link and an ask refuse `person_ids` from anyone else with a 403 that says why, before any people lookup, so nothing beside a refused id is written (no new person, no member, no link); an administrator's add by id is unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_refused_person_id_writes_nothing_beside_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5a0546dd9, the carry's base.

## Break

A members add's person ids are refused only after its members were added.

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -201,9 +201,9 @@
     sub = _sub()
     admin = may_read_participants(_event())
     body = json_object_body(app)
-    refuse_person_ids(_event(), body)
     intake = collect_people(table, _settings(table), body, created_by=sub, workspace=None, reader=admin)
     added = sum(add_member(table, list_id, person_id, sub, workspace=None) for person_id in intake.person_ids)
+    refuse_person_ids(_event(), body)
     logger.info('List members added', extra={'list_id': list_id, 'added': added, 'people_created': intake.created,
                                              'rejected': len(intake.rejected)})
     if not admin:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_a_refused_person_id_writes_nothing_beside_it _______________
voc-datalake/lambda/api/test/test_participants_email_probes.py:210: in test_a_refused_person_id_writes_nothing_beside_it
    assert (people, members, linked) == ({KNOWN}, [], [])
E   AssertionError: assert ({'pat@exampl...'', ...}], []) == ({'pat@example.com'}, [], [])
E     
E     At index 0 diff: {'pat@example.com', 'sam@example.com'} != {'pat@example.com'}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:285","message":"Participant created","timestamp":"2026-12-05 12:00:00,566+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257773287405760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","person_id":"per_58b528628f4bdafb","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,567+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":53.0,"wall_ms":53.0,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000567,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":2.3,"wall_ms":2.3,"cpu_pct_of_allocation":690.7,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,573+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":2.6,"wall_ms":2.6,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"answer:442","message":"Authorization error: Participants are shared across the deployment, so only an administrator can name people by their id: add them by email instead.","timestamp":"2026-12-05 12:00:00,592+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257773287405760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,592+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":19.6,"wall_ms":19.6,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:442","message":"Authorization error: Participants are shared across the deployment, so only an administrator can name people by their id: add them by email instead.","timestamp":"2026-12-05 12:00:00,595+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257773287405760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,595+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":2.8,"wall_ms":2.8,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,598+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":2.7,"wall_ms":2.7,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,604+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":5.4,"wall_ms":5.4,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,607+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257773287405424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257773287406096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257773287406432'>","cpu_ms":2.4,"wall_ms":2.4,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:285 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_routes.post_members' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_routes.py", line 209, in post_members
    refuse_person_ids(_event(), body)
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 61, in refuse_person_ids
    raise AuthorizationError(PERSON_IDS_ADMIN_ONLY)
shared.exceptions.AuthorizationError: Participants are shared across the deployment, so only an administrator can name people by their id: add them by email instead.
INFO     test-voc-api:api.py:442 Authorization error: Participants are shared across the deployment, so only an administrator can name people by their id: add them by email instead.
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_ask_routes.post_project_participants' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 130, in post_project_participants
    refuse_person_ids(_event(), body)
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 61, in refuse_person_ids
    raise AuthorizationError(PERSON_IDS_ADMIN_ONLY)
shared.exceptions.AuthorizationError: Participants are shared across the deployment, so only an administrator can name people by their id: add them by email instead.
INFO     test-voc-api:api.py:442 Authorization error: Participants are shared across the deployment, so only an administrator can name people by their id: add them by email instead.
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_refused_person_id_writes_nothing_beside_it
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

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 1.12s ===============================
```

## Reasons

- **Tests the item.** A refused person id writes nothing beside it.
- **Real path.** The real participants routes and the access rule (`participants_access.refuse_person_ids`) through the API handler, the intake and the store, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected people, members and links are the test's literals, not values computed.
- **Fails on the break.** With the break (a members add's person ids are refused only after its members were added), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/206 on 7.285.00's landing tree a42ed61b (at 5a0546dd9), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The code its earlier break changed moved, so the break is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
