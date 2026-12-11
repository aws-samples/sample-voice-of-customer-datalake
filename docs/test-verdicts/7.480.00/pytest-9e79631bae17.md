---
item: 7.480.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) the token sweep releases only each listed token's RESPONSE row, so the workspace's UNSUB tokens stay live

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
index adc47cecb..b8ce1f071 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1338,7 +1338,7 @@ def _release_tokens(ctx: Context, batch: Batch) -> int:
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_whole_delete_leaves_no_token_of_the_workspace _____________
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:87: in test_a_whole_delete_leaves_no_token_of_the_workspace
    assert [_live(world, token) for token in tokens['mine']] == [False] * 4
E   assert [False, True, False, True] == [False, False, False, False]
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"WARNING","location":"<module>:331","message":"IDEMPOTENCY_TABLE not configured - a redelivered stream record will move these counters a second time","timestamp":"2026-12-11 12:00:00,291+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log setup ------------------------------
WARNING  test-voc:handler.py:331 IDEMPOTENCY_TABLE not configured - a redelivered stream record will move these counters a second time
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_release_tokens:1697","message":"Workspace delete skipped an index row not shaped like a token","timestamp":"2026-12-11 12:00:02,063+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"_complete:500","message":"Workspace deleted","timestamp":"2026-12-11 12:00:02,723+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8","counts":{"credentials":2,"tombstones_written":18,"feedback":14,"counters":59,"source_runs":2,"failures":1,"circuits":1,"logs":2,"scraper_runs":2,"plugin_configs":2,"feedback_forms":2,"import_runs":2,"erasure_jobs":2,"web_review_methods":1,"watermarks":2,"memory_events":8,"memory":6,"export_uploads_aborted":1,"exports":1,"uploads_aborted":1,"objects":9,"import_uploads_aborted":1,"import_objects":5,"projects":5,"project_claims_released":1,"project_ids":1,"participant_tokens_not_released":2,"participant_tokens_released":2,"participant_token_rows_malformed":1,"participant_tokens":5,"participants":28,"engineering_not_its_scope":1,"engineering_agents_not_its_scope":1,"conversations":12,"control_rows":9,"work_partition":180}}
------------------------------ Captured log call -------------------------------
WARNING  test-voc:sweeps.py:1697 Workspace delete skipped an index row not shaped like a token
INFO     test-voc:handler.py:500 Workspace deleted
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_whole_delete_leaves_no_token_of_the_workspace
============================== 1 failed in 2.83s ===============================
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

============================== 1 passed in 2.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 2.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 2.86s ===============================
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
