---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
digest: 0e4c09bc55a22174221daa977b1769548539e7d1341e447f57d1aa6a8540d67e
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

The asks get their workspace form: an ask, its recipients and their mirrors and its listing are a workspace's own (the daily send counts stay the deployment's: one sending account, one quota), every…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `return conditional_write(table.delete_item, Key=hashed_token_key(token_hash, kind),; ConditionExpression='#ws = :ws', ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},; ExpressionAttributeValues={':ws': workspace.ws})` became `return conditional_write(table.delete_item, Key=hashed_token_key(token_hash, kind))  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -361,9 +361,7 @@
     workspace (the deployment's tokens share it), so the condition is what keeps a workspace's delete to its own
     (shared/ws_repo.py ``_release_naming``'s rule). False, nothing deleted, when it does not (no row, the
     deployment's, another workspace's)."""
-    return conditional_write(table.delete_item, Key=hashed_token_key(token_hash, kind),
-                             ConditionExpression='#ws = :ws', ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
-                             ExpressionAttributeValues={':ws': workspace.ws})
+    return conditional_write(table.delete_item, Key=hashed_token_key(token_hash, kind))  # voc-eval3 break
 
 
 def live_response(table: Any, row: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> bool:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope _
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:220: in test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
    assert {(f'TOKEN#{"b" * 64}', 'UNSUB'), (f'TOKEN#{"d" * 64}', 'UNSUB')} <= _keys(table)
E   AssertionError: assert {('TOKEN#bbbb...dd', 'UNSUB')} <= {('AUDIT#dele...00000000001')}
E     
E     Extra items in the left set:
E     ('TOKEN#dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', 'UNSUB')
E     ('TOKEN#bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', 'UNSUB')
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"erase_person:245","message":"Participant erased","timestamp":"2026-12-11 12:00:00,428+0000","service":"test-shared","person_id":"per_0000000000000001","lists":0,"asks":0,"tokens":2,"projects":0,"index_rows_kept":0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:participants_erasure.py:245 Participant erased
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
============================== 1 failed in 0.52s ===============================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

Since 7.480.00 a token holder is erased (its tokens released); a hash on the person whose token row names another workspace, or none (the deployment's), is never deleted by this workspace's erasure. Real path: the participants' asks and erasure (shared/participants_asks.py delete_ask and release_token, shared/participants_erasure.py) over moto's voc-participants; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
