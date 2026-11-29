---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_is_refused_in_a_workspace_by_name_and_deletes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_is_refused_in_a_workspace_by_name_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 4338aa6b on voc-mp-d's 024bd630f, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

A prototype's delete is no longer refused in a workspace.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3366,7 +3366,7 @@
     ))
     sk = _stored_document_sort_key(document)
     if sk.startswith('PROTOTYPE#'):
-        require_deployment(workspace, PROTOTYPE_BUILDER_STORE)
+        pass
 
     project_documents = [
         item for item in items
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_deletes_workspace.py:194: in test_a_prototypes_delete_is_refused_in_a_workspace_by_name_and_deletes_nothing
E   assert 200 == 500
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_is_refused_in_a_workspace_by_name_and_deletes_nothing
========================= 1 failed, 1 warning in 0.84s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A prototype's delete in A must be refused by name (the prototype builder's store) and delete nothing. Broken, the delete goes through (line 194).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document, persona and avatar; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 17 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/29, tree ebdb83af: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects.py) red at line 194, green 3/3 (0.79, 0.77, 0.77 s).
- **Judged again** by voc-eval/73 on tree b5fb145a (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
