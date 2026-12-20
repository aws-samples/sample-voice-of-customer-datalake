---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_named_sources_research_and_base_never_the_deployments
digest: ac11f6bad9a865596b7b9109db53ae584f75da2e91a79c8b78bd72e47b878543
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

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_named_sources_research_and_base_never_the_deployments
```

## Break

`doc = _document_by_id(projects_table, project_id, 'RESEARCH#', document_id, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1324,7 +1324,7 @@
         document_id = str(research_id or '').strip()
         if not document_id:
             continue
-        doc = _document_by_id(projects_table, project_id, 'RESEARCH#', document_id, workspace=workspace)
+        doc = _document_by_id(projects_table, project_id, 'RESEARCH#', document_id, workspace=None)
         if not doc:
             raise RuntimeError(
                 f'selected_research_ids: no RESEARCH document "{document_id}" in this project.'
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:188: in test_a_workspaces_build_reads_its_named_sources_research_and_base_never_the_deployments
E   AssertionError: research report
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspaces_build_reads_its_named_sources_research_and_base_never_the_deployments
========================= 1 failed, 1 warning in 0.74s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

## Reasons

The aimed PRD, the research it names and the base a revision names (its HTML read under A's prefix) are A's, never the deployment's documents and object under the same ids (red with any by-id read the deployment's). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.397.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.397.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
