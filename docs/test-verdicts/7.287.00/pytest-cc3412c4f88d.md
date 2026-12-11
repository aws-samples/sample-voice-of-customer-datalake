---
item: 7.287.00
test: voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_nothing_writes_to_a_deleted_ask_and_a_retried_delete_keeps_the_first_tombstone
digest: e68484b0cf47ba9c961fb3a2943565426e7742ee9a3134b9e9cacf003fbfcc12
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_nothing_writes_to_a_deleted_ask_and_a_retried_delete_keeps_the_first_tombstone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8c628a660, the carry's base.

## Break

The job's status write overwrites a cancel.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -262,7 +262,7 @@
     cancel between the job's read and this write, or after its last send, always stands) or deleted; False then."""
     return conditional_write(scoped_calls(table, workspace).update_item, Key=ask_key(ask_id, workspace=workspace),
                              UpdateExpression='SET #s = :s, updated_at = :now',
-                             ConditionExpression='attribute_exists(pk) AND #s <> :c',
+                             ConditionExpression='attribute_exists(pk) OR #s <> :c',
                              ExpressionAttributeNames={'#s': 'status'},
                              ExpressionAttributeValues={':s': status, ':c': ASK_CANCELLED, ':now': now_iso()})
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py F           [100%]
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:279: in test_nothing_writes_to_a_deleted_ask_and_a_retried_delete_keeps_the_first_tombstone
E   AssertionError: assert True is False
E    +  where True = <function finish_ask at 0xe7cbe514d900>(dynamodb.Table(name='participants'), 'ask_21a193a4768c41e4', 'sent', workspace=None)
E    +    where dynamodb.Table(name='participants') = World(participants=dynamodb.Table(name='participants'), requests=dynamodb.Table(name='requests'), projects=dynamodb.Ta...gicMock id='254862908263120'>, invoke=<MagicMock id='254862908264800'>, enrich_invoke=<MagicMock id='254862908265472'>).participants
FAILED voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_nothing_writes_to_a_deleted_ask_and_a_retried_delete_keeps_the_first_tombstone
========================= 1 failed, 1 warning in 0.84s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Nothing writes to a deleted ask and a retried delete keeps the first tombstone.
- **Real path.** The real participants ask routes, store and send job (`participants_ask_routes.py`, `participants_asks.py`, `participants_send.py`) through the API handler and the job's handler, over the suite's tables and SES stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, counts and rows are the test's literals over its own ask, not values computed.
- **Fails on the break.** With the break (the job's status write overwrites a cancel), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/209 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree f9488071, at 8c628a660), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.287.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.287.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.287.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
