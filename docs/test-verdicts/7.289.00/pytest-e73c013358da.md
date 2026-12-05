---
item: 7.289.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skip_at_the_deployments_cap_counts_nothing_as_a_refused_send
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skip_at_the_deployments_cap_counts_nothing_as_a_refused_send
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3f02b10e, the carry's base.

## Break

A skip is charged on its sender's own count only, not the deployment's (the old charge).

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -148,7 +148,8 @@
         if settle_recipient(table, ask_id, person_id, RCPT_SKIPPED):
             bump_count(table, ask_id, 'skipped')
             if sender:
-                claim_send(table, int(settings['daily_send_cap']), sender)
+                from shared.participants_asks import PER_SENDER_DAILY_CAP, _claim, _sender_count_key, _today
+                _claim(table, _sender_count_key(_today().date().isoformat(), sender), PER_SENDER_DAILY_CAP, _today())
     elif (refusal := claim_send(table, int(settings['daily_send_cap']), sender)) is not None:
         _settle(table, ask_id, person_id, RCPT_FAILED, 'failed', error=refusal)
     else:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_skip_at_the_deployments_cap_counts_nothing_as_a_refused_send ______
voc-datalake/lambda/api/test/test_participants_email_probes.py:257: in test_a_skip_at_the_deployments_cap_counts_nothing_as_a_refused_send
    assert _send_counts(world) == {'COUNT': DEFAULT_DAILY_CAP, f'SENDER#{USER["sub"]}': 0}
E   AssertionError: assert {'COUNT': 500...#user-sub': 1} == {'COUNT': 500...#user-sub': 0}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'SENDER#user-sub': 1} != {'SENDER#user-sub': 0}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:285","message":"Participant created","timestamp":"2026-12-05 12:00:00,548+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='276989832100032'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","person_id":"per_0fe840cc9731dc0d","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,549+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":50.4,"wall_ms":50.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000550,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,552+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":2.3,"wall_ms":2.3,"cpu_pct_of_allocation":690.5,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,555+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":2.5,"wall_ms":2.5,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,560+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":1.2,"wall_ms":1.2,"cpu_pct_of_allocation":690.5,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='276989832100032'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","list_id":"lst_0b7d934fb0c36b6c","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":10.4,"wall_ms":10.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:301","message":"Ask created","timestamp":"2026-12-05 12:00:00,582+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='276989832100032'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","ask_id":"ask_d589b54243659f30","recipients":1,"active":0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,583+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":12.3,"wall_ms":12.3,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"_finish:175","message":"Ask sent","timestamp":"2026-12-05 12:00:00,600+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='276989832100032'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","ask_id":"ask_d589b54243659f30","status":"sent","recipients":1,"sent":0,"failed":0,"skipped":1,"responded":0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,601+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='276989832099696'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='276989832100368'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='276989832100704'>","cpu_ms":16.9,"wall_ms":16.9,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:285 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:301 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_send.py:175 Ask sent
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skip_at_the_deployments_cap_counts_nothing_as_a_refused_send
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

============================== 1 passed in 0.67s ===============================
```

## Reasons

- **Tests the item.** A skip at the deployments cap counts nothing as a refused send.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) and the real send job (`participants_send.run`, `_send_one`) over the moto world of the engagement fixtures, with the real participants routes, asks store and the form's attribution (`feedback_form_participants.resolve_participant`); SES is the fixture's stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusals, counts and stored rows are the test's literals and the code's own constants, not values computed.
- **Fails on the break.** With the break (a skip is charged on its sender's own count only, not the deployment's (the old charge)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The code its earlier break changed moved, so the break is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
