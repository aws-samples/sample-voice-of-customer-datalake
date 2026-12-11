---
item: 7.480.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there
digest: 52b7f26dde2f68e7ef310ac6fbcb9492df1e34d4520024933143fa01928f5cae
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
E   AssertionError: assert ({'0309f4ce3f...53bb4783507f') == ({'0309f4ce3f...81d6d50c1c5d')
E     
E     At index 1 diff: '0309f4ce3f428c8ac40e53bb4783507f' != '0309f4ce3f428c8ac40e53bb4783507f8b5f4c079953ad703e1481d6d50c1c5d'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `participants_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.62s =========================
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
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.480.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.480.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
