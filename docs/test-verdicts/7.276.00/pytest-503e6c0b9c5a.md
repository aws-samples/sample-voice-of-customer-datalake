---
item: 7.276.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_external_address_is_refused_alike_known_or_not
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_external_address_is_refused_alike_known_or_not
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

The external rule is asked only after the lookup (by the store, on a new person).

```diff
diff --git a/voc-datalake/lambda/shared/participants_intake.py b/voc-datalake/lambda/shared/participants_intake.py
--- a/voc-datalake/lambda/shared/participants_intake.py
+++ b/voc-datalake/lambda/shared/participants_intake.py
@@ -66,8 +66,6 @@
     entry rejected), an invalid field (ValidationError, the request's 400)."""
     _, email_lc = normalize_email(entry.get('email'))
     person_fields(entry)
-    if not may_add_person(settings, email_lc):
-        raise ValueError(REASON_EXTERNAL)
 
 
 def client_origin(body: Mapping[str, Any]) -> str:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_an_external_address_is_refused_alike_known_or_not ____________
voc-datalake/lambda/api/test/test_participants_email_probes.py:105: in test_an_external_address_is_refused_alike_known_or_not
    assert _both(lambda_context, f'/participants/lists/{list_id}/members')[1]['accepted'] == 0
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/test/test_participants_email_probes.py:60: in _both
    _same(known, new, email=(KNOWN, NEW))
voc-datalake/lambda/api/test/test_participants_email_probes.py:53: in _same
    assert repr(first[1]).replace(email[0], '<email>') == repr(second[1]).replace(email[1], '<email>')
E   assert "{'accepted':...ejected': []}" == "{'accepted':...t_allowed'}]}"
E     
E     - {'accepted': 0, 'rejected': [{'email': '<email>', 'reason': 'external_not_allowed'}]}
E     + {'accepted': 1, 'rejected': []}
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"post_person:285","message":"Participant created","timestamp":"2026-12-05 12:00:00,593+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263209970530496'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","person_id":"per_ce4a76029ea03fed","lists":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,594+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","cpu_ms":72.9,"wall_ms":72.9,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796472000594,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,597+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","cpu_ms":2.7,"wall_ms":2.7,"cpu_pct_of_allocation":690.8,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"put_settings:136","message":"Engagement settings saved","timestamp":"2026-12-05 12:00:00,599+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263209970530496'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","fields":["allow_external_people","company_domains"],"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,601+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","cpu_ms":3.7,"wall_ms":3.7,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,613+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263209970530496'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","list_id":"lst_3c0cfab93cfdc9b5","added":1,"people_created":0,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,613+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","cpu_ms":11.8,"wall_ms":11.8,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_members:210","message":"List members added","timestamp":"2026-12-05 12:00:00,617+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263209970530496'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","list_id":"lst_3c0cfab93cfdc9b5","added":0,"people_created":0,"rejected":1,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,618+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263209970530160'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263209970530832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263209970531168'>","cpu_ms":4.7,"wall_ms":4.7,"cpu_pct_of_allocation":690.8,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:participants_routes.py:285 Participant created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:136 Engagement settings saved
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:210 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_external_address_is_refused_alike_known_or_not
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

============================== 1 passed in 0.65s ===============================
```

## Reasons

- **Tests the item.** An external address is refused alike known or not.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`), the intake, the store and the send's charge through the API handler, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (the external rule is asked only after the lookup (by the store, on a new person)), the test fails at its own assertion.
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
