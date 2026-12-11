---
item: 7.480.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
digest: eac1fcf60d44a77d9e99daebd128725723712799a86bc450143edab090ba3f0e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_the_token_sweep_releases_the_workspaces_tokens_and_no_other _______
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:81: in test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
    assert (delete.ctx.counts.get('participant_tokens_released'), delete.ctx.counts.get('participant_tokens_not_released'),
E   assert (4, 1, None) == (4, None, 1)
E     
E     At index 1 diff: 1 != None
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"WARNING","location":"<module>:331","message":"IDEMPOTENCY_TABLE not configured - a redelivered stream record will move these counters a second time","timestamp":"2026-12-11 12:00:00,286+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log setup ------------------------------
WARNING  test-voc:handler.py:331 IDEMPOTENCY_TABLE not configured - a redelivered stream record will move these counters a second time
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_the_token_sweep_releases_the_workspaces_tokens_and_no_other
============================== 1 failed in 1.27s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 1.28s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 1.28s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 1.28s ===============================
```

## Reasons

- **Tests the item.** The token sweep releases the workspaces tokens and no other.
- **Real path.** The real participants' token store, asks and erasure (lambda/shared/participants_asks.py, participants_keys.py, participants_erasure.py, feedback_form_participants.py) and the workspace delete's sweeps against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (indexed_token returns any TOKEN# suffix, so indexed_token({'sk': 'TOKEN#not-a-hash'}) is 'not-a-hash', not None), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.480.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval (its 09:06): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
