---
item: 7.480.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_runs_before_the_participants_index_is_dropped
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_runs_before_the_participants_index_is_dropped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

the participant_tokens entry runs after the participants entry (which drops the index), so the order assertion fails and a whole delete leaves the tokens

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1585,9 +1585,9 @@
     # LAST, so a stopped sweep resumes from it (a project's links to them went with its partition, above). Keys only.
     # The workspace's tokens (7.480.00): each one its index lists released (deployment-wide rows naming the
     # workspace, each only while it does), then its index row; before the participants entry drops the index.
-    Sweep('participant_tokens', 'participants', _token_pages, _release_tokens,
+    owner_list_sweep('participants', OWNER_LISTS['participants']),  # voc-eval break
+    Sweep('participant_tokens', 'participants', _token_pages, _release_tokens,  # voc-eval break
           grants=('participants', 'participantTokens')),
-    owner_list_sweep('participants', OWNER_LISTS['participants']),
     _family('participant_settings'),
     # The Documents Library (7.62.00): each item's passages, then the library partition LAST (OWNER_LISTS above).
     owner_list_sweep('library', OWNER_LISTS['library']),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:92: in test_the_token_sweep_runs_before_the_participants_index_is_dropped
E   AssertionError: assert 29 < 28
E    +  where 29 = <built-in method index of list object at 0xfef7f93a1bc0>('participant_tokens')
E    +    where <built-in method index of list object at 0xfef7f93a1bc0> = ['credentials', 'feedback', 'counters', 'source_runs', 'failures', 'circuits', ...].index
E    +  and   28 = <built-in method index of list object at 0xfef7f93a1bc0>('participants')
E    +    where <built-in method index of list object at 0xfef7f93a1bc0> = ['credentials', 'feedback', 'counters', 'source_runs', 'failures', 'circuits', ...].index
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_runs_before_the_participants_index_is_dropped
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The token sweep runs before the participants index is dropped.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the participant_tokens entry runs after the participants entry (which drops the index), so the order assertion fails and a whole delete leaves the tokens), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
