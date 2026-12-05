---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
digest: e7d09e3582d8f5ae1897c516496d3cebd71791028f6308cbea4f1d018760cc51
verdict: ACCEPT
evaluator: voc-eval/232
author: voc-mp-e/author
sha: dcf96b117
tree: 3986cfb25db4fa73eae6325aef677a866bc1f566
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

The asks' query reads two pages of asks at a time (`Limit=ASK_PAGE * 2`), not one page of `ASK_PAGE`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -389,7 +389,7 @@
         # (the job's own scope, the deployment's here: a workspace's view would refuse the deployment's listing)
         page = table_view(job_scope(self._run), self._participants).query(
             'gsi1pk', ASKS_PARTITION, IndexName=PARTICIPANTS_LISTING_INDEX, Select='SPECIFIC_ATTRIBUTES',
-            ProjectionExpression='#k, #sk, #e', Limit=ASK_PAGE,
+            ProjectionExpression='#k, #sk, #e', Limit=ASK_PAGE * 2,
             ExpressionAttributeNames={'#k': 'pk', '#sk': 'sk', '#e': SENDER_EMAIL_FIELD}, **resume)
         for row in page.get('Items', []):
             sender = row.get(SENDER_EMAIL_FIELD)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py F    [100%]
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:441: in test_the_asks_query_names_what_it_reads
E   AssertionError: assert ('SPECIFIC_AT..., 200, 'ASKS') == ('SPECIFIC_AT..., 100, 'ASKS')
E     
E     At index 1 diff: 200 != 100
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_asks_query_names_what_it_reads
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `participants.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The query reads only the keys and the sender's address (its IAM statement's condition allows no more). Red when it reads whole items.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
