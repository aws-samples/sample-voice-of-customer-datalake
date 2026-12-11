---
item: 7.329.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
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

7.292.00's follow-ups: a list that names no maker fails closed (no one's but an administrator's), a caller with no subject owns no list, and an ask reads its lists through the same owner check as every route (`own_lists`), an administrator writing to a user's list wherever it is named.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
```

## Break

An ask's lists no longer read through `own_lists`: the call in `shared/participants_ask_routes.py` `_recipients` replaced by `pass`. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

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
_______ test_a_list_that_names_no_maker_is_no_ones_but_an_administrators _______
voc-datalake/lambda/api/test/test_participants_email_probes.py:326: in test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
    assert (status, answer.get('error')) == (404, 'List not found'), (method, path)
E   AssertionError: ('POST', '/participants/asks')
E   assert (400, 'no_recipients') == (404, 'List not found')
E     
E     At index 0 diff: 400 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,550+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","cpu_ms":43.8,"wall_ms":43.8,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400551,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Not found: List not found","timestamp":"2026-12-11 12:00:00,557+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260504415428560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,557+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","cpu_ms":3.5,"wall_ms":3.5,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:486","message":"Not found: List not found","timestamp":"2026-12-11 12:00:00,559+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260504415428560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,559+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","cpu_ms":2.3,"wall_ms":2.3,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"answer:486","message":"Not found: List not found","timestamp":"2026-12-11 12:00:00,564+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260504415428560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,564+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","cpu_ms":5.0,"wall_ms":5.0,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:486","message":"Not found: List not found","timestamp":"2026-12-11 12:00:00,569+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260504415428560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,569+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","cpu_ms":4.3,"wall_ms":4.3,"cpu_pct_of_allocation":690.8,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:486","message":"Validation error: no_recipients","timestamp":"2026-12-11 12:00:00,572+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260504415428560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,572+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260504415428224'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260504415428896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260504415429232'>","cpu_ms":3.1,"wall_ms":3.1,"cpu_pct_of_allocation":690.7,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_routes.post_members' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_routes.py", line 206, in post_members
    refuse_others_lists(_event(), [require_list(table, _list_id(list_id), workspace=None)])
    ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 75, in refuse_others_lists
    raise NotFoundError(LIST_NOT_FOUND)
shared.exceptions.NotFoundError: List not found
INFO     test-voc-api:api.py:486 Not found: List not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_routes.put_list' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_routes.py", line 178, in put_list
    refuse_others_lists(_event(), [require_list(table, _list_id(list_id), workspace=None)])
    ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 75, in refuse_others_lists
    raise NotFoundError(LIST_NOT_FOUND)
shared.exceptions.NotFoundError: List not found
INFO     test-voc-api:api.py:486 Not found: List not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_routes.post_person' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_routes.py", line 269, in post_person
    own_lists(_event(), table, list_ids)
    ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 85, in own_lists
    refuse_others_lists(event, lists.values())
    ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 75, in refuse_others_lists
    raise NotFoundError(LIST_NOT_FOUND)
shared.exceptions.NotFoundError: List not found
INFO     test-voc-api:api.py:486 Not found: List not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_ask_routes.post_project_participants' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 136, in post_project_participants
    own_lists(_event(), table, list_ids)
    ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 85, in own_lists
    refuse_others_lists(event, lists.values())
    ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_access.py", line 75, in refuse_others_lists
    raise NotFoundError(LIST_NOT_FOUND)
shared.exceptions.NotFoundError: List not found
INFO     test-voc-api:api.py:486 Not found: List not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.participants_ask_routes.post_ask' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 295, in post_ask
    _check_capacity(table, active if admin else len(recipients), capped_sender)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/participants_ask_routes.py", line 240, in _check_capacity
    raise ValidationError('no_recipients')
shared.exceptions.ValidationError: no_recipients
INFO     test-voc-api:api.py:486 Validation error: no_recipients
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
============================== 1 failed in 0.67s ===============================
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

============================== 1 passed in 0.62s ===============================
```

## Reasons

A legacy list with no `created_by`, named by a user at every write (an ask included), is answered as an unknown list, while an administrator still reaches it. Real API handler, moto. Red when the ask's lists skip the owner check: the user's ask sends to it.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
