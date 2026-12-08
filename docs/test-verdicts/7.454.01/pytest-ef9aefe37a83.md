---
item: 7.454.01
test: voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
digest: 4ffe2f70fdab6f883088b5f8d2cf05be1a59075c9ef99c9ca915b50a93b0efb6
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

The participants' settings name their scope everywhere: settings_partition, settings_key, board_audience_key and load_settings take workspace keyword-only with no default, and a workspace's settings…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
```

## Break

In `voc-datalake/lambda/shared/participants_store.py`, `judged = settings if workspace is None else load_settings(scoped_calls(table, workspace), workspace=workspace)` became `judged = settings if workspace is None else load_settings(table, workspace=workspace)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_store.py b/voc-datalake/lambda/shared/participants_store.py
index 699b0059a..312fafa80 100644
--- a/voc-datalake/lambda/shared/participants_store.py
+++ b/voc-datalake/lambda/shared/participants_store.py
@@ -168,7 +168,7 @@ def upsert_person(table: Any, settings: Mapping[str, Any], raw: Mapping[str, Any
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

The test file run on this break; its section, red at its own assertion:

```
___ test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer ___
voc-datalake/lambda/shared/test/test_participant_settings_layer.py:64: in test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
    assert settings_key(workspace=A) in through_layer
E   AssertionError: assert {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} in [{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#EMAIL#670976d929bb87462084b902b21e8d095c3174288da723bae24c9da2b035cba0', 'sk': 'PERSON'}]
E    +  where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} = settings_key(workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))

FAILED voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer
========================= 1 failed, 1 passed in 0.57s ==========================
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

voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_layer.py .     [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
