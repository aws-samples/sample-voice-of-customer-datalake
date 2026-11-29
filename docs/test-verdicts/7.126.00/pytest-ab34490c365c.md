---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_deletes_record_names_its_workspace
digest: 20d3a6ba14205c73c537e1499e71974f0748b65fe050ad067872cfe955361752
verdict: ACCEPT
evaluator: voc-eval/19
author: voc-mp-d/author
sha: 31cd8ce0d
tree: 4338aa6b1fd57d9ecf3e89a22d68ff7d481f5570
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

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 4338aa6b on voc-mp-d's 024bd630f, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

A delete's `AUDIT#delete` target no longer names the workspace (`_delete_target` returns the ids only).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3490,7 +3490,7 @@
 def _delete_target(workspace: WorkspaceScope | None, **ids: str) -> dict[str, str]:
     """An ``AUDIT#delete`` row's target: the ids, and the workspace it was in (``workspace``, as the product documents'
     delete names it, 7.106.00); the deployment's names none, as before."""
-    return {**ids, 'workspace': workspace.ws} if workspace is not None else dict(ids)
+    return dict(ids)
 
 
 def _delete_saved_revisions(project_id: str, document_id: str, *, workspace: WorkspaceScope | None) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F
voc-datalake/lambda/api/test/test_deletes_workspace.py:169: in test_a_workspace_deletes_record_names_its_workspace
E   AssertionError: assert [('document',...rsona', None)] == [('document',...2Y4A5B6C7D8')]
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_deletes_record_names_its_workspace
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's document and persona deletes must each leave one record naming A's workspace. Broken, they name none (line 169).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document, persona and avatar; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 17 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
