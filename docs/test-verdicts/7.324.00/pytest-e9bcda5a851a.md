---
item: 7.324.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
digest: 099986136b7a7a4261de0207c8efb5cdd0f4c9355e18a96e922ecd9dc01f482f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete takes its workspace through the projects seam (3h-S4 part 2): with the switch on, `DELETE /projects/{id}` in a workspace deletes that workspace's own project rows, objects, review links, comment threads, voice session rows and job rows, and no other scope's; with the switch off (every deployment until the flip) every delete is the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
```

## Break

The workspace's prototype objects swept under the deployment's prefix: `_sweep_project_objects` in `api/projects.py` passes `workspace=None` to `prototype_project_prefix`. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
index 9b6802930..3560a2450 100644
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1582,7 +1582,7 @@ def _sweep_project_objects(project_id: str, persona_ids: list[str], *, workspace
             extra={'project_id': project_id},
         )
         return
-    _delete_objects_under_prefix(project_id, bucket, prototype_project_prefix(project_id, workspace=workspace))
+    _delete_objects_under_prefix(project_id, bucket, prototype_project_prefix(project_id, workspace=None))
     _delete_objects_under_prefix(project_id, bucket, product_docs_project_prefix(project_id, workspace=workspace))
     _delete_project_avatar_objects(project_id, bucket, persona_ids, workspace=workspace)
 
```

## Red

The test file run on this break (1 of 31 red, this one); this test's section, red at its own assertion:

```
_ test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only _
voc-datalake/lambda/api/test/test_deletes_workspace.py:326: in test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
    assert _keys(bucket) == other_keys
E   AssertionError: assert ['avatars/pe1...0000/v1.html'] == ['avatars/pe1...0000/v1.html']
E     
E     At index 2 diff: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/v1.html' != 'prototypes/proj_20261127090000_aaaa0000/v1.html'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
========================= 1 failed, 30 passed in 6.48s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.98s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 1.01s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.98s ===============================
```

## Reasons

The cross-workspace case of the slice: a project of the same id in workspace A, workspace B and the deployment, each with rows, objects, links, threads and jobs; A's admin deletes A's. Through the real handler, seam on, moto's tables and S3 (the store edges), it asserts A's are gone and every row and object of B and of the deployment is still there. The expected keys are the ones the test wrote. Red on the objects break: A's prototype objects stay (the sweep went to the deployment's prefix). (Lighter evaluation, plumbing: one of two spot-checks; every isolation break of the slice was red in its own tests, voc-eval3's 10:31 and 11:05 lines.)
