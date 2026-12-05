---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
```

## Break

The asks' query reads whole items: its `Select='SPECIFIC_ATTRIBUTES'`, projection and names removed. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
index 8836c0d18..769243ad1 100644
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -386,9 +386,7 @@ class ParticipantEraser:
         resume: dict[str, Any] = {'ExclusiveStartKey': start} if start else {}
         # (the job's own scope, the deployment's here: a workspace's view would refuse the deployment's listing)
         page = table_view(job_scope(self._run), self._participants).query(
-            'gsi1pk', ASKS_PARTITION, IndexName=PARTICIPANTS_LISTING_INDEX, Select='SPECIFIC_ATTRIBUTES',
-            ProjectionExpression='#k, #sk, #e', Limit=ASK_PAGE,
-            ExpressionAttributeNames={'#k': 'pk', '#sk': 'sk', '#e': SENDER_EMAIL_FIELD}, **resume)
+            'gsi1pk', ASKS_PARTITION, IndexName=PARTICIPANTS_LISTING_INDEX, Limit=ASK_PAGE, **resume)
         for row in page.get('Items', []):
             sender = row.get(SENDER_EMAIL_FIELD)
             if isinstance(sender, str) and guard_address(sender) == self._address:
```

## Red

The test file run on this break (1 of 101 red, this one); this test's section, red at its own assertion:

```
__________ TestTheAsksSenders.test_the_asks_query_names_what_it_reads __________
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:423: in test_the_asks_query_names_what_it_reads
    assert (body['Select'], body['Limit'], _query_partition(body)) == (
            ^^^^^^^^^^^^^^
E   KeyError: 'Select'

FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
======================== 1 failed, 100 passed in 21.97s ========================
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

============================== 1 passed in 0.33s ===============================
```

## Reasons

The query reads only the keys and the sender's address (its IAM statement's condition allows no more). Red when it reads whole items.
