---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
digest: eec36bcd2b77e352d55f247301d2173c7ab03f69283fc2975198d6044884cef2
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:220: in test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
E   AssertionError: assert {('TOKEN#bbbb...dd', 'UNSUB')} <= {('AUDIT#dele...00000000001')}
E     
E     Extra items in the left set:
E     ('TOKEN#dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', 'UNSUB')
E     ('TOKEN#bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', 'UNSUB')
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

## Reasons

Since 7.480.00 a token holder is erased (its tokens released); a hash on the person whose token row names another workspace, or none (the deployment's), is never deleted by this workspace's erasure. Real path: the participants' asks and erasure (shared/participants_asks.py delete_ask and release_token, shared/participants_erasure.py) over moto's voc-participants; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
