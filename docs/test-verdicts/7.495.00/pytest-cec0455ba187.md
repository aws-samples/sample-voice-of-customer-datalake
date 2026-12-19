---
item: 7.495.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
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

The reviews' follow-ups to the participant asks (train 31's 7.480.00 to 7.482.00, working 7.483.00 to 7.485.00).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
```

## Break

7.495.00's change to `voc-datalake/lambda/jobs/workspace_delete/sweeps.py` reverted (commit 418943abe, applied in reverse): each token counted once per kind again. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1711,11 +1711,8 @@
     """For each listed token: its ``RESPONSE`` and ``UNSUB`` rows (``TOKEN#{sha}``, deployment-wide by design) each
     released only while it names this workspace (``release_token``'s condition: IAM reaches every ``TOKEN#`` row, the
     deployment's own included, so this condition is what keeps the delete to the workspace's tokens), then its index
-    row. Counted once a token: released when either kind's row named the workspace (a hash is one token, of one
-    kind: the other kind has no row), else ``participant_tokens_not_released`` (no row naming it: gone already, the
-    deployment's or another workspace's). A row not shaped like a token's is counted
-    (``participant_token_rows_malformed``) and deleted, nothing else touched. Runs before the participants entry,
-    which drops the index."""
+    row. A row not shaped like a token's is counted (``participant_token_rows_malformed``) and deleted, nothing else
+    touched. Runs before the participants entry, which drops the index."""
     for row in batch.rows:
         token_hash = indexed_token(row)
         if token_hash is None:
@@ -1723,8 +1720,9 @@
                            extra={'workspace_id': ctx.scope.ws})
             ctx.count('participant_token_rows_malformed')
             continue
-        released = [_release_one(ctx, token_hash, kind) for kind in (RESPONSE_SK, UNSUBSCRIBE_SK)]   # both tried
-        ctx.count('participant_tokens_released' if any(released) else 'participant_tokens_not_released')
+        for kind in (RESPONSE_SK, UNSUBSCRIBE_SK):
+            released = _release_one(ctx, token_hash, kind)
+            ctx.count('participant_tokens_released' if released else 'participant_tokens_not_released')
     # The page's index rows in one batch, once every token they name was released (a stop before it reads them again).
     return _remove(ctx.participants, _keys(batch.rows))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:104: in test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
E   assert (4, 6) == (4, 1)
E     
E     At index 1 diff: 6 != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
========================= 1 failed, 1 warning in 1.21s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 1.17s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 1.18s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]
========================= 1 passed, 1 warning in 1.17s =========================
```

## Reasons

An index row whose token is gone already (or was never the workspace's) releases nothing: counted once. Real path: the workspace delete's token sweep (jobs/workspace_delete/sweeps.py) and M2's participant-asks copy step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the rule it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
