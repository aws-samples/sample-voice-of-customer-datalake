---
item: 7.481.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
digest: 407c45670d10ac76ed82ad94ebb36228d7eb71b96c0ee671dd30ef1c95285250
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 0d356a1315af9a2edb09ad8905f28472aead38b0
tree: cef37354e41af05cd238c97505969e12e18e2d15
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

a queued workspace is dropped after its first page of asks even when the listing has more

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -412,7 +412,7 @@
         if not todo:
             return None
         part = self._listed_asks_page(here.get(_ASKS_AFTER), todo[0])
-        if part[_ASKS_DONE]:
+        if part[_ASKS_DONE] or part[_ASKS_AFTER] is not None:  # voc-eval break
             return {**here, _ASKS_TODO: todo[1:], _ASKS_AFTER: None}
         return {**here, _ASKS_AFTER: part[_ASKS_AFTER]}
 
```

## Red

```
______ test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs _______
<scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py:97: in test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
    assert [_sender(table, ask_id, scope) for ask_id, scope in asks] == [None, None, None]
E   AssertionError: assert [None, 'partn...le.com', None] == [None, None, None]
E     
E     At index 1 diff: 'partner.contact@example.com' != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
============================== 1 failed in 1.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.30s ===============================
```

## Reasons

- **Tests the item.** A workspaces asks are walked a page a step across hand overs.
- **Real path.** The real retention worker's participants step (lambda/jobs/retention/participants.py) against moto through its own job rows and the workspaces' listing; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a queued workspace is dropped after its first page of asks even when the listing has more), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.481.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree cef37354 at 0d356a1315af9a2edb09ad8905f28472aead38b0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-mp-g's ARN patch (0d356a131).
