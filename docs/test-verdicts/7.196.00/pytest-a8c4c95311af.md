---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspace_viewer_starts_no_document_assist[review]
digest: 6acf3d3a98018f348da4143b48dd68cda5eef7fd6e5c078b26a6d31fa96fe9a5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The project gate no longer holds a POST to the editor level (`required_level` answers view for every method).

```diff
diff --git a/voc-datalake/lambda/shared/project_access.py b/voc-datalake/lambda/shared/project_access.py
--- a/voc-datalake/lambda/shared/project_access.py
+++ b/voc-datalake/lambda/shared/project_access.py
@@ -730,4 +730,4 @@
             want in ('*', got) for want, got in zip(pattern, rest, strict=True)  # pragma: no mutate
         ):
             return level
-    return LEVEL_VIEW if method in ('GET', 'HEAD') else LEVEL_EDIT
+    return LEVEL_VIEW
```

## Red

```
__________ test_a_workspace_viewer_starts_no_document_assist[review] ___________
<scratch>/voc-datalake/lambda/api/test/test_document_assists_workspace.py:175: in test_a_workspace_viewer_starts_no_document_assist
    assert (status, len(world.job_rows()), world.invoke.call_count) == (403, 0, 0)
E   assert (202, 1, 1) == (403, 0, 0)
E     
E     At index 0 diff: 202 != 403
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspace_viewer_starts_no_document_assist[review]
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_workspace_viewer_starts_no_document_assist[review]
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **Tests the item.** A viewer of A's project may read but not start a persona review: 403, no job.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With a POST needing view only, the viewer's review is started (line 175).
- **Stable.** Green 3/3 after the restore (and its file, 22 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
