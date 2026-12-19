---
item: 7.454.01
test: voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
```

## Break

In `voc-datalake/lambda/shared/participants_store.py`, `judged = settings if workspace is None else load_settings(scoped_calls(table, workspace), workspace=workspace)` became `judged = settings if workspace is None else load_settings(table, workspace=workspace)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_store.py b/voc-datalake/lambda/shared/participants_store.py
--- a/voc-datalake/lambda/shared/participants_store.py
+++ b/voc-datalake/lambda/shared/participants_store.py
@@ -166,7 +166,7 @@
     existing = find_person_id(table, email_lc, workspace=workspace)
     if existing:
         return existing, False
-    judged = settings if workspace is None else load_settings(scoped_calls(table, workspace), workspace=workspace)
+    judged = settings if workspace is None else load_settings(table, workspace=workspace)  # voc-eval3 break
     if not may_add_person(judged, email_lc):
         raise ValueError(REASON_EXTERNAL)
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py F     [100%]
voc-datalake/lambda/shared/test/test_participant_settings_layer.py:64: in test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
E   AssertionError: assert {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} in [{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#EMAIL#670976d929bb87462084b902b21e8d095c3174288da723bae24c9da2b035cba0', 'sk': 'PERSON'}]
E    +  where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} = settings_key(workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `participants_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]
========================= 1 passed, 1 warning in 1.15s =========================
```

## Reasons

`test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.454.01, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
