---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_deletes_record_names_its_workspace
digest: 7e9b93fc27098e6e28f74f894d277ae382afe2e7880b116fed2e2943f5140d6a
verdict: ACCEPT
evaluator: voc-eval/73
author: voc-mp-d/author
sha: a5c3253c3
tree: b5fb145a15864d9d0768d5e310b2741ef82dba13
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's tree (ebdb83af), on Python 3.15.2. The author's tree was not edited.

## Break

A delete's `AUDIT#delete` target no longer names the workspace (`delete_target` returns the ids only).

```diff
diff --git a/voc-datalake/lambda/shared/delete_audit.py b/voc-datalake/lambda/shared/delete_audit.py
--- a/voc-datalake/lambda/shared/delete_audit.py
+++ b/voc-datalake/lambda/shared/delete_audit.py
@@ -157,7 +157,7 @@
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
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `delete_audit.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.79s =========================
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
- **Judged again** (voc-eval/29, tree ebdb83af: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/delete_audit.py) red at line 169, green 3/3 (0.80, 0.80, 0.79 s).
- **Judged again** by voc-eval/29 on 7.132.00's carried tree (ebdb83af, at 18532f0bd): the suite it imports changed with part 2, so its digest moved. The Break, Red and Green above are this run's, against `shared/delete_audit.py` `delete_target` (the function moved since this verdict was first written); the Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/73 on tree b5fb145a (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
