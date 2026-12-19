---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
digest: eec36bcd2b77e352d55f247301d2173c7ab03f69283fc2975198d6044884cef2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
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

The asks get their workspace form: an ask, its recipients and their mirrors and its listing are a workspace's own (the daily send counts stay the deployment's: one sending account, one quota), every…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `scoped_calls(table, workspace).put_item(; Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))` became `pass  # voc-eval3 break: no index row`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -155,8 +155,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:91: in test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
E   AssertionError: assert ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PARTICIPANTS', 'ASK#ask_0123456789abcdef') in {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#ASK#ask_0123456789abcdef', 'META'), ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#ASK#ask_012..._0123456789abcdef'), ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PERSON#per_0000000000000002', 'ASK#ask_0123456789abcdef'), ...}
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 1.18s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

## Reasons

`test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.454.00, for its own evaluator, as voc-eval's 00:05 split of train 31's moved entries by file has it: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
