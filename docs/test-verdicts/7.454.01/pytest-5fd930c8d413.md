---
item: 7.454.01
test: voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
digest: 2459518ecb58465ea881adb040f34518744feac75fee38eaab80b4366238906a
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

The participants' settings name their scope everywhere: settings_partition, settings_key, board_audience_key and load_settings take workspace keyword-only with no default, and a workspace's settings…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
```

## Break

In `voc-datalake/lambda/shared/participants_intake.py`, `else load_settings(scoped_calls(table, workspace), workspace=workspace))` became `else load_settings(table, workspace=workspace))  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_intake.py b/voc-datalake/lambda/shared/participants_intake.py
--- a/voc-datalake/lambda/shared/participants_intake.py
+++ b/voc-datalake/lambda/shared/participants_intake.py
@@ -97,7 +97,7 @@
     intake = Intake(person_ids=list(person_ids))
     taken: set[str] = set()
     judged = (settings if workspace is None or not new_people
-              else load_settings(scoped_calls(table, workspace), workspace=workspace))
+              else load_settings(table, workspace=workspace))  # voc-eval3 break
     for entry in new_people:
         try:
             if not reader:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py F     [100%]
voc-datalake/lambda/shared/test/test_participant_settings_layer.py:74: in test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
E   AssertionError: assert 0 == 1
E    +  where 0 = <built-in method count of list object at 0xfd7e6640e000>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'})
E    +    where <built-in method count of list object at 0xfd7e6640e000> = [].count
E    +    and   {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} = settings_key(workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `participants_intake.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

## Reasons

`test_an_intakes_check_reads_the_workspaces_settings_through_the_layer`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
