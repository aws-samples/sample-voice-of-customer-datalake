---
item: 7.513.00
test: voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_deployments_boards_still_admit_when_a_workspace_is_named
digest: ea2130be98233e30a5969606766b0a7707a1b0bf97cf7bb212e1ddcf0a411d0c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: ec9a1890a73410f660affbd716c5bc69e4248fd2
tree: cb4199ab3404c268806ffe626a5d501fda623411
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

The test file run on this break; its section, red at its own assertion:

```
______ test_the_deployments_boards_still_admit_when_a_workspace_is_named _______
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py:178: in test_the_deployments_boards_still_admit_when_a_workspace_is_named
    assert workspace_reads == []
E   AssertionError: assert [{'Key': {'pk...': 'status'}}] == []
E     
E     Left contains 2 more items, first extra item: {'Key': {'pk': 'SLUG#team-b', 'sk': 'META'}, 'ConsistentRead': True, 'ProjectionExpression': '#pk, #sk, #workspace_id,..., 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#workspace_id': 'workspace_id', '#deleted_at': 'deleted_at'}}
E     Use -v to get more diff

FAILED voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_deployments_boards_still_admit_when_a_workspace_is_named
========================= 2 failed, 35 passed in 2.60s =========================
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

voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

Adding a workspace never narrows: the deployment's company board admits example.com, no workspace read. Real path: the board pool's PreSignUp trigger (auth/board_triggers.py) on moto's tables (the slug guard, the status and the workspace's own rows); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
