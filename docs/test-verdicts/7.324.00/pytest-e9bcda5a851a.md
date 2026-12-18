---
item: 7.324.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
digest: fd02fe9fec5a73a29317c6517c04c17204e5f16b3618a5fb543d1bed16fe62a6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1608,7 +1608,7 @@
             extra={'project_id': project_id},
         )
         return
-    _delete_objects_under_prefix(project_id, bucket, prototype_project_prefix(project_id, workspace=workspace))
+    _delete_objects_under_prefix(project_id, bucket, prototype_project_prefix(project_id, workspace=None))
     _delete_objects_under_prefix(project_id, bucket, product_docs_project_prefix(project_id, workspace=workspace))
     _delete_project_avatar_objects(project_id, bucket, persona_ids, workspace=workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_deletes_workspace.py:327: in test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
E   AssertionError: assert ['avatars/pe1...0000/v1.html'] == ['avatars/pe1...0000/v1.html']
E     
E     At index 2 diff: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/v1.html' != 'prototypes/proj_20261127090000_aaaa0000/v1.html'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
========================= 1 failed, 1 warning in 1.15s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.30s =========================
```

## Reasons

The cross-workspace case of the slice: a project of the same id in workspace A, workspace B and the deployment, each with rows, objects, links, threads and jobs; A's admin deletes A's. Through the real handler, seam on, moto's tables and S3 (the store edges), it asserts A's are gone and every row and object of B and of the deployment is still there. The expected keys are the ones the test wrote. Red on the objects break: A's prototype objects stay (the sweep went to the deployment's prefix). (Lighter evaluation, plumbing: one of two spot-checks; every isolation break of the slice was red in its own tests, voc-eval3's 10:31 and 11:05 lines.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.324.00, for its own evaluator (voc-eval3), which kept only the wave: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.324.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.324.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.324.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
