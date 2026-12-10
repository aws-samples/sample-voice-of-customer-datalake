---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
digest: 7b858960e08ccbf0d48bae4873ad7495a99f4752b945807364fe9bd9fefecd20
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
```

## Break

The clear's condition dropped: the address is removed whatever the ask holds now (`ConditionExpression='#e = :e'` and its value removed in `_clear_sender`). In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -473,8 +473,8 @@
                 raise
         try:
             table_view(scope, self._participants).update_item(
-                {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='REMOVE #e', ConditionExpression='#e = :e',
-                ExpressionAttributeNames={'#e': SENDER_EMAIL_FIELD}, ExpressionAttributeValues={':e': sender})
+                {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='REMOVE #e',
+                ExpressionAttributeNames={'#e': SENDER_EMAIL_FIELD})
         except ClientError as error:
             if not is_conditional_check_failure(error):
                 raise
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheAsksSenders.test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing _
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:419: in test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
    assert again._run.get(ASK_SENDER_COUNTER) is None
E   AssertionError: assert 1 is None
E    +  where 1 = <built-in method get of dict object at 0xe10b17b18940>('ask_senders_cleared')
E    +    where <built-in method get of dict object at 0xe10b17b18940> = {'mode': 'erase', 'run_id': '5173d3152f29', 'started_at': '2026-12-10T12:00:00.289964+00:00', 'generation': 0, ...}.get
E    +      where {'mode': 'erase', 'run_id': '5173d3152f29', 'started_at': '2026-12-10T12:00:00.289964+00:00', 'generation': 0, ...} = <jobs.retention.participants.ParticipantEraser object at 0xe10b17bb9f90>._run
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
============================== 1 failed in 0.40s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.36s ===============================
```

## Reasons

A second erasure of the same address finds nothing to clear: the first record is kept as written and nothing is counted. Red at the count with the clear's condition dropped: the second run removes and counts again. (The record-dropped break, A3, also turns it red, but at a read before its first assertion, so it is not the evidence here.)
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
