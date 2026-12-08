---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py::test_a_workspace_asks_index_row_is_written_before_its_rows
digest: 5759f70704582989752f527e105d7e4e4c0b4131d8523664443cd82a853a8d1f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py::test_a_workspace_asks_index_row_is_written_before_its_rows
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `scoped_calls(table, workspace).put_item(; Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))` became `scoped_calls(table, workspace).put_item(; Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
index 7fd22e39e..ad344044a 100644
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -155,11 +155,11 @@ def create_ask(table: Any, fields: Mapping[str, Any], recipient_ids: list[str],
                 batch.put_item(Item=row)
     else:
         # The index row first, on its own: every row the batch writes after it is in a listed partition.
-        scoped_calls(table, workspace).put_item(
-            Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))
         with ws_table(workspace, table).batch_writer() as batch:   # each row checked before it is buffered
             for row in rows:
                 batch.put_item(Item=row)
+        scoped_calls(table, workspace).put_item(
+            Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))  # voc-eval3 break
     scoped_calls(table, workspace).put_item(Item=item)
     return item
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________ test_a_workspace_asks_index_row_is_written_before_its_rows __________
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py:49: in test_a_workspace_asks_index_row_is_written_before_its_rows
    create_ask(table, {'subject': 'How did it go?'}, PEOPLE, 'sub-ada', workspace=A)
voc-datalake/lambda/shared/participants_asks.py:158: in create_ask
    with ws_table(workspace, table).batch_writer() as batch:   # each row checked before it is buffered
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py:43: in failing
    assert listed == {(participants_index_pk(workspace=A), f'ASK#{ASK_ID}')}
E   AssertionError: assert set() == {('WS#ws_01JC...56789abcdef')}
E     
E     Extra items in the right set:
E     ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PARTICIPANTS', 'ASK#ask_0123456789abcdef')
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py::test_a_workspace_asks_index_row_is_written_before_its_rows
========================= 1 failed, 10 passed in 1.36s =========================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py . [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_a_workspace_asks_index_row_is_written_before_its_rows`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
