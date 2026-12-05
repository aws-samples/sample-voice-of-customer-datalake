---
item: 7.324.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
digest: 099986136b7a7a4261de0207c8efb5cdd0f4c9355e18a96e922ecd9dc01f482f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete takes its workspace through the projects seam (3h-S4 part 2): with the switch on, `DELETE /projects/{id}` in a workspace deletes that workspace's own project rows, objects, review links, comment threads, voice session rows and job rows, and no other scope's; with the switch off (every deployment until the flip) every delete is the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
```

## Break

The voice session rows' delete condition widened so it no longer requires the row to name this workspace and this project: `release_workspace_session` in `shared/voice_sessions.py` (which S4's delete calls since the carry) deletes any row a pointer names. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/voice_sessions.py b/voc-datalake/lambda/shared/voice_sessions.py
index babb72e4d..2c67db313 100644
--- a/voc-datalake/lambda/shared/voice_sessions.py
+++ b/voc-datalake/lambda/shared/voice_sessions.py
@@ -277,7 +277,7 @@ def release_workspace_session(table: Any, key: Mapping[str, str], project_id: st
     if set(key) != {'pk', 'sk'} or key['sk'] != SESSION_SK or not str(key['pk']).startswith(SESSION_PREFIX):
         raise ValueError('not a voice session row key')
     try:
-        table.delete_item(Key=dict(key), ConditionExpression='#ws = :ws AND project_id = :project',
+        table.delete_item(Key=dict(key), ConditionExpression='attribute_exists(pk) OR #ws = :ws OR project_id = :project',
                           ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
                           ExpressionAttributeValues={':ws': workspace.ws, ':project': project_id})
     except ClientError as error:
```

## Red

The test file run on this break (1 of 31 red, this one); this test's section, red at its own assertion:

```
___ test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only ___
voc-datalake/lambda/api/test/test_deletes_workspace.py:449: in test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
    assert {name: _item(world, row['pk'], row['sk']) for name, row in rows.items()} == {
E   AssertionError: assert {'vs-a': None...-other': None} == {'vs-a': None...cc2222', ...}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'vs-b': None} != {'vs-b': {'pk': 'VOICE#vs-b', 'sk': 'SESSION', 'session_id': 'vs-b', 'project_id': 'proj_20261127090000_aaaa0000', ...}}
E     {'vs-dep': None} != {'vs-dep': {'pk': 'VOICE#vs-dep', 'sk': 'SESSION', 'session_id': 'vs-dep', 'project_id': 'proj_20261127090000_aaaa0000'}}
E     {'vs-other': None} != {'vs-other': {'pk': 'VOICE#vs-other', 'sk': 'SESSION', 'session_id': 'vs-other', 'project_id': 'proj_20261127090000_cccc2222', ...}}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
========================= 1 failed, 30 passed in 6.19s =========================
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

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.86s ===============================
```

## Reasons

A workspace project's delete removes the voice session rows its pointers name only while each row names this workspace and this project: a pointer naming another workspace's or the deployment's row leaves that row. The session rows' keys name no workspace, so this condition is the isolation. Real delete path, moto. Red on the widened condition: the other scope's row is deleted.
