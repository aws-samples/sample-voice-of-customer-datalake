---
item: 7.480.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_released_only_by_the_workspace_it_names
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_released_only_by_the_workspace_it_names
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

release_token's condition '#ws <= :ws' lets workspace B (id ...D9) release A's (...D8) token, so `not release_token(mine, B)` fails

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -362,7 +362,7 @@
     (shared/ws_repo.py ``_release_naming``'s rule). False, nothing deleted, when it does not (no row, the
     deployment's, another workspace's)."""
     return conditional_write(table.delete_item, Key=hashed_token_key(token_hash, kind),
-                             ConditionExpression='#ws = :ws', ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
+                             ConditionExpression='#ws <= :ws', ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},  # voc-eval break
                              ExpressionAttributeValues={':ws': workspace.ws})
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py F   [100%]
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py:151: in test_a_token_is_released_only_by_the_workspace_it_names
E   AssertionError: assert not True
E    +  where True = release_token(dynamodb.Table(name='test-participants'), '01e6e45a41e503228e0708880dd9bc58859303ac3adfcc49af44c91305c869ec', 'UNSUB', workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E    +    where '01e6e45a41e503228e0708880dd9bc58859303ac3adfcc49af44c91305c869ec' = _hash('nU6Aa5EXzofdyakMqDs0iYDPhiD9ITpB')
FAILED voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_released_only_by_the_workspace_it_names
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

- **Tests the item.** A token is released only by the workspace it names.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (release_token's condition '#ws <= :ws' lets workspace B (id ...D9) release A's (...D8) token, so `not release_token(mine, B)` fails), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
