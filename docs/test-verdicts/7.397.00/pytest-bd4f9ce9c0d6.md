---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_revisions_walkthrough_steps_are_its_bases_own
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_revisions_walkthrough_steps_are_its_bases_own
```

## Break

`return extract_steps(_prior_prototype_html(project_id, base, workspace=workspace))` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1423,7 +1423,7 @@
     if base is None:
         return []
     try:
-        return extract_steps(_prior_prototype_html(project_id, base, workspace=workspace))
+        return extract_steps(_prior_prototype_html(project_id, base, workspace=None))
     except RuntimeError:
         logger.warning('Base prototype HTML unreadable; the revision starts without a walkthrough')
         return []
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:317: in test_a_workspace_revisions_walkthrough_steps_are_its_bases_own
E   AssertionError: assert ['deployment tour step'] == ['A tour step']
E     
E     At index 0 diff: 'deployment tour step' != 'A tour step'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_revisions_walkthrough_steps_are_its_bases_own
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A revision with no feedback keeps its base's walkthrough: the steps in A's base object, never those of the deployment's object under the same ids (red with ``_base_steps`` reading the deployment's object). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.397.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.397.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
