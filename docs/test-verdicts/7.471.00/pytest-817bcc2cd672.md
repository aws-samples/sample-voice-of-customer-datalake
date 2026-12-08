---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestAStrictSortBound::test_in_a_workspace_the_item_at_the_cursor_is_left_out
digest: e698492ff8d3688506d10c9b2ef397a749f2629d36d24f56872cfa3f3c348e8f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestAStrictSortBound::test_in_a_workspace_the_item_at_the_cursor_is_left_out
```

## Break

In `voc-datalake/lambda/shared/scoped_query.py`, `return f'{_SORT_NAME} > {low}', {_SORT_NAME: self.attribute}, {low: self.low}` became `return f'{_SORT_NAME} >= {low}', {_SORT_NAME: self.attribute}, {low: self.low}  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/scoped_query.py b/voc-datalake/lambda/shared/scoped_query.py
index ab2d9b767..b78612861 100644
--- a/voc-datalake/lambda/shared/scoped_query.py
+++ b/voc-datalake/lambda/shared/scoped_query.py
@@ -67,7 +67,7 @@ class SortRange:
         if self.op == 'begins_with':
             return f'begins_with({_SORT_NAME}, {low})', {_SORT_NAME: self.attribute}, {low: self.low}
         if self.op == 'gt':
-            return f'{_SORT_NAME} > {low}', {_SORT_NAME: self.attribute}, {low: self.low}
+            return f'{_SORT_NAME} >= {low}', {_SORT_NAME: self.attribute}, {low: self.low}  # voc-eval3 break
         if self.op == 'gte':
             return f'{_SORT_NAME} >= {low}', {_SORT_NAME: self.attribute}, {low: self.low}
         return (f'{_SORT_NAME} BETWEEN {low} AND {high}', {_SORT_NAME: self.attribute},
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestAStrictSortBound.test_in_a_workspace_the_item_at_the_cursor_is_left_out __
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:157: in test_in_a_workspace_the_item_at_the_cursor_is_left_out
    assert [item['sk'] for item in page['Items']] == ['FEEDBACK#b']
E   AssertionError: assert ['FEEDBACK#a', 'FEEDBACK#b'] == ['FEEDBACK#b']
E     
E     At index 0 diff: 'FEEDBACK#a' != 'FEEDBACK#b'
E     Left contains one more item: 'FEEDBACK#b'
E     Use -v to get more diff

FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestAStrictSortBound::test_in_a_workspace_the_item_at_the_cursor_is_left_out
========================= 2 failed, 9 passed in 0.99s ==========================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

`test_in_a_workspace_the_item_at_the_cursor_is_left_out`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
