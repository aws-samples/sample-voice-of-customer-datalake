---
item: 7.480.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_deployment_form_never_attributes_a_workspaces_token
digest: 45391725b850049f54f5c45b1b007f8f8219e1b75f3ba51c1b9e61099a24820d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' tokens get their workspace form: a token row stays TOKEN#{sha} (deployment-wide by design: the emailed link carries the token alone), and a workspace's names its workspace, is liste…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_deployment_form_never_attributes_a_workspaces_token
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

The deployment form refuses only a NULL workspace_id, so a token naming workspace A is attributed (ref returned, not None).

```diff
diff --git a/voc-datalake/lambda/shared/feedback_form_participants.py b/voc-datalake/lambda/shared/feedback_form_participants.py
--- a/voc-datalake/lambda/shared/feedback_form_participants.py
+++ b/voc-datalake/lambda/shared/feedback_form_participants.py
@@ -49,7 +49,7 @@
         row = resolve_token(table, token, RESPONSE_SK)
         # A deployment form attributes the deployment's tokens only: one naming a workspace (or anything in its
         # workspace field) is that workspace's (7.480.00), and its answer is kept unattributed here.
-        if (row is None or not isinstance(row.get('ask_id'), str) or WORKSPACE_FIELD in row
+        if (row is None or not isinstance(row.get('ask_id'), str) or (WORKSPACE_FIELD in row and row.get(WORKSPACE_FIELD) is None)  # voc-eval break
                 or not live_response(table, row, workspace=None)):
             return None
     except (ClientError, BotoCoreError):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py F   [100%]
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py:196: in test_a_deployment_form_never_attributes_a_workspaces_token
E   AssertionError: assert {'person_id': 'per_9ecb5f95a8d8b06b', 'ask_id': 'ask_d139906c4d8d9146'} is None
E    +  where {'person_id': 'per_9ecb5f95a8d8b06b', 'ask_id': 'ask_d139906c4d8d9146'} = <function resolve_participant at 0xf1410d5f16f0>({'participant_token': 'we-EQRY9sAPoqAMi18LS8QOSMS5YFzom'})
E    +    where <function resolve_participant at 0xf1410d5f16f0> = feedback_form_participants.resolve_participant
FAILED voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_deployment_form_never_attributes_a_workspaces_token
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `feedback_form_participants.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

## Reasons

- **Tests the item.** A deployment form never attributes a workspaces token.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the deployment form refuses only a NULL workspace_id, so a token naming workspace A is attributed (ref returned, not None)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.480.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.480.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
