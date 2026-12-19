---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py::test_a_workspace_asks_index_row_is_written_before_its_rows
digest: de09b20f66bc3e0c145359dae6f90d4d3c8afa9c75ddb42e2e04c28c2e029de5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py::test_a_workspace_asks_index_row_is_written_before_its_rows
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `scoped_calls(table, workspace).put_item(; Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))` became `scoped_calls(table, workspace).put_item(; Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -155,11 +155,11 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py F [100%]
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py:49: in test_a_workspace_asks_index_row_is_written_before_its_rows
voc-datalake/lambda/shared/participants_asks.py:158: in create_ask
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py:43: in failing
E   AssertionError: assert set() == {('WS#ws_01JC...56789abcdef')}
E     
E     Extra items in the right set:
E     ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PARTICIPANTS', 'ASK#ask_0123456789abcdef')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py::test_a_workspace_asks_index_row_is_written_before_its_rows
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py . [100%]
========================= 1 passed, 1 warning in 1.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace_order.py . [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

## Reasons

`test_a_workspace_asks_index_row_is_written_before_its_rows`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.454.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
