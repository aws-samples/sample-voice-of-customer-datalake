---
item: 7.480.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_ask_delete_releases_its_recipients_tokens
digest: 588078338112faf1176126f32476dc79a200a4acf6822f4013c30caaa238c715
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

The participants' tokens get their workspace form: a token row stays TOKEN#{sha} (deployment-wide by design: the emailed link carries the token alone), and a workspace's names its workspace, is liste…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_ask_delete_releases_its_recipients_tokens
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

a workspace ask's delete never matches a recipient's response_token_hash (bytes, not str), so the RESPONSE token still resolves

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
E   AssertionError: assert {'pk': 'TOKEN#be66415dbe655909c8ed431482380187ca35e4c33f6af4f2ddd1e4faa448291c', 'sk': 'RESPONSE', 'ask_id': 'ask_8c19301d3f02b001', 'person_id': 'per_d68bf973bd3dd16f', ...} is None
E    +  where {'pk': 'TOKEN#be66415dbe655909c8ed431482380187ca35e4c33f6af4f2ddd1e4faa448291c', 'sk': 'RESPONSE', 'ask_id': 'ask_8c19301d3f02b001', 'person_id': 'per_d68bf973bd3dd16f', ...} = resolve_token(dynamodb.Table(name='test-participants'), '_jY6esKVFr_8FJzUvQMMIcLpPqzpeYlU', 'RESPONSE')
FAILED voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_ask_delete_releases_its_recipients_tokens
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces ask delete releases its recipients tokens.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace ask's delete never matches a recipient's response_token_hash (bytes, not str), so the RESPONSE token still resolves), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
