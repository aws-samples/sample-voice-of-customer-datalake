---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
digest: 1ef499c4313e8abedf30cc7f2e43948a7106d49e816c20165206a763efc9ffd0
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only _______
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:129: in test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
    assert statuses == {PEOPLE[0]: 'responded', PEOPLE[1]: RCPT_CANCELLED, PEOPLE[2]: RCPT_CANCELLED}
E   AssertionError: assert {'per_0000000...03': 'queued'} == {'per_0000000...: 'cancelled'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'per_0000000000000003': 'queued'} != {'per_0000000000000003': 'cancelled'}
E     {'per_0000000000000002': 'queued'} != {'per_0000000000000002': 'cancelled'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only
============================== 1 failed in 0.52s ===============================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

`test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.454.00, for its own evaluator, as voc-eval's 00:05 split of train 31's moved entries by file has it: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
