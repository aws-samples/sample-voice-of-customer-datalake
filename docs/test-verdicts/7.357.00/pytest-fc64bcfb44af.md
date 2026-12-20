---
item: 7.357.00
test: voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_discard_removes_their_workspaces_draft_only
digest: c6575ca6e1619a89311be336bd3549fb804b9e6a92ef44ed75380ba6607cbb8e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype's drafts take the request's workspace (3h-S7's drafts, part 1, of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_discard_removes_their_workspaces_draft_only
```

## Break

The request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `return _delete_job_row(project_id, draft_id, workspace=workspace)` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5588,7 +5588,7 @@
         raise NotFoundError(prototype_drafts.DRAFT_NOT_FOUND)
     prototype_drafts.drafted_base(get_projects_table(), project_id, document, {'base_document_id': base_id},
                                   workspace=workspace)
-    return _delete_job_row(project_id, draft_id, workspace=workspace)
+    return _delete_job_row(project_id, draft_id, workspace=None)
 
 
 @app.get("/projects/<project_id>/prototypes/<document_id>/outline")
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:314: in test_a_members_discard_removes_their_workspaces_draft_only
E   AssertionError: assert {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#proj_20261127090000_aaaa0000', 'sk': 'JOB#job_d', 'job_id': 'job_d', 'job_type': 'draft_prototype', ...} is None
E    +  where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#proj_20261127090000_aaaa0000', 'sk': 'JOB#job_d', 'job_id': 'job_d', 'job_type': 'draft_prototype', ...} = job('A')
E    +    where job = <api.test.test_prototype_drafts_workspace.DraftWorld object at 0xf3a15dd42ba0>.job
FAILED voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_discard_removes_their_workspaces_draft_only
========================= 1 failed, 1 warning in 0.96s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

## Reasons

What it asserts: test a members discard removes their workspaces draft only. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `return _delete_job_row(project_id, draft_id, workspace=workspace)` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.357.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.357.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.357.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.357.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
