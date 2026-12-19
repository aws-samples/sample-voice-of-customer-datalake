---
item: 7.295.00
test: voc-datalake/lambda/api/test/test_voice_routes_workspace.py::test_the_deployments_admins_group_ends_no_one_elses_session_in_a_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_voice_routes_workspace.py::test_the_deployments_admins_group_ends_no_one_elses_session_in_a_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5ab4a9878, the carry's base.

## Break

Ending another's session in a workspace asks the deployment's admins, not the workspace's admin role.

```diff
diff --git a/voc-datalake/lambda/shared/voice_session_routes.py b/voc-datalake/lambda/shared/voice_session_routes.py
--- a/voc-datalake/lambda/shared/voice_session_routes.py
+++ b/voc-datalake/lambda/shared/voice_session_routes.py
@@ -134,7 +134,7 @@
     # platform admin below admin it records the elevation it uses.
     ended = voice_sessions.end(_stores(), config, project_id, subject, session_id, caller,
                                _start_finalize(project_id, scope), workspace=scope.workspace,
-                               ends_any=lambda: admin_bypass(caller, scope.membership))
+                               ends_any=lambda: admin_bypass(caller, None))
     return Response(status_code=202, content_type=content_types.APPLICATION_JSON, body=json.dumps(ended))
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py F            [100%]
voc-datalake/lambda/api/test/test_voice_routes_workspace.py:479: in test_the_deployments_admins_group_ends_no_one_elses_session_in_a_workspace
E   assert 202 == 403
FAILED voc-datalake/lambda/api/test/test_voice_routes_workspace.py::test_the_deployments_admins_group_ends_no_one_elses_session_in_a_workspace
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `voice_session_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_voice_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

## Reasons

- **Tests the item.** The deployments admins group ends no one elses session in a workspace.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) and its assist worker (`assist_jobs.run` over `ASSIST_WORK`), with the real voice and Validate routes, stores and jobs, over the suite's moto world; the model calls and the relay's stop are the suite's stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows and scopes are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (ending another's session in a workspace asks the deployment's admins, not the workspace's admin role), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/222 on voc-lead's carry of voc-mp-h's 3h-S3c slices as 7.295.00 (tree 1b1d6f80, at 5ab4a9878), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.295.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
