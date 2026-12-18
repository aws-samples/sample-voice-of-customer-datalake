---
item: 7.324.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
digest: fd02fe9fec5a73a29317c6517c04c17204e5f16b3618a5fb543d1bed16fe62a6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
--- a/voc-datalake/lambda/shared/voice_sessions.py
+++ b/voc-datalake/lambda/shared/voice_sessions.py
@@ -288,7 +288,7 @@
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

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_deletes_workspace.py:450: in test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
E   AssertionError: assert {'vs-a': None...-other': None} == {'vs-a': None...cc2222', ...}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'vs-b': None} != {'vs-b': {'pk': 'VOICE#vs-b', 'sk': 'SESSION', 'session_id': 'vs-b', 'project_id': 'proj_20261127090000_aaaa0000', ...}}
E     {'vs-dep': None} != {'vs-dep': {'pk': 'VOICE#vs-dep', 'sk': 'SESSION', 'session_id': 'vs-dep', 'project_id': 'proj_20261127090000_aaaa0000'}}
E     {'vs-other': None} != {'vs-other': {'pk': 'VOICE#vs-other', 'sk': 'SESSION', 'session_id': 'vs-other', 'project_id': 'proj_20261127090000_cccc2222', ...}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
========================= 1 failed, 1 warning in 1.01s =========================
```

## Green

After `voice_sessions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

## Reasons

A workspace project's delete removes the voice session rows its pointers name only while each row names this workspace and this project: a pointer naming another workspace's or the deployment's row leaves that row. The session rows' keys name no workspace, so this condition is the isolation. Real delete path, moto. Red on the widened condition: the other scope's row is deleted.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.324.00, for its own evaluator (voc-eval3), which kept only the wave: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.324.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.324.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.324.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
