---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
digest: 60b0da91d1d8540407e1308e4ddb44f850f5cdc559041d79f7b20b619ddd7620
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 688a5a0a4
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

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
```

## Break

`hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=workspace), workspace, now_iso())` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -462,7 +462,7 @@
         return html
     try:
         if workspace is not None:
-            hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=workspace), workspace, now_iso())
+            hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=None), workspace, now_iso())
         form_id = ensure_pin_form(table, project_id, doc_id, title, workspace=workspace)
     except Exception as exc:  # noqa: BLE001 - the widget must never fail a build
         logger.warning('Prototype pin form unavailable; built without the widget',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:119: in test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
E   assert None is not None
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The version's pin form is A's own id, in A's forms partition, named on the row; its lookup row names A; the deployment's formula's form and lookup are never written (red with the deployment's form or no claim). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.397.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.397.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
