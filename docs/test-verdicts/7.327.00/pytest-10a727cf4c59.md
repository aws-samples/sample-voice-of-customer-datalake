---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::test_every_call_on_voc_participants_is_one_iam_grants
digest: 1540b8bd26ec073c7d8602d3ed62b5c7598f030095228dc8bd918c62870d89f0
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: ec9a1890a73410f660affbd716c5bc69e4248fd2
tree: cb4199ab3404c268806ffe626a5d501fda623411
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
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:1638: in test_every_call_on_voc_participants_is_one_iam_grants
    assert _sender(people, sent) is None
E   AssertionError: assert 'partner.contact@example.com' is None
E    +  where 'partner.contact@example.com' = _sender(dynamodb.Table(name='test-participants'), 'ask_51d72d77272a3ccb')
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-09 12:00:00,440+0000","service":"test-voc","person_id":"per_f06f38265d33fb19","lists":1,"asks":1,"tokens":1,"projects":1,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-09 12:00:00,482+0000","service":"test-voc","person_id":"per_787232e229f682a5","lists":1,"asks":0,"tokens":0,"projects":1,"index_rows_kept":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-09 12:00:00,501+0000","service":"test-voc","person_id":"per_95cbf37421460e28","lists":1,"asks":0,"tokens":0,"projects":1,"index_rows_kept":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:participants_erasure.py:245 Participant erased
INFO     test-voc:participants_erasure.py:245 Participant erased
INFO     test-voc:participants_erasure.py:245 Participant erased
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::test_every_call_on_voc_participants_is_one_iam_grants
============================== 1 failed in 0.66s ===============================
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

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.60s ===============================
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
