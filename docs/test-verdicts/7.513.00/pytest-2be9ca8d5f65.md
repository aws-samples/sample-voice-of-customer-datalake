---
item: 7.513.00
test: voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_deployments_boards_still_admit_when_a_workspace_is_named
digest: 70b617a5a5445d42eb01ebffacd8223864ac0cf9d8326edd23dfb5c55f7c4c1a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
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

3h, the feedback boards' workspace form, B3b (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md; D2; on 7.512.00): the board pool's sign-up admits whom a named workspace's boards admit.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_deployments_boards_still_admit_when_a_workspace_is_named
```

## Break

In `voc-datalake/lambda/auth/board_triggers.py`, `if (not _review_link_admits(event, email_lc) and not _boards_admit(email_lc)` became `if (not _review_link_admits(event, email_lc) and not (_boards_admit(email_lc) and _named_workspace(event) is None)  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/auth/board_triggers.py b/voc-datalake/lambda/auth/board_triggers.py
--- a/voc-datalake/lambda/auth/board_triggers.py
+++ b/voc-datalake/lambda/auth/board_triggers.py
@@ -248,7 +248,7 @@
     if not email_lc:
         logger.info('Board sign-up refused: no address')
         raise SignUpRefusedError
-    if (not _review_link_admits(event, email_lc) and not _boards_admit(email_lc)
+    if (not _review_link_admits(event, email_lc) and not (_boards_admit(email_lc) and _named_workspace(event) is None)  # voc-eval3 break
             and not _workspace_boards_admit(event, email_lc)):
         logger.info('Board sign-up refused: no board or review link admits the address')
         raise SignUpRefusedError
```

## Red

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py F   [100%]
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py:178: in test_the_deployments_boards_still_admit_when_a_workspace_is_named
E   AssertionError: assert [{'Key': {'pk...': 'status'}}] == []
E     
E     Left contains 2 more items, first extra item: {'Key': {'pk': 'SLUG#team-b', 'sk': 'META'}, 'ConsistentRead': True, 'ProjectionExpression': '#pk, #sk, #workspace_id,..., 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#workspace_id': 'workspace_id', '#deleted_at': 'deleted_at'}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_deployments_boards_still_admit_when_a_workspace_is_named
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `board_triggers.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

Adding a workspace never narrows: the deployment's company board admits example.com, no workspace read. Real path: the board pool's PreSignUp trigger (auth/board_triggers.py) on moto's tables (the slug guard, the status and the workspace's own rows); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
