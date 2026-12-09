---
item: 7.481.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
digest: ad052a3b429e232df41f876a3ca7d5a6682269857d45588dc1818364ba9dd640
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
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
@@ -411,7 +411,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py:97: in test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
E   AssertionError: assert [None, 'partn...le.com', None] == [None, None, None]
E     
E     At index 1 diff: 'partner.contact@example.com' != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `participants.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces asks are walked a page a step across hand overs.
- **Real path.** The real retention worker's participants step (lambda/jobs/retention/participants.py) against moto through its own job rows and the workspaces' listing; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a queued workspace is dropped after its first page of asks even when the listing has more), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.481.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
