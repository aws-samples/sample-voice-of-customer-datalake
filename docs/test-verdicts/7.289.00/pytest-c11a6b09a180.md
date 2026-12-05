---
item: 7.289.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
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

The follow-ups of 7.281.00, 7.282.00, 7.285.00 and 7.287.00: a member's removal and a person's edit by id are an administrator's (anyone else a 403 that says why, nothing read or written); a non-administrator's skipped recipient is charged as a send is, on the deployment's daily count too, once however often the job meets it and nothing at a cap; a cancelled ask can be deleted at once, its job then writing nothing, the one email a delete lets go logged, and a RESPONSE token minted while it was deleted attributing nothing; a cancel between the job's read and its status write, email on or off, stands and settles what is queued `cancelled`; a queued or sending ask is still not deletable, and a finished one not cancellable.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3f02b10e, the carry's base.

## Break

Anyone may remove a member by id (the removal's administrator check dropped).

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -217,7 +217,6 @@
 @tracer.capture_method
 def delete_member(list_id: str, person_id: str):
     # (the email probes: a removal by a held id, then an ask on the list, would test that id against an address)
-    require_admin(_event())
     table = _table()
     require_list(table, _list_id(list_id), workspace=None)
     if remove_member(table, list_id, _person_id(person_id), workspace=None):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator _
voc-datalake/lambda/api/test/test_participants_email_probes.py:273: in test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
    assert (status, answer.get('error')) == (403, 'Admin access required'), path
E   AssertionError: /participants/lists/lst_a83eb2e5938b2977/members/per_a9f90218acc71652
E   assert (200, None) == (403, 'Admin access required')
E     
E     At index 0 diff: 200 != 403
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:284","message":"Participant created","timestamp":"2026-12-05 12:00:00,545+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274727659223232'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","person_id":"per_a9f90218acc71652","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,546+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","cpu_ms":47.7,"wall_ms":47.7,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000546,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,548+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","cpu_ms":2.1,"wall_ms":2.1,"cpu_pct_of_allocation":690.6,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,551+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","cpu_ms":2.4,"wall_ms":2.4,"cpu_pct_of_allocation":690.7,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,562+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274727659223232'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","list_id":"lst_a83eb2e5938b2977","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,562+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","cpu_ms":11.4,"wall_ms":11.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274727659222896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274727659223568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274727659223904'>","cpu_ms":7.8,"wall_ms":7.8,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:284 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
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

============================== 1 passed in 0.66s ===============================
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

============================== 1 passed in 0.65s ===============================
```

## Reasons

- **Tests the item.** A members removal and a persons edit by id are refused to anyone but an administrator.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) and the real send job (`participants_send.run`, `_send_one`) over the moto world of the engagement fixtures, with the real participants routes, asks store and the form's attribution (`feedback_form_participants.resolve_participant`); SES is the fixture's stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusals, counts and stored rows are the test's literals and the code's own constants, not values computed.
- **Fails on the break.** With the break (anyone may remove a member by id (the removal's administrator check dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The code its earlier break changed moved, so the break is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
