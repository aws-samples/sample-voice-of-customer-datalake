---
item: 7.290.00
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

7.289.00's follow-ups, no behaviour change but the by-id refusal's message: a member's removal and a person's edit by id are refused to anyone but an administrator by the deployment's own admin gate (a 403, "Admin access required", before anything is read or written), the skip's charge is the send's own claim inlined, and four tests say what they mean.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 03eb5bfa5, the carry's base.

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
E   AssertionError: /participants/lists/lst_c222a7541b1d61a9/members/per_b69ff660e35ddbe8
E   assert (200, None) == (403, 'Admin access required')
E     
E     At index 0 diff: 200 != 403
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:284","message":"Participant created","timestamp":"2026-12-05 12:00:00,602+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251989707012288'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","person_id":"per_b69ff660e35ddbe8","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,603+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","cpu_ms":63.2,"wall_ms":63.2,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000603,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,606+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","cpu_ms":2.4,"wall_ms":2.4,"cpu_pct_of_allocation":690.8,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,609+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","cpu_ms":2.6,"wall_ms":2.6,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,621+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251989707012288'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","list_id":"lst_c222a7541b1d61a9","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,621+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","cpu_ms":12.1,"wall_ms":12.1,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,630+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251989707011952'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251989707012624'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251989707012960'>","cpu_ms":8.3,"wall_ms":8.3,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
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
============================== 1 failed in 0.73s ===============================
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

## Reasons

- **Tests the item.** A members removal and a persons edit by id are refused to anyone but an administrator.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and the deployment's admin gate; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals, not values computed.
- **Fails on the break.** With the break (anyone may remove a member by id (the removal's administrator check dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5), the first record of this test under this item: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
