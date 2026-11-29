---
item: 7.121.00
test: voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack]
digest: 9892c94662e21f7e07a86578c4c293ef06c4294cb894030e5722e200eb245824
verdict: ACCEPT
evaluator: voc-eval/27
author: voc-mp-d/author
sha: 6f8c7adfb
tree: aa58ee1ba56c35196f766033e2ce2af146c68cda
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The personas' evidence (the pack, its freshness and the refresh) takes the request's workspace through 7.103.00's seam (3h-S3c part 2): with the seam on, a workspace's pack quotes only its own reviews, follows its own project's filters and its own copy of a cited review, its freshness counts only its own reviews, a refresh writes only its own persona, and another workspace's member or a non-member gets the one 404 before any read. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack]'
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 0c65aa10 on 6df974e61, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

A workspace's `_load` no longer refuses a caller who is not its member before the workspace row is read.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -219,10 +219,6 @@
     # Decision 2: a platform admin enters with full admin rights, a member with a lower role too (audited). The
     # token's group makes the caller a candidate; the live check decides (a revoked or disabled one is not).
     enters_as_platform_admin = platform_admin and role != 'admin' and confirm_platform_admin(event)
-    if role is None and not enters_as_platform_admin:
-        # Answered before the workspace row is read: a non-member costs the same one read whether or not the
-        # workspace exists, so neither the answer nor its timing confirms another team's workspace.
-        raise NotFoundError(NOT_FOUND)
     meta = consistent_row(table, ws_key(ws), 'META', META_READ_ATTRIBUTES)
     if meta.get('status') != ACTIVE:
         raise NotFoundError(NOT_FOUND)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py:161: in test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read
E   assert {False, True} == {True}
E     Extra items in the left set:
E     False
FAILED voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack]
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `workspace.py` was copied back and compared byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's editor naming B, where they are no member, must get exactly the one 404 of a workspace id that names no workspace, before any read. Broken, the answers are no longer all that one (line 161).
- **Real path.** The projects API's grounding routes run end to end through the seam, the workspace resolver, the
  project gate and `shared/persona_grounding.py` over a moto table (the store edge, with each scope's own persona and
  reviews); the seam's `RESOLVE` is turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** The texts, counts and rows asserted are the fixture's literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 22 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/workspace.py) red at line 154, green 3/3 (0.93, 1.08, 2.94 s).
