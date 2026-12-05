---
item: 7.194.00
test: voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_list_holds_their_workspaces_jobs_only
digest: e9533ea2a96c88f930fcdd29cfb95c5f1402611c6d16037ababf1c715ffca4b2
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-d/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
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

The job list reads the deployment's partition whatever the request's scope.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1730,7 +1730,7 @@
         'created_at': i.get('created_at'), 'updated_at': i.get('updated_at'),
         'completed_at': i.get('completed_at'), 'error': i.get('error'), 'error_code': i.get('error_code'),
         'result': i.get('result'), 'initiated_by': i.get('initiated_by'),
-    } for i in _project_job_rows(project_id, workspace=_request_scope().workspace)]
+    } for i in _project_job_rows(project_id, workspace=None)]
     return {'success': True, 'jobs': jobs}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py F                    [100%]
voc-datalake/lambda/api/test/test_jobs_workspace.py:124: in test_a_members_job_list_holds_their_workspaces_jobs_only
E   AssertionError: assert (200, []) == (200, [('job_...brook step')])
E     
E     At index 1 diff: [] != [('job_1', 'alderbrook step')]
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_list_holds_their_workspaces_jobs_only
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A's editor, in A, lists A's project's jobs and gets exactly A's job (its step names A), not B's
  and not the deployment's.
- **real_path**: the real API handler and middleware over moto's voc-projects and voc-jobs; the seam's `RESOLVE` set
  as the flip will.
- **fails_on_break**: with the list read in the deployment's partition, A's job is missing, red at its own assertion.
- **not_tautology**: the expected id and step are the fixture's literals.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
