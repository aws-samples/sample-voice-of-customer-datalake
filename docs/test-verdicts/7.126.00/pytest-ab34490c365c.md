---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_deletes_record_names_its_workspace
digest: a920d4c046b65a13dddd630af21e3a877db3d3dc044a236e87e163d18e9feabf
verdict: ACCEPT
evaluator: voc-eval/145
author: voc-mp-d/author
sha: cf863f02f
tree: 9f0816e9a3b3ec1f07bdce707763b8e956897b28
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's document delete and persona delete take the request's workspace through 7.103.00's seam (3h-S4 part 1): with the seam on, a member's delete removes the workspace's own document, or its persona and avatar, and nothing of the deployment's or another workspace's; the delete's record names its workspace; a prototype's delete stays refused in a workspace (its HTML is the prototype builder's) and deletes nothing; a workspace viewer deletes nothing; a caller outside the workspace gets the one 404 before any read. With the seam off, as in every deployment until the flip, both deletes are the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_deletes_record_names_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A delete's `AUDIT#delete` target no longer names the workspace (`delete_target` returns the ids only).

```diff
diff --git a/voc-datalake/lambda/shared/delete_audit.py b/voc-datalake/lambda/shared/delete_audit.py
--- a/voc-datalake/lambda/shared/delete_audit.py
+++ b/voc-datalake/lambda/shared/delete_audit.py
@@ -170,7 +170,7 @@
     """A delete record's target: the ids, and the workspace's id when the delete was a workspace's (the record stays in
     the deployment's ``AUDIT#delete`` partition, naming it, as a product document's delete does since 7.106.00); a
     deployment's delete names none, as before."""
-    return {**ids, 'workspace': workspace.ws} if workspace is not None else dict(ids)
+    return dict(ids)
 
 
 def record_delete(
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_deletes_workspace.py:169: in test_a_workspace_deletes_record_names_its_workspace
E   AssertionError: assert [('document',...rsona', None)] == [('document',...2Y4A5B6C7D8')]
E     
E     At index 0 diff: ('document', None) != ('document', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_deletes_record_names_its_workspace
========================= 1 failed, 1 warning in 1.14s =========================
```

## Green

After `delete_audit.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's document and persona deletes must each leave one record naming A's workspace. Broken, they name none (line 169).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document, persona and avatar; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 17 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
