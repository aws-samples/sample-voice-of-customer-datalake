---
item: 7.480.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

indexed_token returns any TOKEN# suffix, so indexed_token({'sk': 'TOKEN#not-a-hash'}) is 'not-a-hash', not None

```diff
diff --git a/voc-datalake/lambda/shared/participants_keys.py b/voc-datalake/lambda/shared/participants_keys.py
--- a/voc-datalake/lambda/shared/participants_keys.py
+++ b/voc-datalake/lambda/shared/participants_keys.py
@@ -163,7 +163,7 @@
     if not isinstance(sort_key, str) or not sort_key.startswith(TOKEN_INDEX_PREFIX):
         return None
     token_hash = sort_key.removeprefix(TOKEN_INDEX_PREFIX)
-    return token_hash if SHA256_HEX_RE.fullmatch(token_hash) else None
+    return token_hash if token_hash else None  # voc-eval break
 
 
 def participants_index_key(partition: str, *, workspace: WorkspaceScope) -> dict[str, str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:80: in test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
E   assert (4, 6, None) == (4, 4, 1)
E     
E     At index 1 diff: 6 != 4
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
========================= 1 failed, 1 warning in 1.32s =========================
```

## Green

After `participants_keys.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The token sweep releases the workspaces tokens and no other.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (indexed_token returns any TOKEN# suffix, so indexed_token({'sk': 'TOKEN#not-a-hash'}) is 'not-a-hash', not None), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
