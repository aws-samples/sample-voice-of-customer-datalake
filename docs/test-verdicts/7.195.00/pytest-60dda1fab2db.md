---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_starts_its_job_in_their_workspace[questions]
digest: 3b5fc3f51cc65723d8849c234b520e3e0c9b3dd1a3454f89bf613b61a2a32a9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

The three feedback assists (PR/FAQ autofill, a document's brief, research questions) take their workspace (3h-S8 part
2), behind the projects seam. With `RESOLVE` on, a member's assist:
- starts its job in their workspace;
- reads that workspace's project, feedback (its date, category and channel partitions), labels and product context;
- carries their category scope;
- completes in the worker in that workspace.

With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_starts_its_job_in_their_workspace[questions]'
```

A re-evaluation after the carry: 7.145.00 was accepted on 6f8c7adfb and carried onto 7.194.00 as 7.195.00. The test's
digest moved because its file's import chain changed at the new base (test_jobs_workspace.py and
test_product_routes_workspace.py, 7.194.00's). The command was run on a scratch tree at b25731f33 whose
`voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside). `-c`, `--rootdir` and
the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

`_started_assist` starts the job as the deployment's, as before this release (its row in the deployment's partition and its event naming no workspace).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -886,9 +886,9 @@
     scope = _request_scope()
     _require_project_exists(project_id, scope.workspace)
     started = assist_jobs.start(
-        project_pk(project_id, workspace=scope.workspace), job_type, config,
+        project_pk(project_id, workspace=None), job_type, config,
         worker_function=assist_jobs.worker_function(),
-        initiated_by=_request_caller().subject, project_id=project_id, workspace=scope.context,
+        initiated_by=_request_caller().subject, project_id=project_id, workspace=None,
     )
     return assist_jobs.accepted(started)
 
```

## Red

```
______ test_a_members_assist_starts_its_job_in_their_workspace[questions] ______
<scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py:152: in test_a_members_assist_starts_its_job_in_their_workspace
    assert (row['pk'], row['sk']) == (f'WS#{WS_A}#PROJECT#{P_A}', f'JOB#{answer["job_id"]}')
E   AssertionError: assert ('PROJECT#pro...133e90454abf') == ('WS#ws_01JC3...133e90454abf')
E     
E     At index 0 diff: 'PROJECT#proj_20261128090000_aaaa0000' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#proj_20261128090000_aaaa0000'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_starts_its_job_in_their_workspace[questions]
============================== 1 failed in 2.28s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_starts_its_job_in_their_workspace[questions]
============================== 1 passed in 2.22s ===============================
```

```
============================== 1 passed in 2.26s ===============================
```

```
============================== 1 passed in 2.24s ===============================
```

## Reasons

- **tests_item**: A's editor, in A, starts the research-questions assist and gets a 202. Its one job row is in A's
  project partition, and the worker's one event names A.
- **real_path**: the real route, gate, `_started_assist` and `assist_jobs.start` over moto's tables. The Lambda invoke
  is the one recorder.
- **fails_on_break**: with the assist started as the deployment's, the row's key is the deployment's, red at its own
  assertion.
- **not_tautology**: the expected key and workspace are literals.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a parametrized module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.195.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
