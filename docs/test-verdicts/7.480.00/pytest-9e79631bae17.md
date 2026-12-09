---
item: 7.480.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
digest: add268280c8aa6a372e82b826f17d5361ac649f56e05b48e7c0dba2b4c68f924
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

the token sweep releases only each listed token's RESPONSE row, so the workspace's UNSUB tokens stay live

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1335,7 +1335,7 @@
                            extra={'workspace_id': ctx.scope.ws})
             ctx.count('participant_token_rows_malformed')
             continue
-        for kind in (RESPONSE_SK, UNSUBSCRIBE_SK):
+        for kind in (RESPONSE_SK,):  # voc-eval break
             released = _release_one(ctx, token_hash, kind)
             ctx.count('participant_tokens_released' if released else 'participant_tokens_not_released')
     # The page's index rows in one batch, once every token they name was released (a stop before it reads them again).
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:86: in test_a_whole_delete_leaves_no_token_of_the_workspace
E   assert [False, True, False, True] == [False, False, False, False]
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
========================= 1 failed, 1 warning in 2.79s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 3.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A whole delete leaves no token of the workspace.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the token sweep releases only each listed token's RESPONSE row, so the workspace's UNSUB tokens stay live), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
