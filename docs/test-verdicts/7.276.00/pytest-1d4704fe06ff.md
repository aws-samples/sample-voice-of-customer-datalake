---
item: 7.276.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

A non-administrator's ask naming a list keeps its counts.

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -253,7 +253,7 @@
 def _shown(view: dict[str, Any], body: Mapping[str, Any], admin: bool) -> dict[str, Any]:
     """An ask's view as its caller is answered it: without ``counts`` for anyone but an administrator when it names
     lists (the email probes: a count of a list's members is a read of the deployment's participants)."""
-    if body.get('list_ids') and not admin:
+    if False:
         view.pop('counts', None)
     return view
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator _____
voc-datalake/lambda/api/test/test_participants_email_probes.py:140: in test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
    assert 'counts' not in answer['ask']
E   AssertionError: assert 'counts' not in {'ask_id': 'ask_f739bd3f6da349dc', 'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': 'form-1', 'url': 'https://abc123.execute-api.us-east-1.amazonaws.com/v1/feedback-forms/form-1/iframe'}, ...}
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:285","message":"Participant created","timestamp":"2026-12-05 12:00:00,596+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='256306561400320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","person_id":"per_07fd794aa3f0f4c7","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,598+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","cpu_ms":66.7,"wall_ms":66.7,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000598,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,600+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","cpu_ms":2.6,"wall_ms":2.6,"cpu_pct_of_allocation":690.6,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,602+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","cpu_ms":1.4,"wall_ms":1.4,"cpu_pct_of_allocation":690.5,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,613+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='256306561400320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","list_id":"lst_f37545a4d8554bfd","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,613+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","cpu_ms":11.0,"wall_ms":11.0,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:301","message":"Ask created","timestamp":"2026-12-05 12:00:00,627+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='256306561400320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","ask_id":"ask_f739bd3f6da349dc","recipients":1,"active":1,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,627+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='256306561399984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='256306559385680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='256306559386016'>","cpu_ms":13.3,"wall_ms":13.3,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:285 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:301 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
============================== 1 failed in 0.72s ===============================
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

============================== 1 passed in 0.67s ===============================
```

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

============================== 1 passed in 0.71s ===============================
```

## Reasons

- **Tests the item.** A new ask naming a list answers no count to a non administrator.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`), the intake, the store and the send's charge through the API handler, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (a non-administrator's ask naming a list keeps its counts), the test fails at its own assertion.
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
