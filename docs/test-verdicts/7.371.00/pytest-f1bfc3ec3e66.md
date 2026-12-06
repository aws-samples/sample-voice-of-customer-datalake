---
item: 7.371.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_company_logo_never_the_deployments
digest: 19cea9ae57e9e9ea32a330d2dd75612a59fb6c9260dea1f091fe2c23076fbe8c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_company_logo_never_the_deployments
```

## Break

The draft's logo is the deployment's: `_draft_prototype`'s `_company_logo(with_design_system, workspace=workspace)` made `workspace=None`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 16be752fa..198146e20 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1870,7 +1870,7 @@ def _draft_prototype(ctx, projects_table, project_id: str, job_id: str, doc_conf
     # The logo uploaded now, as a revision does (7.00.00): the model keeps the placeholder, the image is inlined
     # after; with none to use any more, the model draws a wordmark where the base showed the logo. The logo belongs
     # to the design system: the draft's own scope's, never another's.
-    logo = _company_logo(with_design_system, workspace=workspace)
+    logo = _company_logo(with_design_system, workspace=None)
     logo_url = logo.data_url
     if logo_url:
         design_system_section += f'\n\n{LOGO_INSTRUCTION}'
```

## Red

The test file(s) run on this break (1 of 45 red, this one); this test's section, red at its own assertion:

```
___ test_a_workspaces_draft_reads_its_own_company_logo_never_the_deployments ___
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:163: in test_a_workspaces_draft_reads_its_own_company_logo_never_the_deployments
    assert (LOGO_A in _read_keys(spy), LOGO_DEPLOYMENT in _read_keys(spy)) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_company_logo_never_the_deployments
========================= 1 failed, 44 passed in 1.32s =========================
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

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.62s ===============================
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

## Reasons

A workspace's draft embeds its own company logo and never the deployment's, each seeded with distinct bytes. Red on this break: the deployment's logo is the one embedded. (Reading the logo's row from the deployment, L4, turns it red too.) (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
