---
item: 7.194.00
test: voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_status_is_their_workspaces_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_status_is_their_workspaces_row
```

A re-evaluation after the carry: 7.139.00 was accepted on 6f8c7adfb and carried onto 7.193.00 as 7.194.00, with
conflicts merged in `projects_handler.py` and `product_proposals.py`. The command was run on a scratch tree at
5d114b8f9 whose `voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside).
`-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

`_job_status` reads the deployment's job row whatever the request's scope.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1680,7 +1680,7 @@
 
 def _job_status(project_id: str, job_id: str) -> dict:
     """A job's status in the request's scope (3h-S8)."""
-    item = _project_job_row(project_id, job_id, workspace=_request_scope().workspace)
+    item = _project_job_row(project_id, job_id, workspace=None)
     if not item:
         raise NotFoundError('Job not found')
     return {
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py F                    [100%]
voc-datalake/lambda/api/test/test_jobs_workspace.py:130: in test_a_members_job_status_is_their_workspaces_row
E   AssertionError: assert (404, None) == (200, 'alderbrook step')
E     
E     At index 0 diff: 404 != 200
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_job_status_is_their_workspaces_row
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A's editor, in A, reads `job_1`'s status and gets A's row (its step names A). Once A's row is gone,
  the answer is the 404 `Job not found`, never another scope's row of the same id.
- **real_path**: the real API handler and middleware over moto's voc-projects and voc-jobs; the seam's `RESOLVE` set
  as the flip will.
- **fails_on_break**: with the row read in the deployment's partition, A's editor gets a 404, red at its own assertion.
- **not_tautology**: the expected status and step are literals.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
