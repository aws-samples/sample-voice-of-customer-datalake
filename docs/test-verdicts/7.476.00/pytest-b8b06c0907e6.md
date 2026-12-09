---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
digest: 7f92717ba49b2fe2806d9f71b8130424689196c02977ae96f360f25abc25e00a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
```

## Break

In `voc-datalake/scripts/workspaces/migrate_mark.py`, `'ConditionExpression': ('#job = :holder AND attribute_not_exists(#released) '; 'AND #locked >= :stale'),` became `'ConditionExpression': ('#job = :holder '; 'AND #locked >= :stale AND (attribute_exists(#released) OR attribute_not_exists(#released))'),`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -101,8 +101,8 @@
                             'ExpressionAttributeNames': {'#holder': 'holder'},
                             'ExpressionAttributeValues': {':freeze_holder': freeze_holder}}},
         {'ConditionCheck': {'TableName': aggregates_table, 'Key': dict(MIGRATION_LOCK_KEY),
-                            'ConditionExpression': ('#job = :holder AND attribute_not_exists(#released) '
-                                                    'AND #locked >= :stale'),
+                            'ConditionExpression': ('#job = :holder '
+                                                    'AND #locked >= :stale AND (attribute_exists(#released) OR attribute_not_exists(#released))'),
                             'ExpressionAttributeNames': {'#job': 'job_id', '#released': 'released_at',
                                                          '#locked': 'locked_at'},
                             'ExpressionAttributeValues': {':holder': holder,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____________ test_a_lock_that_is_not_this_runs_live_hold_is_refused ____________
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:119: in test_a_lock_that_is_not_this_runs_live_hold_is_refused
    assert _write(writer, aws) == 'lock_lost'   # released
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert None == 'lock_lost'
E    +  where None = _write(<module 'migrate_mark' from '<scratch>/voc-datalake/scripts/workspaces/migrate_mark.py'>, {'workspaces': dynamodb.Table(name='voc-workspaces'), 'aggregates': dynamodb.Table(name='voc-aggregates'), 'default': 'ws_01M9DASGMZVMB0NHP9WKEMQ09D'})

FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
========================= 1 failed, 43 passed in 1.86s =========================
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

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

`test_a_lock_that_is_not_this_runs_live_hold_is_refused`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
