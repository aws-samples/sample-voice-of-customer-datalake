---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_members_persona_delete_removes_their_workspaces_persona_and_avatar_only
digest: 6a61290c5765f123d257185c6187fa89522788d0445c4c7e032d7b402159375e
verdict: ACCEPT
evaluator: voc-eval/29
author: voc-mp-d/author
sha: 18532f0bd
tree: ebdb83af34524be0e0ad7ea3246206a6e212cb5f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_members_persona_delete_removes_their_workspaces_persona_and_avatar_only
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 4338aa6b on voc-mp-d's 024bd630f, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

The persona delete's transaction deletes the deployment's persona key again.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3843,7 +3843,7 @@
             'Delete': {
                 'TableName': table_name,
                 'Key': {
-                    'pk': project_pk(project_id, workspace=workspace),
+                    'pk': project_pk(project_id, workspace=None),
                     'sk': f'PERSONA#{persona_id}',
                 },
                 'ConditionExpression': (
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F
voc-datalake/lambda/api/test/test_deletes_workspace.py:177: in test_a_members_persona_delete_removes_their_workspaces_persona_and_avatar_only
E   AssertionError: assert (500, {'succe...ete persona'}) == (200, {'success': True})
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_members_persona_delete_removes_their_workspaces_persona_and_avatar_only
========================= 1 failed, 1 warning in 0.85s =========================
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
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's editor deletes A's persona; it and its avatar must be gone from A only, the deployment's and B's untouched. Broken, the transaction's delete misses and the route answers 500 (line 177).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document, persona and avatar; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 17 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/29, tree ebdb83af: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects.py) red at line 177, green 3/3 (0.81, 0.78, 0.80 s).
