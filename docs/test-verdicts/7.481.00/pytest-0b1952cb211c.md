---
item: 7.481.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_the_deployments_erasure_clears_every_listed_workspaces_asks_senders
digest: e45b73da43b24d9a4691c11604273e221bd9b55fe347bd9dafba326250e15818
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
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

The erasure by email reaches an ask sender's address in every workspace's asks listing, not only the deployment's (the Mac's 19:43 blocker families, participant_asks: A2a, the precondition of M2's co…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_the_deployments_erasure_clears_every_listed_workspaces_asks_senders
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

the deployment's job never queues a listed page's workspaces for their asks' listings

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -406,7 +406,7 @@
         if page:
             scopes = [scope_from_message({WORKSPACE_FIELD: ws}) for ws in page]
             # The deployment's job also walks each of these workspaces' asks, once their people are resolved.
-            queued = {_ASKS_TODO: [*todo, *page]} if only is None else {}
+            queued = {}  # voc-eval break
             return {**here, 'ws': [], 'at': {}, _PENDING: self._resolve(scopes), **queued}
         if not todo:
             return None
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_the_deployments_erasure_clears_every_listed_workspaces_asks_senders ___
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py:74: in test_the_deployments_erasure_clears_every_listed_workspaces_asks_senders
    assert [_sender(table, ask_id, scope) for ask_id, scope in cleared] == [None, None, None]
E   AssertionError: assert [None, 'partn...@example.com'] == [None, None, None]
E     
E     At index 1 diff: 'partner.contact@example.com' != None
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,532+0000","service":"test-voc","person_id":"per_233f54218750c1f7","lists":1,"asks":0,"tokens":0,"projects":1,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,578+0000","service":"test-voc","person_id":"per_d4581fdae9a17606","lists":1,"asks":0,"tokens":0,"projects":1,"index_rows_kept":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,601+0000","service":"test-voc","person_id":"per_44e38c0821028437","lists":1,"asks":0,"tokens":0,"projects":1,"index_rows_kept":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:participants_erasure.py:245 Participant erased
INFO     test-voc:participants_erasure.py:245 Participant erased
INFO     test-voc:participants_erasure.py:245 Participant erased
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_the_deployments_erasure_clears_every_listed_workspaces_asks_senders
============================== 1 failed in 0.77s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

- **Tests the item.** The deployments erasure clears every listed workspaces asks senders.
- **Real path.** The real retention worker's participants step (lambda/jobs/retention/participants.py) against moto through its own job rows and the workspaces' listing; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the deployment's job never queues a listed page's workspaces for their asks' listings), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.481.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
