---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row
digest: 24958bc8bffd418217b08f8e741e5e51d530701df7a525b2b29be9badc47bc05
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `{'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(MARK_KEY),; 'ConditionExpression': 'attribute_not_exists(pk)'}}])` became `])  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -671,8 +671,7 @@
                         'ConditionExpression': 'attribute_exists(pk) AND begins_with(#holder, :prefix)',
                         'ExpressionAttributeNames': {'#holder': 'holder'},
                         'ExpressionAttributeValues': {':prefix': holder_prefix}}},
-            {'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(MARK_KEY),
-                                'ConditionExpression': 'attribute_not_exists(pk)'}}])
+            ])  # voc-eval3 break
     except ClientError as error:
         if cancelled_by_condition(error):
             return False
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row _____
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py:33: in test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row
    assert script.delete_freeze_row(workspaces, script.HOLDER_PREFIX) is False
E   AssertionError: assert True is False
E    +  where True = <function delete_freeze_row at 0xf1fa92f69900>(dynamodb.Table(name='voc-workspaces'), 'migration-m3-')
E    +    where <function delete_freeze_row at 0xf1fa92f69900> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.delete_freeze_row
E    +    and   'migration-m3-' = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.HOLDER_PREFIX

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row
========================= 1 failed, 43 passed in 1.74s =========================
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

voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]

============================== 1 passed in 1.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

`test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row`: as its name says. Real path: M3's lift and its freeze delete (scripts/workspaces/migrate_cutover.py ``delete_freeze_row``, ``lifted``) on moto's voc-workspaces, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
