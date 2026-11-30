---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspace_viewer_starts_no_document_assist[review]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspace_viewer_starts_no_document_assist[review]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-i on b3501c3aa, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2, one test file at a time (voc-lead's hold). The author's tree was not edited. Recorded at 6f8c7adfb (origin, an ancestor of the author's HEAD), as the author asked.

## Break

The project gate no longer holds a POST to the editor level (`required_level` answers view for every method).

```diff
diff --git a/voc-datalake/lambda/shared/project_access.py b/voc-datalake/lambda/shared/project_access.py
--- a/voc-datalake/lambda/shared/project_access.py
+++ b/voc-datalake/lambda/shared/project_access.py
@@ -650,4 +650,4 @@
             want in ('*', got) for want, got in zip(pattern, rest, strict=True)  # pragma: no mutate
         ):
             return level
-    return LEVEL_VIEW if method in ('GET', 'HEAD') else LEVEL_EDIT
+    return LEVEL_VIEW
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_document_assists_workspace.py:175: in test_a_workspace_viewer_starts_no_document_assist
E   assert (202, 1, 1) == (403, 0, 0)
E     
E     At index 0 diff: 202 != 403
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspace_viewer_starts_no_document_assist[review]
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `project_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A viewer of A's project may read but not start a persona review: 403, no job.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With a POST needing view only, the viewer's review is started (line 175).
- **Stable.** Green 3/3 after the restore (and its file, 22 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/45 after the author reshaped this suite for pyright and jscpd (its own world dataclass, the fixture's patches in a loop, five cases reworded with the same checks), so the digest moved: the Break is the same, and the Red and Green above are this run's.
