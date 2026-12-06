---
item: 7.359.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_is_drafted_from_its_base_and_stored_under_its_own_keys
digest: c84588ef5a7ea46277aa934a566a8a3c9bc1b05b4b106d866dac3beba1eff4ad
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

A prototype's draft is started and drafted in its workspace (3h-S7's drafts, part 2, of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_is_drafted_from_its_base_and_stored_under_its_own_keys
```

## Break

The request's workspace dropped where the slice threads it: in `jobs/document_generator/handler.py`, `Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 42fbdae31..388c1fdd9 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1061,7 +1061,7 @@ def _document_by_id(projects_table, project_id: str, sk_prefix: str, document_id
     client-supplied id here without a separate ownership check. Read in ``workspace``'s project.
     """
     resp = projects_table.get_item(
-        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},
+        Key={'pk': project_pk(project_id, workspace=None), 'sk': f'{sk_prefix}{document_id}'},
     )
     return resp.get('Item') or None
 
```

## Red

The test file run on this break (5 failed, 1 passed); this test's section, red at its own assertion:

```
_ test_a_workspaces_draft_is_drafted_from_its_base_and_stored_under_its_own_keys _
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:80: in test_a_workspaces_draft_is_drafted_from_its_base_and_stored_under_its_own_keys
    assert answer == {'success': True, 'draft_id': JOB}
E   AssertionError: assert {'success': F...nger exists.'} == {'success': T...456789abcdef'}
E     
E     Differing items:
E     {'success': False} != {'success': True}
E     Left contains 1 more item:
E     {'error': 'Document generation failed: The prototype version this draft was '
E               'asked on no longer exists.'}
E     Right contains 1 more item:
E     {'draft_id': 'job_0123456789abcdef'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_is_drafted_from_its_base_and_stored_under_its_own_keys
========================= 5 failed, 1 passed in 1.67s ==========================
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

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

What it asserts: A's base HTML is the prompt's (never the deployment's of the same ids), the project's name is A's, the detail is on A's job row and the object under A's prefix; the deployment's draft key holds nothing. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/document_generator/handler.py`, `Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
