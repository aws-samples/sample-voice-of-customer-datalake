---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
digest: 046f77828f34d40abce01a936cd1abd4110e7eef8a044fe4fe9ee4dec20dc8ad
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `scoped_calls(table, workspace).put_item(; Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))` became `pass  # voc-eval3 break: no index row`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
index 7fd22e39e..27ae22b70 100644
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -155,8 +155,7 @@ def create_ask(table: Any, fields: Mapping[str, Any], recipient_ids: list[str],
                 batch.put_item(Item=row)
     else:
         # The index row first, on its own: every row the batch writes after it is in a listed partition.
-        scoped_calls(table, workspace).put_item(
-            Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))
+        pass  # voc-eval3 break: no index row
         with ws_table(workspace, table).batch_writer() as batch:   # each row checked before it is buffered
             for row in rows:
                 batch.put_item(Item=row)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first _
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:92: in test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
    assert (participants_index_pk(workspace=A), f'ASK#{ASK_ID}') in keys
E   AssertionError: assert ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PARTICIPANTS', 'ASK#ask_0123456789abcdef') in {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#ASK#ask_0123456789abcdef', 'META'), ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#ASK#ask_012..._0123456789abcdef'), ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PERSON#per_0000000000000002', 'ASK#ask_0123456789abcdef'), ...}

FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
========================= 3 failed, 8 passed in 1.34s ==========================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

`test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
