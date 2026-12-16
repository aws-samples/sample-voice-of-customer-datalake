---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
digest: 4f413d4c2abd16630449e43a4e316d758d44ce5514403f6d0ebc35f6a7079a2f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
```

## Break

The address compared as stored, not by the guard's rule (any case, spaces around): `guard_address(sender) == self._address` made `sender == self._address` in `jobs/retention/participants.py`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -451,7 +451,7 @@
             ExpressionAttributeNames={'#k': 'pk', '#sk': 'sk', '#e': SENDER_EMAIL_FIELD}, **resume)
         for row in page.get('Items', []):
             sender = row.get(SENDER_EMAIL_FIELD)
-            if isinstance(sender, str) and guard_address(sender) == self._address:
+            if isinstance(sender, str) and sender == self._address:
                 self._clear_sender(row, sender, scope)
         last = page.get('LastEvaluatedKey')
         return {_ASKS_AFTER: last, _ASKS_DONE: last is None}
```

## Red

```
_ TestTheAsksSenders.test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:315: in test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
    assert [_sender(people, ask_id) for ask_id in mine] == [None, None]
E   AssertionError: assert [None, 'Partn...@Example.COM'] == [None, None]
E     
E     At index 1 diff: 'Partner.Contact@Example.COM' != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

The release's promise: the real erasure job over moto's tables clears the erased address from each ask whose sender it is, spelled in another case or with spaces too, records each ask cleared (the record naming the ask, the job and the field, not the address) and counts them; other asks keep theirs. Red on the case break: the differently spelled ask keeps the address.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
