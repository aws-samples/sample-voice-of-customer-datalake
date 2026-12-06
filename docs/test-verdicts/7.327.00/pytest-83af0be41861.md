---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
digest: e5d1209f73c5e8a7705d4394ed820d59da2518ef0fb55fcfb2f6b022e3b73ae3
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-e/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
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
@@ -414,8 +414,8 @@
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py F    [100%]
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:417: in test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
E   AssertionError: assert 1 is None
E    +  where 1 = <built-in method get of dict object at 0xe13c18a59c40>('ask_senders_cleared')
E    +    where <built-in method get of dict object at 0xe13c18a59c40> = {'mode': 'erase', 'run_id': 'd6f0e6312c22', 'started_at': '2026-12-06T12:00:00.444719+00:00', 'generation': 0, ...}.get
E    +      where {'mode': 'erase', 'run_id': 'd6f0e6312c22', 'started_at': '2026-12-06T12:00:00.444719+00:00', 'generation': 0, ...} = <jobs.retention.participants.ParticipantEraser object at 0xe13c18be5e50>._run
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_second_erasure_of_the_address_keeps_the_first_record_and_counts_nothing
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `participants.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A second erasure of the same address finds nothing to clear: the first record is kept as written and nothing is counted. Red at the count with the clear's condition dropped: the second run removes and counts again. (The record-dropped break, A3, also turns it red, but at a read before its first assertion, so it is not the evidence here.)
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
