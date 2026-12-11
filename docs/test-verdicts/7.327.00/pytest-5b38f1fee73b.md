---
item: 7.327.00
test: voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py::test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
digest: ee3ce0448b313b3f059e9b89bb2f608d7bf76ea7508711886b8dbba5a0265eb5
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

An erasure by email removes the address from the asks its holder sent (7.287.00's follow-up): the deployment's erasure job walks the asks' listing a page a step, records each ask it clears (never the address) and removes the sender's address only while the ask still holds it; an ask still sending sends its later emails without a Reply-To; the erasure panel counts the asks cleared.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py::test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
```

## Break

The send job uses the ask as read at its start, not as each send's own read finds it: `_send_one(table, current, …)` made `_send_one(table, ask, …)` in `shared/participants_send.py`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
index 4b695ab04..202e08224 100644
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -204,7 +204,7 @@ def _send_batch(table: Any, ask: Mapping[str, Any], rows: list[dict[str, Any]],
                 return ASK_CANCELLED
             # (the ask as read at the start, with its sender's address as it is now: absent once erased)
             current = {**{name: value for name, value in ask.items() if name != SENDER_EMAIL_FIELD}, **(state or {})}
-            _send_one(table, current, row, people.get(str(row['person_id'])), settings, pacer)
+            _send_one(table, ask, row, people.get(str(row['person_id'])), settings, pacer)
         last = str(row['sk'])
     return None
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed _
voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py:50: in test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
    assert _reply_tos(world) == [['ada@example.com'], None, None]
E   AssertionError: assert [['ada@exampl...example.com']] == [['ada@exampl...], None, None]
E     
E     At index 1 diff: ['ada@example.com'] != None
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,600+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","cpu_ms":63.2,"wall_ms":63.2,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400601,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"post_members:213","message":"List members added","timestamp":"2026-12-11 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273365056411296'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","list_id":"lst_20f9f92a51a98e01","added":3,"people_created":3,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","cpu_ms":30.2,"wall_ms":30.2,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:302","message":"Ask created","timestamp":"2026-12-11 12:00:00,647+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273365056411296'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","ask_id":"ask_2173f04557475b75","recipients":3,"active":3,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,647+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","cpu_ms":15.6,"wall_ms":15.6,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"_finish:174","message":"Ask sent","timestamp":"2026-12-11 12:00:00,698+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273365056411296'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","ask_id":"ask_2173f04557475b75","status":"sent","recipients":3,"sent":3,"failed":0,"skipped":0,"responded":0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,698+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273365056410960'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273365056411632'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273365056411968'>","cpu_ms":51.2,"wall_ms":51.2,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:213 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:302 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_send.py:174 Ask sent
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py::test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
============================== 1 failed in 0.79s ===============================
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

voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py .   [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

An ask still sending when its sender's address is erased sends its later emails without a Reply-To: the real send job, the email client faked at its edge, reads the ask before each send. Red when it uses the ask as read at its start (the erased address is still the Reply-To).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
