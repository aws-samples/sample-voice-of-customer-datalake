---
item: 7.513.00
test: voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_a_list_board_alone_never_reads_the_workspaces_company_domains
digest: c8023b7aac8ec30d0e9b6c393f357e35c63f585a0ea87fa52f98cdb05516a861
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h, the feedback boards' workspace form, B3b (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md; D2; on 7.512.00): the board pool's sign-up admits whom a named workspace's boards admit.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_a_list_board_alone_never_reads_the_workspaces_company_domains
```

## Break

In `voc-datalake/lambda/auth/board_triggers.py`, `if audience['company'] else None)` became `if True else None)  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/auth/board_triggers.py b/voc-datalake/lambda/auth/board_triggers.py
--- a/voc-datalake/lambda/auth/board_triggers.py
+++ b/voc-datalake/lambda/auth/board_triggers.py
@@ -238,7 +238,7 @@
         return False
     # The company domains decide only for a company board: read them only then.
     settings = from_item(table.get_item(Key=workspace_settings_key(workspace_id), ConsistentRead=True).get('Item')
-                         if audience['company'] else None)
+                         if True else None)  # voc-eval3 break
     return board_audience_admits(audience, settings, email_lc)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_list_board_alone_never_reads_the_workspaces_company_domains ______
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py:127: in test_a_list_board_alone_never_reads_the_workspaces_company_domains
    assert workspace_keys == [{'pk': f'WS#{WS_A}#SETTINGS', 'sk': 'board_audience'}] * 2
E   AssertionError: assert [{'pk': 'WS#w...'engagement'}] == [{'pk': 'WS#w...rd_audience'}]
E     
E     At index 1 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} != {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'board_audience'}
E     Left contains 2 more items, first extra item: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'board_audience'}
E     Use -v to get more diff
------------------------------ Captured log call -------------------------------
INFO     auth.board_triggers:board_triggers.py:253 Board sign-up refused: no board or review link admits the address
=========================== short test summary info ============================
FAILED voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_a_list_board_alone_never_reads_the_workspaces_company_domains
============================== 1 failed in 0.42s ===============================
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

`test_a_list_board_alone_never_reads_the_workspaces_company_domains`: as its name says. Real path: the board pool's PreSignUp trigger (auth/board_triggers.py) on moto's tables (the slug guard, the status and the workspace's own rows); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
