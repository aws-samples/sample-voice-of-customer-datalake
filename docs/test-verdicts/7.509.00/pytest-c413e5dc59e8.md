---
item: 7.509.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_the_engineering_scopes_workspace_is_deleted_like_any_other
digest: ff178c2e83a9dea773e2ce46266790e4e8365f98b83b99faa8f8e7e2a4a67019
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ec9a1890a
tree: cb4199ab3404c268806ffe626a5d501fda623411
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_the_engineering_scopes_workspace_is_deleted_like_any_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

Put part 3's 409 back on the delete route: request_delete raises ConflictError when the workspace is the module's ENGINEERING_SCOPE (read from the module globals, the name the test patches).

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -330,6 +330,8 @@
     if request.confirm_slug != context.slug or not context.slug:
         raise ValidationError(SLUG_MISMATCH)
     ws = context.ws
+    if ws == globals().get('ENGINEERING_SCOPE'):  # voc-eval break
+        raise ConflictError('This workspace cannot be deleted yet (3g3-c part 4)')  # voc-eval break
     taken: list[str] = []
     for partition, kind in ((export_job_pk(jobs.scope), 'export'), (erasure_job_pk(jobs.scope), 'erasure')):
         try:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py F          [100%]
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py:244: in test_the_engineering_scopes_workspace_is_deleted_like_any_other
E   assert 409 == 202
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_the_engineering_scopes_workspace_is_deleted_like_any_other
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The engineering scopes workspace is deleted like any other.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (put part 3's 409 back on the delete route: request_delete raises ConflictError when the workspace is the module's ENGINEERING_SCOPE (read from the module globals, the name the test patches)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
