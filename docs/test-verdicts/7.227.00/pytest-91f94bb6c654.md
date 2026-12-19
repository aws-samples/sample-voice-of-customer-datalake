---
item: 7.227.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace
digest: 56dc8ed5f8b66b2881e9b26fa114ec0d23eead4a66402ae44780371a4cdd2785
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The product report's job hands generate_report the deployment's scope, not its own.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -2025,7 +2025,7 @@
         result = pc_generate_report(project_id, {
             'response_language': doc_config.get('response_language'),
             'title': title,
-        }, workspace=workspace)
+        }, workspace=None)
         ctx.update_progress(100, 'saved')
         doc_item = result.get('document', {})
         return {
```

## Red

```
_ test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace _
<scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py:155: in test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace
    report.assert_called_once_with(PROJECT, {'response_language': 'ja', 'title': 'R'}, workspace=WorkspaceScope(WS_B))
E   AssertionError: expected call not found.
E   Expected: mock('p1', {'response_language': 'ja', 'title': 'R'}, workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E     Actual: mock('p1', {'response_language': 'ja', 'title': 'R'}, workspace=None)
E   
E   pytest introspection follows:
E   
E   Kwargs:
E   assert {'workspace': None} == {'workspace':...2Y4A5B6C7D9')}
E     
E     Differing items:
E     {'workspace': None} != {'workspace': WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace
============================== 1 failed in 1.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

## Reasons

- **Tests the item.** A workspaces product report through the lambdas entry reaches the report in that workspace.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the product report's job does not take a workspace (refused there)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.227.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.227.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
