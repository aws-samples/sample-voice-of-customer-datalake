---
item: 7.227.00
test: voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
digest: 472dc946970fdab3a4c7b6025f8b99511f0f7cff21c9d57f1bb0e51bf4b230b3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: f4e0c9ce34af67a8e87a7069d11bfafcfe9aca87
tree: b8f070d43c753a7af2898e05808b7bf7613ad676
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The importer asks for the avatar as the deployment's (no workspace). (Restated by voc-eval2/1 at bd21202f1 with 7.304.00 staged: 7.304.00 rewrote the comment above this call; the break is the same, the call with no workspace.)

```diff
diff --git a/voc-datalake/lambda/jobs/persona_importer/handler.py b/voc-datalake/lambda/jobs/persona_importer/handler.py
--- a/voc-datalake/lambda/jobs/persona_importer/handler.py
+++ b/voc-datalake/lambda/jobs/persona_importer/handler.py
@@ -201,2 +201,2 @@
     # workspace's own avatar prefix (3h-S6).
-    avatar_result = generate_persona_avatar(dict(item), RAW_DATA_BUCKET, project_id=project_id, workspace=workspace)
+    avatar_result = generate_persona_avatar(dict(item), RAW_DATA_BUCKET, project_id=project_id, workspace=None)
```

## Red

```
________ test_the_avatar_is_asked_for_in_the_workspace_with_its_project ________
<scratch>/voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py:104: in test_the_avatar_is_asked_for_in_the_workspace_with_its_project
    assert (call.kwargs['project_id'], call.kwargs['workspace'], call.args[0]['pk']) == (
E   AssertionError: assert ('p1', None, ...8#PROJECT#p1') == ('p1', Worksp...8#PROJECT#p1')
E     
E     At index 1 diff: None != WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
============================== 1 failed in 2.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.08s ===============================
```

## Reasons

- **Tests the item.** The avatar is asked for in the workspace with its project.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the importer asks for the avatar as the deployment's (no workspace)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree b8f070d4 at f4e0c9ce34af67a8e87a7069d11bfafcfe9aca87 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
