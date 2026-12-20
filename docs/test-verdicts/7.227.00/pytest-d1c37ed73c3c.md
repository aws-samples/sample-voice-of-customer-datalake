---
item: 7.227.00
test: voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A workspace's import does nothing (returns at once, no model call), never refused but never run.

```diff
diff --git a/voc-datalake/lambda/jobs/persona_importer/handler.py b/voc-datalake/lambda/jobs/persona_importer/handler.py
--- a/voc-datalake/lambda/jobs/persona_importer/handler.py
+++ b/voc-datalake/lambda/jobs/persona_importer/handler.py
@@ -51,6 +51,8 @@
         Result dict with persona_id and title
     """
     workspace = ctx.workspace
+    if workspace is not None:
+        return {}
     dynamodb = get_dynamodb_resource()
     projects_table = dynamodb.Table(PROJECTS_TABLE)
 
```

## Red

```
___________ test_a_workspaces_import_is_never_refused_before_it_runs ___________
<scratch>/voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py:96: in test_a_workspaces_import_is_never_refused_before_it_runs
    stores.model.assert_called_once()
E   AssertionError: Expected 'mock' to have been called once. Called 0 times.
FAILED <scratch>/voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
============================== 1 failed in 1.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 1.99s ===============================
```

## Reasons

- **Tests the item.** A workspaces import is never refused before it runs.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the persona import is not per workspace (its job refused in a workspace, as before)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree b8f070d4 at f4e0c9ce34af67a8e87a7069d11bfafcfe9aca87 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
