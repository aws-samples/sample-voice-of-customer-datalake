---
item: 7.480.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
digest: b0f725daeb66fce6a22e315abe9c9ea57da3e2b6e6f3b45816d94af4edb89943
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) the token sweep releases only each listed token's RESPONSE row, so the workspace's UNSUB tokens stay live.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1723,7 +1723,7 @@
                            extra={'workspace_id': ctx.scope.ws})
             ctx.count('participant_token_rows_malformed')
             continue
-        released = [_release_one(ctx, token_hash, kind) for kind in (RESPONSE_SK, UNSUBSCRIBE_SK)]   # both tried
+        released = [_release_one(ctx, token_hash, kind) for kind in (RESPONSE_SK,)]  # voc-eval3 break
         ctx.count('participant_tokens_released' if any(released) else 'participant_tokens_not_released')
     # The page's index rows in one batch, once every token they name was released (a stop before it reads them again).
     return _remove(ctx.participants, _keys(batch.rows))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:87: in test_a_whole_delete_leaves_no_token_of_the_workspace
E   assert [False, True, False, True] == [False, False, False, False]
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
========================= 1 failed, 1 warning in 2.62s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.69s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.83s =========================
```

## Reasons

- **Tests the item.** A whole delete leaves no token of the workspace.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the token sweep releases only each listed token's RESPONSE row, so the workspace's UNSUB tokens stay live), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval (its 09:06): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
