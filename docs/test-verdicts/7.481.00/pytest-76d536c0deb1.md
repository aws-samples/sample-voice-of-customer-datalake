---
item: 7.481.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

a workspace's own job walks the deployment's ASKS listing instead of its own WS#{ws}#ASKS

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -431,7 +431,7 @@
     def _asks_page(self, carried: object) -> dict[str, Any]:
         """One page of the job's own scope's asks' listing from ``carried``: the deployment's ``ASKS``, or (a
         workspace's own job, since 7.481.00) its ``WS#{ws}#ASKS``."""
-        return self._scoped_asks_page(carried, job_scope(self._run))
+        return self._scoped_asks_page(carried, None)  # voc-eval break
 
     def _listed_asks_page(self, carried: object, ws: str) -> dict[str, Any]:
         """The deployment's job: one page of a listed workspace's asks' listing (``WS#{ws}#ASKS``, 7.481.00)."""
```

## Red

```
__________ test_a_workspaces_own_erasure_clears_its_asks_senders_only __________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py:57: in test_a_workspaces_own_erasure_clears_its_asks_senders_only
    assert _sender(table, mine, A) is None
E   AssertionError: assert 'partner.contact@example.com' is None
E    +  where 'partner.contact@example.com' = _sender(dynamodb.Table(name='test-participants'), 'ask_6b642bbafe309298', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
============================== 1 failed in 1.32s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
============================== 1 passed in 1.32s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

## Reasons

- **Tests the item.** A workspaces own erasure clears its asks senders only.
- **Real path.** The real retention worker's participants step (lambda/jobs/retention/participants.py) against moto through its own job rows and the workspaces' listing; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace's own job walks the deployment's ASKS listing instead of its own WS#{ws}#ASKS), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.481.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree cef37354 at 0d356a1315af9a2edb09ad8905f28472aead38b0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-mp-g's ARN patch (0d356a131).
