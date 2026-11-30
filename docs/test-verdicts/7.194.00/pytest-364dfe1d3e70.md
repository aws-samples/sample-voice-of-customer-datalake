---
item: 7.194.00
test: voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_list_holds_their_workspaces_jobs_only
digest: d738f8dd2bd3389f8c994d23f88881db6d8b2187c28f57b2ae6035c7291a64b4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 5d114b8f9
tree: 49953510d5275323eb1bbd0a3bfd2e285b99d4b3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with
`RESOLVE` on, a member's job list and a job's status read their workspace's rows, and the extract starts its
document-generator job there (its row, lock and counters the workspace's, its event naming the workspace). With the
seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_list_holds_their_workspaces_jobs_only
```

A re-evaluation after the carry: 7.139.00 was accepted on 6f8c7adfb and carried onto 7.193.00 as 7.194.00, with
conflicts merged in `projects_handler.py` and `product_proposals.py`. The command was run on a scratch tree at
5d114b8f9 whose `voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside).
`-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The job list reads the deployment's partition whatever the request's scope, in the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1589,3 +1589,3 @@
         'result': i.get('result'), 'initiated_by': i.get('initiated_by'),
-    } for i in _project_job_rows(project_id, workspace=_request_scope().workspace)]
+    } for i in _project_job_rows(project_id, workspace=None)]
     return {'success': True, 'jobs': jobs}
```

## Red

```
___________ test_a_members_job_list_holds_their_workspaces_jobs_only ___________
<scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py:124: in test_a_members_job_list_holds_their_workspaces_jobs_only
    assert (status, [(job['job_id'], job['current_step']) for job in answer['jobs']]) == (
E   AssertionError: assert (200, []) == (200, [('job_...brook step')])
E     
E     At index 1 diff: [] != [('job_1', 'alderbrook step')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_list_holds_their_workspaces_jobs_only
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_list_holds_their_workspaces_jobs_only
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: A's editor, in A, lists A's project's jobs and gets exactly A's job (its step names A), not B's
  and not the deployment's.
- **real_path**: the real API handler and middleware over moto's voc-projects and voc-jobs; the seam's `RESOLVE` set
  as the flip will.
- **fails_on_break**: with the list read in the deployment's partition, A's job is missing, red at its own assertion.
- **not_tautology**: the expected id and step are the fixture's literals.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
