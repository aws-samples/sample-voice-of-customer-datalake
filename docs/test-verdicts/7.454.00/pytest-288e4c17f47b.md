---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `return sum(settle_recipient(table, ask_id, str(row['person_id']), RCPT_CANCELLED, workspace=workspace)` became `return sum(settle_recipient(table, ask_id, str(row['person_id']), RCPT_CANCELLED, workspace=None)`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -253,7 +253,7 @@
     """Settle every still-queued recipient of a cancelled ask ``cancelled``; how many it settled (at most every
     recipient: an ask holds at most ``MAX_RECIPIENTS``)."""
     rows = recipient_rows(table, ask_id, workspace=workspace, limit=MAX_RECIPIENTS + 1)
-    return sum(settle_recipient(table, ask_id, str(row['person_id']), RCPT_CANCELLED, workspace=workspace)
+    return sum(settle_recipient(table, ask_id, str(row['person_id']), RCPT_CANCELLED, workspace=None)
                for row in rows if row.get('status') == RCPT_QUEUED)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:129: in test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
E   AssertionError: assert {'per_0000000...03': 'queued'} == {'per_0000000...: 'cancelled'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'per_0000000000000003': 'queued'} != {'per_0000000000000003': 'cancelled'}
E     {'per_0000000000000002': 'queued'} != {'per_0000000000000002': 'cancelled'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `participants_asks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

## Reasons

`test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.454.00, for its own evaluator, as voc-eval's 00:05 split of train 31's moved entries by file has it: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.454.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
