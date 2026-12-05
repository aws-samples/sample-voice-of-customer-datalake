---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
digest: 5afb8fa95139451014b1b96a887e9ffae070e0f327da381b108d506148a58935
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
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

The asks' query reads whole items: its `Select='SPECIFIC_ATTRIBUTES'`, projection and names removed. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
index c34e447ab..82beb442e 100644
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -385,9 +385,7 @@ class ParticipantEraser:
         start = checked_position(carried)
         # (the job's own scope, the deployment's here: a workspace's view would refuse the deployment's listing)
         page = table_view(job_scope(self._run), self._participants).query(
-            'gsi1pk', ASKS_PARTITION, IndexName=PARTICIPANTS_LISTING_INDEX, Select='SPECIFIC_ATTRIBUTES',
-            ProjectionExpression='#k, #sk, #e', Limit=ASK_PAGE,
-            ExpressionAttributeNames={'#k': 'pk', '#sk': 'sk', '#e': SENDER_EMAIL_FIELD},
+            'gsi1pk', ASKS_PARTITION, IndexName=PARTICIPANTS_LISTING_INDEX, Limit=ASK_PAGE,
             **({'ExclusiveStartKey': start} if start else {}))
         for row in page.get('Items', []):
             sender = row.get(SENDER_EMAIL_FIELD)
```

## Red

The test file run on this break (1 of 101 red, this one); this test's section, red at its own assertion:

```
__________ TestTheAsksSenders.test_the_asks_query_names_what_it_reads __________
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:433: in test_the_asks_query_names_what_it_reads
    assert (body['Select'], body['Limit'], _query_partition(body)) == (
            ^^^^^^^^^^^^^^
E   KeyError: 'Select'

FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
======================== 1 failed, 100 passed in 34.02s ========================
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

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

The query reads only the keys and the sender's address (its IAM statement's condition allows no more). Red when it reads whole items.
