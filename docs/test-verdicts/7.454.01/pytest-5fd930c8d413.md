---
item: 7.454.01
test: voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
digest: 738547044d119c58bf85659eddc0e03e6a5751d35b41897d02f55b4d750cbbf5
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
index 7149857c4..cd5f29884 100644
--- a/voc-datalake/lambda/shared/participants_intake.py
+++ b/voc-datalake/lambda/shared/participants_intake.py
@@ -97,7 +97,7 @@ def collect_people(table: Any, settings: Mapping[str, Any], body: Mapping[str, A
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_an_intakes_check_reads_the_workspaces_settings_through_the_layer _____
voc-datalake/lambda/shared/test/test_participant_settings_layer.py:74: in test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
    assert through_layer.count(settings_key(workspace=A)) == 1
E   AssertionError: assert 0 == 1
E    +  where 0 = <built-in method count of list object at 0xea3b6d3a8f80>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'})
E    +    where <built-in method count of list object at 0xea3b6d3a8f80> = [].count
E    +    and   {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'engagement'} = settings_key(workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_participant_settings_layer.py::test_an_intakes_check_reads_the_workspaces_settings_through_the_layer
============================== 1 failed in 0.48s ===============================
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

============================== 1 passed in 0.45s ===============================
```

## Reasons

`test_an_intakes_check_reads_the_workspaces_settings_through_the_layer`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
