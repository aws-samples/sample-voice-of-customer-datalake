---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
digest: 5afb8fa95139451014b1b96a887e9ffae070e0f327da381b108d506148a58935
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

An erasure by email removes the address from the asks its holder sent (7.287.00's follow-up): the deployment's erasure job walks the asks' listing a page a step, records each ask it clears (never the address) and removes the sender's address only while the ask still holds it; an ask still sending sends its later emails without a Reply-To; the erasure panel counts the asks cleared.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
```

## Break

The clear's condition dropped: the address is removed whatever the ask holds now (`ConditionExpression='#e = :e'` and its value removed in `_clear_sender`). In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
index 8836c0d18..ef45cef1e 100644
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -409,8 +409,8 @@ class ParticipantEraser:
                 raise
         try:
             table_view(job_scope(self._run), self._participants).update_item(
-                {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='REMOVE #e', ConditionExpression='#e = :e',
-                ExpressionAttributeNames={'#e': SENDER_EMAIL_FIELD}, ExpressionAttributeValues={':e': sender})
+                {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='REMOVE #e',
+                ExpressionAttributeNames={'#e': SENDER_EMAIL_FIELD})
         except ClientError as error:
             if not is_conditional_check_failure(error):
                 raise
```

## Red

The test file run on this break (2 of 101 red); this test's section, red at its own assertion:

```
_ TestTheAsksSenders.test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing _
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:399: in test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
    assert again._run.get(ASK_SENDER_COUNTER) is None
E   AssertionError: assert 1 is None
E    +  where 1 = <built-in method get of dict object at 0xed6d53406b00>('ask_senders_cleared')
E    +    where <built-in method get of dict object at 0xed6d53406b00> = {'mode': 'erase', 'run_id': 'ae5d48fe06cf', 'started_at': '2026-12-05T12:00:06.320854+00:00', 'generation': 0, ...}.get
E    +      where {'mode': 'erase', 'run_id': 'ae5d48fe06cf', 'started_at': '2026-12-05T12:00:06.320854+00:00', 'generation': 0, ...} = <jobs.retention.participants.ParticipantEraser object at 0xed6d533d13d0>._run

FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
======================== 2 failed, 99 passed in 34.04s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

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

============================== 1 passed in 0.34s ===============================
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
