---
item: 7.481.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

a workspace's own job walks the deployment's ASKS listing instead of its own WS#{ws}#ASKS

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -430,7 +430,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py:57: in test_a_workspaces_own_erasure_clears_its_asks_senders_only
E   AssertionError: assert 'partner.contact@example.com' is None
E    +  where 'partner.contact@example.com' = _sender(dynamodb.Table(name='test-participants'), 'ask_2cd8cd58569abcf0', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py::test_a_workspaces_own_erasure_clears_its_asks_senders_only
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `participants.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure_workspace_senders.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces own erasure clears its asks senders only.
- **Real path.** The real retention worker's participants step (lambda/jobs/retention/participants.py) against moto through its own job rows and the workspaces' listing; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace's own job walks the deployment's ASKS listing instead of its own WS#{ws}#ASKS), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.481.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
