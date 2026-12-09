---
item: 7.513.00
test: voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_named_workspaces_boards_admit_what_the_deployments_refuse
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_named_workspaces_boards_admit_what_the_deployments_refuse
```

## Break

In `voc-datalake/lambda/auth/board_triggers.py`, `settings = from_item(table.get_item(Key=workspace_settings_key(workspace_id), ConsistentRead=True).get('Item')` became `settings = from_item(table.get_item(Key=dict(SETTINGS_KEY), ConsistentRead=True).get('Item')`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/auth/board_triggers.py b/voc-datalake/lambda/auth/board_triggers.py
--- a/voc-datalake/lambda/auth/board_triggers.py
+++ b/voc-datalake/lambda/auth/board_triggers.py
@@ -237,7 +237,7 @@
     if audience is None:
         return False
     # The company domains decide only for a company board: read them only then.
-    settings = from_item(table.get_item(Key=workspace_settings_key(workspace_id), ConsistentRead=True).get('Item')
+    settings = from_item(table.get_item(Key=dict(SETTINGS_KEY), ConsistentRead=True).get('Item')
                          if audience['company'] else None)
     return board_audience_admits(audience, settings, email_lc)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_the_named_workspaces_boards_admit_what_the_deployments_refuse ______
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py:116: in test_the_named_workspaces_boards_admit_what_the_deployments_refuse
    assert [call['Key'] for call in participant_reads] == [SETTINGS_KEY, BOARD_AUDIENCE_KEY,
E   AssertionError: assert [{'pk': 'SETT...'engagement'}] == [{'pk': 'SETT...'engagement'}]
E     
E     At index 3 diff: {'pk': 'SETTINGS', 'sk': 'engagement'} != {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_the_named_workspaces_boards_admit_what_the_deployments_refuse
========================= 2 failed, 35 passed in 2.54s =========================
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

============================== 1 passed in 0.38s ===============================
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

============================== 1 passed in 0.38s ===============================
```

## Reasons

The deployment's rows first (they refuse), then the guard, the status and the workspace's own two rows. Real path: the board pool's PreSignUp trigger (auth/board_triggers.py) on moto's tables (the slug guard, the status and the workspace's own rows); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
