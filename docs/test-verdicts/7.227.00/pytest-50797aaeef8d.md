---
item: 7.227.00
test: voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
digest: 82f1c4b85df6c238c5f878f732c8aa30963acc083a56486b0482000b4e326dc1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

The job delete, the feedback preview, the persona import and the documents merge run in the request's workspace (3h S8-5a): the delete removes the workspace's job row only, through its view; the preview's count is the workspace's, cached per scope, and its estimate scans nothing in a workspace (too thin: the wizard waits for the exact count); the importer's and merger's jobs run in their workspace; a workspace's persona asks for no avatar image and writes nothing until 3h-S6; the deployment is unchanged with the seam off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The request's workspace is resolved even with the seam off. (Refitted at train 47's (A), 688a5a0a4: project_scope keeps the RESOLVE seam, now with the freeze backstop inside it; the whole RESOLVE-off branch is removed, so the header is resolved with the seam off, as the original break did.)

```diff
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -144,3 +144,0 @@
-    if not RESOLVE:
-        deployment_freeze.pending_deployment_write()
-        return DEPLOYMENT
```

## Red

```
__ test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header __
<scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py:280: in test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
    assert _call(world, 'delete', DAN, P_DEP, WS_A) == (200, {'success': True})
E   AssertionError: assert (404, {'succe...e not found'}) == (200, {'success': True})
E     
E     At index 0 diff: 404 != 200
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
============================== 1 failed in 2.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header
============================== 1 passed in 2.30s ===============================
```

```
============================== 1 passed in 2.29s ===============================
```

```
============================== 1 passed in 2.38s ===============================
```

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
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.227.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
