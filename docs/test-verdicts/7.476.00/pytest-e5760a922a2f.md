---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_freeze_another_run_holds_is_refused_and_nothing_written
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_freeze_another_run_holds_is_refused_and_nothing_written
```

## Break

In `voc-datalake/scripts/workspaces/migrate_mark.py`, `'ConditionExpression': '#holder = :freeze_holder',` became `'ConditionExpression': '#holder = :freeze_holder OR #holder <> :freeze_holder',`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -97,7 +97,7 @@
     return [
         {'Put': {'TableName': workspaces_table, 'Item': dict(row), 'ConditionExpression': 'attribute_not_exists(pk)'}},
         {'ConditionCheck': {'TableName': workspaces_table, 'Key': dict(FREEZE_KEY),
-                            'ConditionExpression': '#holder = :freeze_holder',
+                            'ConditionExpression': '#holder = :freeze_holder OR #holder <> :freeze_holder',
                             'ExpressionAttributeNames': {'#holder': 'holder'},
                             'ExpressionAttributeValues': {':freeze_holder': freeze_holder}}},
         {'ConditionCheck': {'TableName': aggregates_table, 'Key': dict(MIGRATION_LOCK_KEY),
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_freeze_another_run_holds_is_refused_and_nothing_written ________
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:111: in test_a_freeze_another_run_holds_is_refused_and_nothing_written
    assert _write(writer, aws, freeze_holder='migration-m3-earlier') == 'freeze_foreign'
E   AssertionError: assert None == 'freeze_foreign'
E    +  where None = _write(<module 'migrate_mark' from '<scratch>/voc-datalake/scripts/workspaces/migrate_mark.py'>, {'workspaces': dynamodb.Table(name='voc-workspaces'), 'aggregates': dynamodb.Table(name='voc-aggregates'), 'default': 'ws_01M9DASGH6Z96FSRSPN6QVYDRG'}, freeze_holder='migration-m3-earlier')

FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_freeze_another_run_holds_is_refused_and_nothing_written
========================= 1 failed, 43 passed in 1.79s =========================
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

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_a_freeze_another_run_holds_is_refused_and_nothing_written`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
