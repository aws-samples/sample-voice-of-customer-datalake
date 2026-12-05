---
item: 7.292.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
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

For anyone but an administrator, a list they name or change must be their own: a members add, a list's edit, the people POST's `list_ids` and a project link's `list_ids` answer another's list as an unknown one, `404 List not found`, with nothing written (one of theirs beside one of the caller's own as well); an administrator's answers are unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8d7e16989, the carry's base.

## Break

Anyone may name or change any list (the ownership check answers nothing).

```diff
diff --git a/voc-datalake/lambda/shared/participants_access.py b/voc-datalake/lambda/shared/participants_access.py
index 8c3985d2f..f3f150e58 100644
--- a/voc-datalake/lambda/shared/participants_access.py
+++ b/voc-datalake/lambda/shared/participants_access.py
@@ -68,7 +68,7 @@ def refuse_others_lists(event: dict[str, Any], lists: Iterable[Mapping[str, Any]
     owner then emails, and rename it. Asked after the list was read (an unknown list is the same 404). Fails closed: a
     list that names no maker (a legacy row) is no one's but an administrator's, and a caller with no subject owns
     nothing."""
-    if api.is_admin(event):
+    if True:
         return
     caller = api.get_caller_subject(event)
     if not caller or any(item.get('created_by') != caller for item in lists):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named _
voc-datalake/lambda/api/test/test_participants_email_probes.py:294: in test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
    assert (status, answer.get('error')) == (404, 'List not found'), (both, path)
E   AssertionError: (['lst_dea093537c470ee0', 'lst_4e73c0b4b7e273bc'], '/participants/people')
E   assert (201, None) == (404, 'List not found')
E     
E     At index 0 diff: 201 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:285","message":"Participant created","timestamp":"2026-12-05 12:00:00,568+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='254432721877184'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254432721877520'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254432721877856'>","person_id":"per_ccbdbea479f210b4","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,569+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254432721877520'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254432721877856'>","cpu_ms":61.8,"wall_ms":61.8,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000569,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,572+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254432721877520'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254432721877856'>","cpu_ms":2.6,"wall_ms":2.6,"cpu_pct_of_allocation":690.6,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,573+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254432721877520'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254432721877856'>","cpu_ms":1.4,"wall_ms":1.4,"cpu_pct_of_allocation":690.5,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_person:283","message":"Participant added","timestamp":"2026-12-05 12:00:00,591+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='254432721877184'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254432721877520'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254432721877856'>","lists":2,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,591+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254432721876848'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254432721877520'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254432721877856'>","cpu_ms":17.4,"wall_ms":17.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:285 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:283 Participant added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
============================== 1 failed in 0.69s ===============================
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

============================== 1 passed in 0.70s ===============================
```

## Reasons

- **Tests the item.** A list someone else made is answered as an unknown one wherever it is named.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and `participants_access.refuse_others_lists`; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals, not values computed.
- **Fails on the break.** With the break (anyone may name or change any list: the ownership check answers nothing), the test fails at its own assertion; the members add's and the list's edit's own calls dropped alone, `own_lists`' check dropped (the people POST's and the project link's list_ids), and the check's `any` made `all` make it fail at its own assertion too.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/217 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree fdd2f844, at 8d7e16989): voc-lead's landing fix moved the link's and the person's create list check into `participants_access.own_lists` and its keyword-ratchet count, which moved its file or the code under it. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py and the lines around the recorded break, so the same break (every caller treated as an administrator) was made again on today's code; the diff above is the new one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
