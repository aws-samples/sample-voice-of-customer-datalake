---
item: 7.359.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_replayed_draft_finds_its_own_attempt
digest: 697493c10ee07780e194d843b2d09daaab70f898e6edcc20ad37e0543a04798b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_replayed_draft_finds_its_own_attempt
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_workspaces_replayed_draft_finds_its_own_attempt ____________
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:192: in test_a_workspaces_replayed_draft_finds_its_own_attempt
    assert _run(doc_config) == {'success': True, 'draft_id': JOB}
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
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"wrapper:474","message":"[JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef","timestamp":"2026-12-11 12:00:00,484+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"WARNING","location":"_end_job_without_result:536","message":"[JOB] handle_job ended without a result for job=job_0123456789abcdef (NotFoundError, 404): The prototype version this draft was asked on no longer exists.","timestamp":"2026-12-11 12:00:00,500+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"wrapper:474","message":"[JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef","timestamp":"2026-12-11 12:00:00,504+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"WARNING","location":"_end_job_without_result:536","message":"[JOB] handle_job ended without a result for job=job_0123456789abcdef (NotFoundError, 404): The prototype version this draft was asked on no longer exists.","timestamp":"2026-12-11 12:00:00,512+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:jobs.py:474 [JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef
WARNING  test-voc:jobs.py:536 [JOB] handle_job ended without a result for job=job_0123456789abcdef (NotFoundError, 404): The prototype version this draft was asked on no longer exists.
INFO     test-voc:jobs.py:474 [JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef
WARNING  test-voc:jobs.py:536 [JOB] handle_job ended without a result for job=job_0123456789abcdef (NotFoundError, 404): The prototype version this draft was asked on no longer exists.
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_replayed_draft_finds_its_own_attempt
============================== 1 failed in 0.61s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.61s ===============================
```

## Reasons

What it asserts: A second delivery finds A's detail and A's object: no second model call. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/document_generator/handler.py`, `Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (voc-mp-g's 7.370.00 to 7.372.00 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
