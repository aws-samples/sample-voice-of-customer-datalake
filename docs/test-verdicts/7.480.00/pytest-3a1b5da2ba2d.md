---
item: 7.480.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_ask_delete_releases_its_recipients_tokens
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_ask_delete_releases_its_recipients_tokens
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

A workspace ask's delete never matches a recipient's response_token_hash (bytes, not str), so the RESPONSE token still resolves.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -288,7 +288,7 @@
     record_delete_once(table, kind=ASK_DELETE_KIND, record_id=record_id, target=target, actor=actor, counts=counts)
     if workspace is not None:
         for row in rows:
-            if isinstance(row.get('response_token_hash'), str):
+            if isinstance(row.get('response_token_hash'), bytes):  # voc-eval break
                 release_token(table, row['response_token_hash'], RESPONSE_SK, workspace=workspace)
         delete_many(table, [*(key for row in rows for key in (
             recipient_key(ask_id, str(row['person_id']), workspace=workspace),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py F   [100%]
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py:170: in test_a_workspaces_ask_delete_releases_its_recipients_tokens
E   AssertionError: assert {'pk': 'TOKEN#db383f6dbbd5b1db738055f262e27d3781ed3330c4c3d501be2e0a196ed7bc64', 'sk': 'RESPONSE', 'ask_id': 'ask_ca1193f1070e294d', 'person_id': 'per_52ba8adc30f055c3', ...} is None
E    +  where {'pk': 'TOKEN#db383f6dbbd5b1db738055f262e27d3781ed3330c4c3d501be2e0a196ed7bc64', 'sk': 'RESPONSE', 'ask_id': 'ask_ca1193f1070e294d', 'person_id': 'per_52ba8adc30f055c3', ...} = resolve_token(dynamodb.Table(name='test-participants'), 'q1nRIFEz0M3074cZSN9cj0RXJTu9wunt', 'RESPONSE')
FAILED voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_ask_delete_releases_its_recipients_tokens
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

## Reasons

- **Tests the item.** A workspaces ask delete releases its recipients tokens.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace ask's delete never matches a recipient's response_token_hash (bytes, not str), so the RESPONSE token still resolves), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.480.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
