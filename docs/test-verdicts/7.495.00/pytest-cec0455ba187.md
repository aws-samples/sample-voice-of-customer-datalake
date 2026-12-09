---
item: 7.495.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
digest: bd054903f82cd07ff328d85050727563fa97665cb5c527deb836c555924c0c0b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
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
index adc47cecb..4e81e3bfa 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1326,11 +1326,8 @@ def _release_tokens(ctx: Context, batch: Batch) -> int:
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
@@ -1338,8 +1335,9 @@ def _release_tokens(ctx: Context, batch: Batch) -> int:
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

The test file run on this break; its section, red at its own assertion:

```
_ test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released _
voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py:104: in test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
    assert (delete.ctx.counts.get('participant_tokens_released'),
E   assert (4, 6) == (4, 1)
E     
E     At index 1 diff: 6 != 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py::test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released
========================= 2 failed, 2 passed in 3.52s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 1.27s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 1.26s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_participant_tokens_sweep.py . [100%]

============================== 1 passed in 1.30s ===============================
```

## Reasons

An index row whose token is gone already (or was never the workspace's) releases nothing: counted once. Real path: the workspace delete's token sweep (jobs/workspace_delete/sweeps.py) and M2's participant-asks copy step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the rule it holds; written here, at the frozen sha.
