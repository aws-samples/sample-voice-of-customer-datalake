---
item: 7.227.00
test: voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The merge route's AI-writing check reads the deployment's project owner.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1585,7 +1585,7 @@
             f'output_type must be one of: {", ".join(MERGE_OUTPUT_TYPES)} '
             f'(got {type(output_type).__name__})'
         )
-    _require_ai_writing(project_id, output_type, _request_scope().workspace)
+    _require_ai_writing(project_id, output_type, None)
     # Always a copy carrying the starter's scope (never the request body itself).
     merge_config = {**body, category_access.SCOPE_CONFIG_KEY: _caller_category_scope()}
     if output_type in MERGE_VERSIONED_DOCUMENT_TYPES:
```

## Red

```
_ test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on _
<scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py:270: in test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on
    assert status in (200, 202), answer
E   AssertionError: {'success': False, 'error': 'Agents and plans write a PRD only for people working AI-driven. Write it in the editor, or ask an administrator to change your way of working.'}
E   assert 403 in (200, 202)
FAILED <scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on
============================== 1 failed in 2.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on
============================== 1 passed in 2.52s ===============================
```

```
============================== 1 passed in 2.37s ===============================
```

```
============================== 1 passed in 2.33s ===============================
```

## Reasons

- **Tests the item.** An autonomous prd merge starts when the workspace projects owner has ai writing on.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the merge route's AI-writing check reads the deployment's project owner), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.227.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
