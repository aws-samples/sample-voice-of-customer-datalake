---
item: 7.295.00
test: voc-datalake/lambda/api/test/test_voice_routes_workspace.py::test_another_workspaces_session_named_in_a_is_answered_as_one_that_exists_nowhere[status-persona]
digest: 0ee3db9537909d3cbe7cb2e2491ced0162d86b93591e66ce746e9e052e9ffa0d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h/author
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

The voice sessions take their workspace (3h-S3c, its voice part; behind 7.294.00's projects' switch): in a workspace a session's persona, project, evidence pack and listing pointer are the workspace's, its session row names the workspace and is answered only through the workspace's own pointer (one of another workspace, or the deployment's, answers as one that exists nowhere), its transcript job saves in the workspace, and another person's session is ended only by the workspace's admin role, never the deployment's admins; the month, the live set and a person's counters stay the deployment's.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_voice_routes_workspace.py::test_another_workspaces_session_named_in_a_is_answered_as_one_that_exists_nowhere[status-persona]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5ab4a9878, the carry's base.

## Break

A session is answered by its id alone: its workspace's pointer, its project and the workspace its row names are no longer checked.

```diff
diff --git a/voc-datalake/lambda/shared/voice_sessions.py b/voc-datalake/lambda/shared/voice_sessions.py
--- a/voc-datalake/lambda/shared/voice_sessions.py
+++ b/voc-datalake/lambda/shared/voice_sessions.py
@@ -740,9 +740,7 @@
     pointer = stores.projects.get_item(Key=pointer_key(project_id, session_id, workspace=workspace),
                                        ConsistentRead=True).get('Item')
     row = stores.projects.get_item(Key=session_key(session_id), ConsistentRead=True).get('Item')
-    if (not isinstance(pointer, dict) or not isinstance(row, dict) or not matches(pointer, subject)
-            or row.get('project_id') != project_id or not matches(row, subject)
-            or row.get('workspace_id') not in (None, _workspace_id(workspace))):
+    if not isinstance(row, dict) or not matches(row, subject):
         raise NotFoundError('Voice session not found')
     return row
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py F            [100%]
voc-datalake/lambda/api/test/test_voice_routes_workspace.py:279: in test_another_workspaces_session_named_in_a_is_answered_as_one_that_exists_nowhere
E   AssertionError: assert ((200, {'sess... not found'})) == ((404, {'succ... not found'}))
E     
E     At index 0 diff: (200, {'session_id': 'sess-0001', 'kind': 'persona_interview', 'persona_id': 'persona_1', 'status': 'minted', 'seconds': 0, 'cost_cents': 0.0, 'end_reason': None, 'started_at': '2026-12-19T12:00:00.827458+00:00', 'ended_at': None, 'transcript_document_id': None, 'source_doc_id': None, 'over_source_cap': False, 'job_id': None}) != (404, {'success': False, 'error': 'Voice sess
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_voice_routes_workspace.py::test_another_workspaces_session_named_in_a_is_answered_as_one_that_exists_nowhere[status-persona]
========================= 1 failed, 1 warning in 1.04s =========================
```

## Green

After `voice_sessions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

## Reasons

- **Tests the item.** Another workspaces session named in a is answered as one that exists nowhere.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) and its assist worker (`assist_jobs.run` over `ASSIST_WORK`), with the real voice and Validate routes, stores and jobs, over the suite's moto world; the model calls and the relay's stop are the suite's stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows and scopes are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a session is answered by its id alone: its workspace's pointer, its project and the workspace its row names are no longer checked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/222 on voc-lead's carry of voc-mp-h's 3h-S3c slices as 7.295.00 (tree 1b1d6f80, at 5ab4a9878), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.295.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
