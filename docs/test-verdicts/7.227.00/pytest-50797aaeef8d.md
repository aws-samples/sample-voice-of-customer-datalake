---
item: 7.227.00
test: voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
digest: 64c0852f20c0f7d02ea25d767d2da244522700773692cf7060cddb03d0ce0cd6
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-e/author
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

The job delete, the feedback preview, the persona import and the documents merge run in the request's workspace (3h S8-5a): the delete removes the workspace's job row only, through its view; the preview's count is the workspace's, cached per scope, and its estimate scans nothing in a workspace (too thin: the wizard waits for the exact count); the importer's and merger's jobs run in their workspace; a workspace's persona asks for no avatar image and writes nothing until 3h-S6; the deployment is unchanged with the seam off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The request's workspace is resolved even with the seam off.

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -112,8 +112,6 @@
 def project_scope(event: Mapping[str, Any], *, fresh: bool) -> ProjectScope:
     """The request's ``ProjectScope``: ``DEPLOYMENT`` while ``RESOLVE`` is off (today) or the request names no
     workspace; else its resolved workspace and the caller's membership (see the module docstring)."""
-    if not RESOLVE:
-        return DEPLOYMENT
     # A fault while resolving answers the resolver's fixed 500 (the AWS text stays in the log).
     context = request_workspace(dict(event), WORKSPACE_FAULT, fresh=fresh, elevate=False)
     if context is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py:280: in test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
E   AssertionError: assert (404, {'succe...e not found'}) == (200, {'success': True})
E     
E     At index 0 diff: 404 != 200
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the seam off a job delete is the deployments whatever the header.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the request's workspace is resolved even with the seam off), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
