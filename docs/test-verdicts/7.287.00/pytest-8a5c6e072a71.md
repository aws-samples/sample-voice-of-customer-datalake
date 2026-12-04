---
item: 7.287.00
test: voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
digest: 73a24a8525c9a96952642021f907b136a067940b7d3194e25ffcf18079212311
verdict: ACCEPT
evaluator: voc-eval/209
author: voc-mp-e/author
sha: 8c628a660
tree: f94880710f787d8b2a1a597283aa2052781fbc1d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8c628a660, the carry's base.

## Break

A delete keeps the recipients' RESPONSE tokens (a later answer still attributed).

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -260,8 +260,6 @@
             person_id = str(row['person_id'])
             batch.delete_item(Key=recipient_key(ask_id, person_id))
             batch.delete_item(Key={'pk': person_partition(person_id, workspace=None), 'sk': f'ASK#{ask_id}'})
-            if isinstance(row.get('response_token_hash'), str):
-                batch.delete_item(Key=hashed_token_key(row['response_token_hash'], RESPONSE_SK))
         batch.delete_item(Key=ask_key(ask_id))
     return len(rows)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py F           [100%]
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:162: in test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
E   AssertionError: assert {'pk': 'TOKEN#f890fc9fb563e383c03597fa037affeab683518bd481d4acc1306d9e0c7ae272', 'sk': 'RESPONSE', 'ask_id': 'ask_8b7018bc1a379683', 'person_id': 'per_9727c06e03a859f8'} is None
E    +  where {'pk': 'TOKEN#f890fc9fb563e383c03597fa037affeab683518bd481d4acc1306d9e0c7ae272', 'sk': 'RESPONSE', 'ask_id': 'ask_8b7018bc1a379683', 'person_id': 'per_9727c06e03a859f8'} = _token(World(participants=dynamodb.Table(name='participants'), requests=dynamodb.Table(name='requests'), projects=dynamodb.Ta...gicMock id='258499222943264'>, invoke=<MagicMock id='258499222944944'>, enrich_invoke=
FAILED voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A delete removes the ask and its response tokens and keeps the unsubscribe link.
- **Real path.** The real participants ask routes, store and send job (`participants_ask_routes.py`, `participants_asks.py`, `participants_send.py`) through the API handler and the job's handler, over the suite's tables and SES stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, counts and rows are the test's literals over its own ask, not values computed.
- **Fails on the break.** With the break (a delete keeps the recipients' RESPONSE tokens (a later answer still attributed)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/209 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree f9488071, at 8c628a660), the first record of this test: the Break, Red and Green above are this run's.
