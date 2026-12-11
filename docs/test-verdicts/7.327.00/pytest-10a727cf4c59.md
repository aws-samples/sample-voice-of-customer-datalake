---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::test_every_call_on_voc_participants_is_one_iam_grants
digest: aa7a6b7b1c59f58dbe8307056271f6478819ede9ab5ed24d2ff7a938b5fa9e40
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::test_every_call_on_voc_participants_is_one_iam_grants
```

## Break

The job's own scope's asks walk switched off: in ParticipantEraser.step, 'if here.get(_ASKS_DONE) is not True:' made 'if False:'. Red at 'assert _sender(people, sent) is None' (the ask still holds the erased address).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -386,7 +386,7 @@
             return following
         if not here.get('listing_done') and self._workspaces is not None:
             return workspaces.listing_page(self._run, self._workspaces, here, self._clock())
-        if here.get(_ASKS_DONE) is not True:
+        if False:  # voc-eval break
             # The job's own scope's asks: the deployment's ``ASKS``, or a workspace's own job's ``WS#{ws}#ASKS``.
             return {**here, **self._asks_page(here.get(_ASKS_AFTER))}
         saved, exists = self._saved(job_scope(self._run), only, set(refused))
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_every_call_on_voc_participants_is_one_iam_grants _____________
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:1643: in test_every_call_on_voc_participants_is_one_iam_grants
    assert _sender(people, sent) is None
E   AssertionError: assert 'partner.contact@example.com' is None
E    +  where 'partner.contact@example.com' = _sender(dynamodb.Table(name='test-participants'), 'ask_9d249a90403f7c1e')
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,487+0000","service":"test-voc","person_id":"per_70adb975013f1f5b","lists":1,"asks":1,"tokens":1,"projects":1,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,529+0000","service":"test-voc","person_id":"per_26f782ef42b29bd3","lists":1,"asks":0,"tokens":0,"projects":1,"index_rows_kept":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,549+0000","service":"test-voc","person_id":"per_8ee2614db7f91c37","lists":1,"asks":0,"tokens":0,"projects":1,"index_rows_kept":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:participants_erasure.py:245 Participant erased
INFO     test-voc:participants_erasure.py:245 Participant erased
INFO     test-voc:participants_erasure.py:245 Participant erased
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::test_every_call_on_voc_participants_is_one_iam_grants
============================== 1 failed in 0.72s ===============================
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

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

The whole erasure, the asks' walk included, run through a client held to the retention role's IAM statements (every call on voc-participants must be one they grant), ends with the ask's sender cleared. Red at that assertion with the walk off: the ask still holds the erased address, so the granted query and update are the path that clears it.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706, run on its staged tree 25b4f4f7) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest, and the code it breaks, so the earlier Break's text is no longer there. This Break is the earlier one's rule on the code as it is now (The guard lost its 'only is None and' part (a workspace's own job now walks its own asks, 7.481.00); the whole condition is still made False). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
