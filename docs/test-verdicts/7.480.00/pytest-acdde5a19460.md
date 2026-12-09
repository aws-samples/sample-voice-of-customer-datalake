---
item: 7.480.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

remember_token stores a truncated unsub_token_hash on a workspace person, so the remembered (token_hashes, unsub_token_hash) tuple differs

```diff
diff --git a/voc-datalake/lambda/shared/participants_store.py b/voc-datalake/lambda/shared/participants_store.py
--- a/voc-datalake/lambda/shared/participants_store.py
+++ b/voc-datalake/lambda/shared/participants_store.py
@@ -214,7 +214,7 @@
     values: dict[str, Any] = {':h': {token_hash}}
     if unsubscribe:
         expression += ' SET unsub_token_hash = :t'
-        values[':t'] = token_hash
+        values[':t'] = token_hash if workspace is None else token_hash[:32]  # voc-eval break
     scoped_calls(table, workspace).update_item(Key=person_key(person_id, workspace=workspace),
                                                UpdateExpression=expression, ConditionExpression='attribute_exists(pk)',
                                                ExpressionAttributeValues=values)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py F   [100%]
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py:102: in test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there
E   AssertionError: assert ({'3c9cd6085b...e0547117422c') == ({'3c9cd6085b...7ba39ce8de44')
E     
E     At index 1 diff: '3c9cd6085b5ef7eb2273e0547117422c' != '3c9cd6085b5ef7eb2273e0547117422c0891a8af56e05be3e1b97ba39ce8de44'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `participants_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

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

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces tokens name it and are listed and remembered there.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (remember_token stores a truncated unsub_token_hash on a workspace person, so the remembered (token_hashes, unsub_token_hash) tuple differs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
