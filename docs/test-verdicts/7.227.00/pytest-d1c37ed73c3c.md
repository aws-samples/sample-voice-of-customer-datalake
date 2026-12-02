---
item: 7.227.00
test: voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
digest: b88b52a853f87226624068e954c0502fb7c8a12bf1cef058ae51cd27c746bb01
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 29b53bc5b, the carry's base.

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
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py F [100%]
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py:92: in test_a_workspaces_import_is_never_refused_before_it_runs
E   AssertionError: Expected 'mock' to have been called once. Called 0 times.
FAILED voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_a_workspaces_import_is_never_refused_before_it_runs
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces import is never refused before it runs.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the persona import is not per workspace (its job refused in a workspace, as before)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
