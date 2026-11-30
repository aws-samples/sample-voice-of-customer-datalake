---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspaces_persona_review_asks_its_own_persona_and_files_in_its_own_series
digest: edbf8a87a12c8bc423ee4d0627f2c1052baeaf947e4da4879b0186b1e4c3b272
verdict: ACCEPT
evaluator: voc-eval/45
author: voc-mp-d/author
sha: 6f8c7adfb
tree: 23ad938d0317796e5fd7cf0f325140f52ea44c00
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's two assists take their workspace (3h-S8 part 3), behind the projects seam: with `RESOLVE` on, a member's persona review asks their workspace's personas (or its company library) and files its comments in the document's series there, and "Revise from comments" reads that workspace's threads and evidence and writes its version and marks there; a proposal's save reads its pass in the same workspace. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspaces_persona_review_asks_its_own_persona_and_files_in_its_own_series
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-i on b3501c3aa, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2, one test file at a time (voc-lead's hold). The author's tree was not edited. Recorded at 6f8c7adfb (origin, an ancestor of the author's HEAD), as the author asked.

## Break

The persona review files its comments in the deployment's series whatever the job's workspace.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5698,7 +5698,7 @@
     chosen = document_review.reviewers(table, project_id, _assist_body(config).get('persona_ids'), workspace=workspace)
     return document_review.run_review(
         table, project_id=project_id, series_id=series['series_id'], document=document,
-        document_type=series['document_type'], personas=chosen.personas, source=chosen.source, workspace=workspace)
+        document_type=series['document_type'], personas=chosen.personas, source=chosen.source, workspace=None)
 
 
 # ---- Revise a PR/FAQ / PRD from its comments (shared/document_revision.py, docs/document-review.md) ----
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_document_assists_workspace.py:199: in test_a_workspaces_persona_review_asks_its_own_persona_and_files_in_its_own_series
E   assert []
FAILED voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspaces_persona_review_asks_its_own_persona_and_files_in_its_own_series
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's persona review must ask A's persona and file its comments in A's series of the document only.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With the review filed in the deployment's series, A's series holds none (line 199).
- **Stable.** Green 3/3 after the restore (and its file, 22 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/45 after the author reshaped this suite for pyright and jscpd (its own world dataclass, the fixture's patches in a loop, five cases reworded with the same checks), so the digest moved: the Break is the same, and the Red and Green above are this run's.
