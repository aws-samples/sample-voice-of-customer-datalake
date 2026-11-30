---
item: 7.129.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
digest: 0addb1ba239842cd8157c5c02892c2bcd99248f257e700d9a7e44a2b2353057a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's comment threads take the request's workspace through 7.103.00's seam (3h-S5 part 1): with the seam on, a member lists, opens, replies on, reopens and deletes the threads of their workspace's document only, never the deployment's or another workspace's of the same ids; a thread delete's record names the workspace; a workspace viewer reads the threads but changes nobody else's; the review link's routes stay refused in a workspace until part 2. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
```

Every run below is this command, run from the root of a scratch tree at 6f8c7adfb (voc-mp-i's base, on origin)
with the change copied in from voc-mp-i's working tree, where the author left it unstaged: its 16 files, among them
`test_comment_routes_workspace.py` (sha256 11c35dbe516955f1...), `document_review_routes.py` (d600a7597799...),
`projects_handler.py` (386d2caecd7f...) and `project_access.py` (52f05ded13a7...). The `tree` above is therefore the
base's (nothing was staged); the change is named by those files. Recorded at 6f8c7adfb as voc-lead asked. Python
3.15.2. The author's tree was not edited.

## Break

The workspace's viewer role no longer caps a caller's project role (`_workspace_role` returns the project's).

```diff
diff --git a/voc-datalake/lambda/shared/project_access.py b/voc-datalake/lambda/shared/project_access.py
--- a/voc-datalake/lambda/shared/project_access.py
+++ b/voc-datalake/lambda/shared/project_access.py
@@ -492,7 +492,7 @@
         role = ROLE_EDITOR
     if role is None:
         role = _member_role(meta, caller)
-    return ROLE_VIEWER if role and workspace_role == ROLE_VIEWER else role
+    return role
 
 
 def public_owner(meta: Mapping[str, Any]) -> dict[str, str] | None:
```

## Red

```
_ test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers _
<scratch>/voc-datalake/lambda/api/test/test_comment_routes_workspace.py:280: in test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
    assert _call(world, 'addressed', VI, P_A, WS_A)[0] == 403
E   assert 200 == 403
FAILED <scratch>/voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **Tests the item.** A's viewer (an editor on A's project's members map) reads A's threads but resolves, marks and deletes nobody else's (403). Broken, the viewer's change goes through (line 264).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document and threads of the same ids; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
