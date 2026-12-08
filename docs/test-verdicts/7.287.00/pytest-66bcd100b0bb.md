---
item: 7.287.00
test: voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_cancel_before_the_send_sends_nothing
digest: 05221bb29a0d028c2f1917f00823a1ca13f5f27e720c19fd45b2704d8ec792d6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b3d007bca77a5eb8e10cae561cc1e0e0a8354ced
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An ask's sender (or an administrator) can cancel it while it is queued or sending: the send job reads the ask before each email, stops before the next one and settles what is still queued cancelled, and a cancel always stands over the job's own status write; a finished or cancelled ask can be deleted (its recipients, mirrors and RESPONSE tokens removed, every UNSUB token kept, one tombstone that a retry never overwrites, nothing recreated by a late write), a sending or still-settling one cannot; `dry_run: true` on the ask's POST (an administrator's; anyone else's a 403) runs every check and writes and sends nothing; a delete's record is an AUDIT#delete row written once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_cancel_before_the_send_sends_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8c628a660, the carry's base.

## Break

(Refitted at train 28 to the code as it is now, the same rule: A cancelled ask's job stops without settling its queued recipients cancelled.) A cancelled ask's job stops without settling its queued recipients cancelled.

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
index 93163c2e0..9a640f69d 100644
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -223,7 +223,7 @@ def run(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
         return {'status': 'ignored'}
     if ask.get('status') == ASK_CANCELLED:
         # (cancelled before this invocation: whatever is still queued settles cancelled, nothing is sent)
-        cancel_queued(table, ask_id, workspace=None)
+        pass  # voc-eval break
         return {'status': ASK_CANCELLED}
     email_on = bool(engagement_config.email_from())
     if not finish_ask(table, ask_id, ASK_SENDING if email_on else ASK_FAILED, workspace=None):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________________ test_a_cancel_before_the_send_sends_nothing __________________
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:72: in test_a_cancel_before_the_send_sends_nothing
    _nothing_sent_and_all_cancelled(world, lambda_context, ask_id)
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:63: in _nothing_sent_and_all_cancelled
    assert _statuses(ctx, ask_id) == ['cancelled'] * 3
E   AssertionError: assert ['queued', 'queued', 'queued'] == ['cancelled',..., 'cancelled']
E     
E     At index 0 diff: 'queued' != 'cancelled'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,631+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","cpu_ms":4.5,"wall_ms":4.5,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796731200632,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"post_members:213","message":"List members added","timestamp":"2026-12-08 12:00:00,661+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278146691039648'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","list_id":"lst_9be37847cf52c161","added":3,"people_created":3,"rejected":0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,662+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","cpu_ms":29.6,"wall_ms":29.6,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"post_ask:301","message":"Ask created","timestamp":"2026-12-08 12:00:00,678+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278146691039648'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","ask_id":"ask_b9caead94b71d294","recipients":3,"active":3,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,679+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","cpu_ms":16.5,"wall_ms":16.5,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"cancel_one_ask:377","message":"Ask cancelled","timestamp":"2026-12-08 12:00:00,684+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278146691039648'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","ask_id":"ask_b9caead94b71d294","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,686+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","cpu_ms":7.1,"wall_ms":7.2,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","cpu_ms":1.9,"wall_ms":1.9,"cpu_pct_of_allocation":690.5,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,696+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278146691039312'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278146691039984'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278146691040320'>","cpu_ms":7.1,"wall_ms":7.1,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_routes.py:213 List members added
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:301 Ask created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:participants_ask_routes.py:377 Ask cancelled
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_cancel_before_the_send_sends_nothing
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

voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

- **Tests the item.** A cancel before the send sends nothing.
- **Real path.** The real participants ask routes, store and send job (`participants_ask_routes.py`, `participants_asks.py`, `participants_send.py`) through the API handler and the job's handler, over the suite's tables and SES stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, counts and rows are the test's literals over its own ask, not values computed.
- **Fails on the break.** With the break (a cancelled ask's job stops without settling its queued recipients cancelled), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/209 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree f9488071, at 8c628a660), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's five landing fixes staged (tree b3d007bc), taken for voc-eval (the Mac's 13:50 split): a later carry moved the test's digest and the code its Break edits, so the Break is voc-eval's refit of the same rule (its t28_refit_spec.json), replayed here The Break above is the recorded one, replayed; the Red and Green above are this run's.
