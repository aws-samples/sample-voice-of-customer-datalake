---
item: 7.227.00
test: voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_every_threaded_job_work_route_has_its_isolation_case
digest: 6b727a3d80f2b4269fc8c61c83a4991c8cfe8f6734df80d74e9308985b3eec03
verdict: ACCEPT
evaluator: voc-eval/135
author: voc-mp-e/author
sha: 29b53bc5b
tree: fe1b71ecf7928d4223583c067d212d924cfc32a8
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 29b53bc5b, the carry's base.

## Break

The merge route leaves JOB_WORK_ROUTES (threaded with no isolation family named).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -367,7 +367,6 @@
 #: worker's event naming the workspace), and their workers run there.
 JOB_WORK_ROUTES: Final = frozenset({
     ('DELETE', f'{_P}/jobs/<job_id>'), ('POST', f'{_P}/feedback-preview'), ('POST', f'{_P}/personas/import'),
-    ('POST', f'{_P}/documents/merge'),
 })
 
 #: The route families threaded after 3h-S3a, each proved by an isolation suite of its own (the file named), so the
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py:117: in test_every_threaded_job_work_route_has_its_isolation_case
E   AssertionError: assert {('DELETE', '...onas/import')} == frozenset({('...nas/import')})
E     
E     Extra items in the left set:
E     ('POST', '/projects/<project_id>/documents/merge')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_every_threaded_job_work_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.21s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every threaded job work route has its isolation case.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the merge route leaves JOB_WORK_ROUTES (threaded with no isolation family named)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
