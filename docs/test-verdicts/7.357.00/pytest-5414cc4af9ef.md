---
item: 7.357.00
test: voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_apply_is_their_workspaces_next_version_with_their_pins_marked_and_answered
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_apply_is_their_workspaces_next_version_with_their_pins_marked_and_answered
```

## Break

The request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `base = prototype_drafts.drafted_base(get_projects_table(), project_id, document, draft, workspace=workspace)` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
index f7d9f2ccc..bd61ce738 100644
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5466,7 +5466,7 @@ def _draft_job(project_id: str, document_id: str, draft_id: str) -> tuple[dict,
     draft = prototype_drafts.usable_draft(job, now_epoch=int(time.time()))
     if job is None or draft is None:
         raise NotFoundError(prototype_drafts.DRAFT_NOT_FOUND)
-    base = prototype_drafts.drafted_base(get_projects_table(), project_id, document, draft, workspace=workspace)
+    base = prototype_drafts.drafted_base(get_projects_table(), project_id, document, draft, workspace=None)
     return job, dict(draft), base
 
 
```

## Red

The test file run on this break (3 failed, 4 passed); this test's section, red at its own assertion:

```
_ test_a_members_apply_is_their_workspaces_next_version_with_their_pins_marked_and_answered _
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:254: in test_a_members_apply_is_their_workspaces_next_version_with_their_pins_marked_and_answered
    assert status == 201, answer
E   AssertionError: {'success': False, 'error': 'Draft not found'}
E   assert 404 == 201

FAILED voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_apply_is_their_workspaces_next_version_with_their_pins_marked_and_answered
========================= 3 failed, 4 passed in 2.12s ==========================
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

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

What it asserts: The version is A's (its row in A's partition, its HTML A's draft under A's prefix); the Done pin is marked addressed by it and the Not done pin gets the AI's reply, A's pins only: B's and the deployment's pins of the same ids are left as they were, and so are the pins the deployment's partition holds under A's own scoped form id (where an incorporation in the wrong scope would write: red with it in the deployment's scope). Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `base = prototype_drafts.drafted_base(get_projects_table(), project_id, document, draft, workspace=workspace)` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
