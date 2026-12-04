---
item: 7.287.00
test: voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
digest: cf05e6a227d0fb5913db88002b92735e68081ac154277990a75d0edad2bf51bc
verdict: ACCEPT
evaluator: voc-eval/212
author: voc-mp-e/author
sha: d3f02b10e
tree: 97b4b770cc4a60d89caf9c7f60c896eb9e47d0fb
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
@@ -239,8 +239,6 @@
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
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:230: in test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
E   AssertionError: assert {'pk': 'TOKEN#c8db45ef65904a3e83703c85d402a013986fc996f96c487081c11007a5d83bfa', 'sk': 'RESPONSE', 'ask_id': 'ask_f53c83d82614602b', 'person_id': 'per_fffae76437f6c390'} is None
E    +  where {'pk': 'TOKEN#c8db45ef65904a3e83703c85d402a013986fc996f96c487081c11007a5d83bfa', 'sk': 'RESPONSE', 'ask_id': 'ask_f53c83d82614602b', 'person_id': 'per_fffae76437f6c390'} = _token(World(participants=dynamodb.Table(name='participants'), requests=dynamodb.Table(name='requests'), projects=dynamodb.Ta...gicMock id='273563199911120'>, invoke=<MagicMock id='273563199912800'>, enrich_invoke=
FAILED voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 1.40s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.75s =========================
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
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
