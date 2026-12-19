---
item: 7.227.00
test: voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_every_threaded_job_work_route_has_its_isolation_case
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_every_threaded_job_work_route_has_its_isolation_case
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The merge route leaves JOB_WORK_ROUTES (threaded with no isolation family named).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -370,7 +370,6 @@
 #: worker's event naming the workspace), and their workers run there.
 JOB_WORK_ROUTES: Final = frozenset({
     ('DELETE', f'{_P}/jobs/<job_id>'), ('POST', f'{_P}/feedback-preview'), ('POST', f'{_P}/personas/import'),
-    ('POST', f'{_P}/documents/merge'),
 })
 #: Persona generation and research (3h-S8, the second half of part 5): the no-feedback pre-check reads the request's
 #: scope's feedback, a start asking for the feedback boards' requests is a 400 there (the boards' one table is the
```

## Red

```
__________ test_every_threaded_job_work_route_has_its_isolation_case ___________
<scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py:117: in test_every_threaded_job_work_route_has_its_isolation_case
    assert {(route.method, route.template) for route in ROUTES.values()} == projects_handler.JOB_WORK_ROUTES
E   AssertionError: assert {('DELETE', '...onas/import')} == frozenset({('...nas/import')})
E     
E     Extra items in the left set:
E     ('POST', '/projects/<project_id>/documents/merge')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_every_threaded_job_work_route_has_its_isolation_case
============================== 1 failed in 2.11s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_every_threaded_job_work_route_has_its_isolation_case
============================== 1 passed in 2.10s ===============================
```

```
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.89s ===============================
```

## Reasons

- **Tests the item.** Every threaded job work route has its isolation case.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the merge route leaves JOB_WORK_ROUTES (threaded with no isolation family named)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.227.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
