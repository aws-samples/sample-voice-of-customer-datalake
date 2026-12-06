---
item: 7.357.00
test: voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_discard_removes_their_workspaces_draft_only
digest: ebfe451cfc5f7369603ed9cdbd99e490217fb887f40c5e7369deb759842c2252
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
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
index f7d9f2ccc..fdfbd43ad 100644
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5545,7 +5545,7 @@ def api_discard_prototype_draft(project_id: str, document_id: str, draft_id: str
         raise NotFoundError(prototype_drafts.DRAFT_NOT_FOUND)
     prototype_drafts.drafted_base(get_projects_table(), project_id, document, {'base_document_id': base_id},
                                   workspace=workspace)
-    return _delete_job_row(project_id, draft_id, workspace=workspace)
+    return _delete_job_row(project_id, draft_id, workspace=None)
 
 
 @app.get("/projects/<project_id>/prototypes/<document_id>/outline")
```

## Red

The test file run on this break (1 failed, 6 passed); this test's section, red at its own assertion:

```
__________ test_a_members_discard_removes_their_workspaces_draft_only __________
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:280: in test_a_members_discard_removes_their_workspaces_draft_only
    assert world.job('A') is None
E   AssertionError: assert {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#proj_20261127090000_aaaa0000', 'sk': 'JOB#job_d', 'job_id': 'job_d', 'job_type': 'draft_prototype', ...} is None
E    +  where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#proj_20261127090000_aaaa0000', 'sk': 'JOB#job_d', 'job_id': 'job_d', 'job_type': 'draft_prototype', ...} = job('A')
E    +    where job = <api.test.test_prototype_drafts_workspace.DraftWorld object at 0xe14128d0ca50>.job

FAILED voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_discard_removes_their_workspaces_draft_only
========================= 1 failed, 6 passed in 2.20s ==========================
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

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

What it asserts: test a members discard removes their workspaces draft only. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `return _delete_job_row(project_id, draft_id, workspace=workspace)` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
