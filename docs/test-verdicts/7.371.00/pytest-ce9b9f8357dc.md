---
item: 7.371.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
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

A workspace's prototype draft reads its own design system and company logo (3h-S7's data item, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
```

## Break

The draft's design system is read in the deployment: `_draft_prototype`'s `_prototype_org_sections(…, workspace=workspace)` made `workspace=None` in `jobs/document_generator/handler.py`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 16be752fa..dbf2953f1 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1866,7 +1866,7 @@ def _draft_prototype(ctx, projects_table, project_id: str, job_id: str, doc_conf
     # The draft's own scope's design system (a workspace's, since 3h-S7's data item; never the deployment's for it).
     with_design_system = (base.get(DERIVATION_FIELD) or {}).get('design_system_included') is not False
     design_system_section, company_context_section = _prototype_org_sections(
-        grounding, with_design_system=with_design_system, workspace=workspace)
+        grounding, with_design_system=with_design_system, workspace=None)
     # The logo uploaded now, as a revision does (7.00.00): the model keeps the placeholder, the image is inlined
     # after; with none to use any more, the model draws a wordmark where the base showed the logo. The logo belongs
     # to the design system: the draft's own scope's, never another's.
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments ___
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:146: in test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
    assert ('Rounded corners, as A writes them.' in prompt,
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"wrapper:474","message":"[JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef","timestamp":"2026-12-11 12:00:00,483+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"wrapper:486","message":"[JOB] Completed handle_job for job=job_0123456789abcdef","timestamp":"2026-12-11 12:00:00,521+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:jobs.py:474 [JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef
INFO     test-voc:jobs.py:486 [JOB] Completed handle_job for job=job_0123456789abcdef
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
============================== 1 failed in 0.62s ===============================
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

============================== 1 passed in 0.57s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.58s ===============================
```

## Reasons

A workspace's draft job, with its own and the deployment's design systems both stored, sends the model its own design system and none of the deployment's. Real job over moto's tables, the model faked at its edge; the expected texts are the test's seeds. Red on this break: the prompt carries the deployment's design system. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
