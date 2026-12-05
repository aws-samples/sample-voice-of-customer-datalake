---
item: 7.281.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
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

7.276.00's email-probe follow-ups: an ask naming a list another user made is answered as an unknown list; `accepted` counts a person id and its own address apart, as any two; a capped sender's skipped (unsubscribed) recipient is charged on their own count, as an emailed one is.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

An ask naming another user's list is taken (its size measurable against the sender's cap).

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
index ccf9d41e8..df2541324 100644
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -209,7 +209,7 @@ def _recipients(table: Any, body: Mapping[str, Any], event: dict[str, Any]) -> l
     measured through ``too_many_recipients`` against the sender's cap."""
     list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
     person_ids = id_list(body.get('person_ids'), 'person_ids', PERSON_PREFIX, MAX_RECIPIENTS)
-    own_lists(event, table, list_ids)
+    pass
     ordered: dict[str, None] = {}
     for list_id in list_ids:
         ordered.update(dict.fromkeys(member_ids(table, list_id, limit=MAX_RECIPIENTS + 1, workspace=None)))
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list _____
voc-datalake/lambda/api/test/test_participants_email_probes.py:177: in test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
    assert answers[0][0] == 404
E   assert 400 == 404
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,509+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255190105537376'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255190105538048'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255190105604176'>","cpu_ms":3.8,"wall_ms":3.8,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000554,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255190105537376'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Validation error: no_recipients","timestamp":"2026-12-05 12:00:00,558+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255190105537376'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='255190105537712'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255190105538048'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255190105604176'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,559+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255190105537376'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255190105538048'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255190105604176'>","cpu_ms":4.7,"wall_ms":4.7,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"answer:442","message":"Validation error: no_recipients","timestamp":"2026-12-05 12:00:00,562+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255190105537376'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='255190105537712'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255190105538048'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255190105604176'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,562+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255190105537376'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255190105538048'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255190105604176'>","cpu_ms":2.8,"wall_ms":2.8,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_ask_routes.post_ask' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 294, in post_ask
    _check_capacity(table, active if admin else len(recipients), capped_sender)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 239, in _check_capacity
    raise ValidationError('no_recipients')
shared.exceptions.ValidationError: no_recipients
INFO     test-voc-api:api.py:442 Validation error: no_recipients
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_ask_routes.post_ask' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 294, in post_ask
    _check_capacity(table, active if admin else len(recipients), capped_sender)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 239, in _check_capacity
    raise ValidationError('no_recipients')
shared.exceptions.ValidationError: no_recipients
INFO     test-voc-api:api.py:442 Validation error: no_recipients
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
============================== 1 failed in 0.65s ===============================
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

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** An ask naming another users list is answered as an unknown list.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`), the intake, the store and the send's charge through the API handler, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (an ask naming another user's list is taken (its size measurable against the sender's cap)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree 02093e81, at 1f718b081): the first record of this test. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree a27be7a5, at 1f718b081): the first record of this test. The Break, Red and Green above are this run's. Recorded again on a27be7a5 after the landing lint fixes in its file (the same breaks).
- **Re-recorded** by voc-eval/205 on voc-lead's carry of voc-mp-e's person-id refusal as 7.285.00 (tree c4cf51c0, at 5a0546dd9): its file changed (a person id refused to anyone but an administrator), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/206 on 7.285.00's landing tree a42ed61b (at 5a0546dd9): its file changed (the landing review's new test beside it), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py, so this test's digest moved, and moved the ask's owner check into own_lists, so the recorded break no longer applied: the same break (the ask's lists no longer held to their owner) was made on today's code by dropping the ask's own_lists call; the diff above is the new one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
