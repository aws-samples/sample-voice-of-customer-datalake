---
item: 7.358.00
test: voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_walkthrough_draft_starts_and_runs_in_their_workspace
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

A prototype's walkthrough draft runs in its workspace (3h-S7, of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_walkthrough_draft_starts_and_runs_in_their_workspace
```

## Break

The request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `source_key = {'pk': project_pk(project_id, workspace=workspace), 'sk': f'{prefix}{source_id}'}` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
index f7d9f2ccc..23a0c0508 100644
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5635,7 +5635,7 @@ def _walkthrough_sources(project_id: str, document: dict, *, workspace: Workspac
         source_id = document.get(key)
         if not isinstance(source_id, str) or not source_id:
             continue
-        source_key = {'pk': project_pk(project_id, workspace=workspace), 'sk': f'{prefix}{source_id}'}
+        source_key = {'pk': project_pk(project_id, workspace=None), 'sk': f'{prefix}{source_id}'}
         row = table.get_item(Key=source_key).get('Item') or {}
         content = row.get('content')
         if isinstance(content, str) and content:
```

## Red

The test file run on this break (1 failed); this test's section, red at its own assertion:

```
_____ test_a_members_walkthrough_draft_starts_and_runs_in_their_workspace ______
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:309: in test_a_members_walkthrough_draft_starts_and_runs_in_their_workspace
    assert ('A one' in prompt, 'A plan text' in prompt) == (True, True)
E   assert (True, False) == (True, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_a_members_walkthrough_draft_starts_and_runs_in_their_workspace
============================== 1 failed in 0.96s ===============================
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

============================== 1 passed in 0.82s ===============================
```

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

============================== 1 passed in 0.82s ===============================
```

## Reasons

What it asserts: The assist's start records its job in A (its event naming A), and its work, handed A's scope, drafts from A's version and its PRD: the model is shown A's prototype and A's PRD, never the deployment's PRD of the same project and PRD ids (red with the deployment's scope: A's version is not there, a 404). Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `api/projects_handler.py`, `source_key = {'pk': project_pk(project_id, workspace=workspace), 'sk': f'{prefix}{source_id}'}` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
